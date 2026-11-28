#!/usr/bin/env python3
"""STEP 1 - Detect and crop every UI component from a design image.

Usage:
    python segment.py <image> -o <out_dir> [--threshold 0] [--min-area 0.0015]
                      [--close 0] [--pad 24] [--no-tighten] [--boxes boxes.json]

Outputs (inside <out_dir>):
    components.json                      manifest (page background, boxes, dirs)
    segments_preview.png                 source image with numbered boxes
    components/NN-component/original.png exact, lossless crop (ground truth)
    components/NN-component/context.png  crop + padding (to inspect shadows/edges)
    components/NN-component/meta.json    box, shadow hints

--boxes lets you (the AI) supply boxes manually when automatic detection is
wrong:  [[x,y,w,h], ...]  or  [{"box":[x,y,w,h], "name":"Search input"}, ...]
Crops are ALWAYS taken from the untouched source pixels.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    border_pixels, color_info, cv2, delta_e, ensure_dir, lab_of_bgr, load_bgr, log,
    np, put_label, read_json, save_png, slugify, to_lab, write_json,
)


def detect_background(img):
    px = border_pixels(img, 3).astype(np.float32)
    bg = np.median(px, axis=0)
    lab_px = to_lab(px.reshape(-1, 1, 3).astype(np.uint8)).reshape(-1, 3)
    de = delta_e(lab_px, lab_of_bgr(bg))
    uniform = float(np.percentile(de, 90)) < 6.0
    return bg, de, uniform


def auto_threshold(border_de):
    noise = float(np.percentile(border_de, 99))
    return float(np.clip(noise * 1.5 + 1.0, 2.5, 12.0))


def merge_boxes(boxes, gap=0):
    boxes = [list(b) for b in boxes]
    changed = True
    while changed:
        changed = False
        out = []
        while boxes:
            x, y, w, h = boxes.pop(0)
            i = 0
            while i < len(boxes):
                X, Y, W, H = boxes[i]
                if x - gap < X + W and X - gap < x + w and y - gap < Y + H and Y - gap < y + h:
                    nx, ny = min(x, X), min(y, Y)
                    w, h = max(x + w, X + W) - nx, max(y + h, Y + H) - ny
                    x, y = nx, ny
                    boxes.pop(i)
                    changed = True
                else:
                    i += 1
            out.append([x, y, w, h])
        boxes = out
    return boxes


def edge_maps(img):
    """Per-pixel vertical / horizontal colour-gradient magnitude (deltaE per px)."""
    lab = cv2.GaussianBlur(to_lab(img), (3, 3), 0)
    gy = np.linalg.norm(cv2.Sobel(lab, cv2.CV_32F, 0, 1, ksize=3), axis=2) / 8.0
    gx = np.linalg.norm(cv2.Sobel(lab, cv2.CV_32F, 1, 0, ksize=3), axis=2) / 8.0
    return gy, gx


def tighten(gy, gx, de, lab, bg_L, box, abs_min=2.5, rel=0.3):
    """Trim soft drop-shadow halos. A shadow line is (a) made only of pixels that
    are close to / darker than the page background and (b) has no SHARP colour
    step. Each side moves inward while both hold. One AA pixel is always kept.
    Returns (new_box, trimmed_px_per_side)."""
    x, y, w, h = box
    zero = {"top": 0, "right": 0, "bottom": 0, "left": 0}
    if w < 12 or h < 12:
        return box, zero
    lim_y, lim_x = max(1, min(h // 3, 24)), max(1, min(w // 3, 24))
    non_shadow = (de >= 8.0) | (lab[:, :, 0] > bg_L + 2.5)

    def line(side, i):
        if side == "top":
            return gy[y + i, x:x + w], non_shadow[y + i, x:x + w]
        if side == "bottom":
            return gy[y + h - 1 - i, x:x + w], non_shadow[y + h - 1 - i, x:x + w]
        if side == "left":
            return gx[y:y + h, x + i], non_shadow[y:y + h, x + i]
        return gx[y:y + h, x + w - 1 - i], non_shadow[y:y + h, x + w - 1 - i]

    def first_edge(side, lim):
        g = [float(np.percentile(line(side, i)[0], 98)) for i in range(lim + 3)]
        n = len(line(side, 0)[0])
        a, b = n // 4, max(n // 4 + 1, 3 * n // 4)
        m = []
        for i in range(lim + 4):
            if side == "top":
                m.append(float(np.median(de[y + i, x + a:x + b])))
            elif side == "bottom":
                m.append(float(np.median(de[y + h - 1 - i, x + a:x + b])))
            elif side == "left":
                m.append(float(np.median(de[y + a:y + b, x + i])))
            else:
                m.append(float(np.median(de[y + a:y + b, x + w - 1 - i])))
        for i in range(lim):
            if float(np.mean(line(side, i)[1])) > 0.03:
                return max(0, i - 1)
            if g[i] >= abs_min and g[i] >= rel * max(g[i:i + 3]):
                return max(0, i - 1)
            # flat plateau (a solid surface darker than the page, not a shadow ramp)
            if m[i] >= 3.0 and abs(m[i] - m[i + 2]) < 0.6 and abs(m[i] - m[i + 4]) < 0.9:
                return max(0, i - 1)
        return 0

    top, bottom = first_edge("top", lim_y), first_edge("bottom", lim_y)
    left, right = first_edge("left", lim_x), first_edge("right", lim_x)
    nb = [x + left, y + top, w - left - right, h - top - bottom]
    return nb, {"top": int(top), "right": int(right), "bottom": int(bottom), "left": int(left)}


def reading_order(boxes):
    boxes = sorted(boxes, key=lambda b: (b[1], b[0]))
    rows = []
    for b in boxes:
        for row in rows:
            ref = row[0]
            if b[1] < ref[1] + 0.5 * min(ref[3], b[3]):
                row.append(b)
                break
        else:
            rows.append([b])
    out = []
    for row in rows:
        out.extend(sorted(row, key=lambda b: b[0]))
    return out


def shadow_profile(de, box, img_shape, max_d=24):
    """Average deltaE vs page background at distance d outside each edge."""
    x, y, w, h = box
    H, W = img_shape[:2]
    prof = {}
    for side in ("top", "right", "bottom", "left"):
        vals = []
        for d in range(1, max_d + 1):
            if side == "top" and y - d >= 0:
                vals.append(float(np.mean(de[y - d, x + w // 4: x + 3 * w // 4 + 1])))
            elif side == "bottom" and y + h - 1 + d < H:
                vals.append(float(np.mean(de[y + h - 1 + d, x + w // 4: x + 3 * w // 4 + 1])))
            elif side == "left" and x - d >= 0:
                vals.append(float(np.mean(de[y + h // 4: y + 3 * h // 4 + 1, x - d])))
            elif side == "right" and x + w - 1 + d < W:
                vals.append(float(np.mean(de[y + h // 4: y + 3 * h // 4 + 1, x + w - 1 + d])))
        prof[side] = [round(v, 2) for v in vals]
    return prof


def summarize_shadow(prof):
    out = {}
    for side, vals in prof.items():
        if not vals:
            out[side] = {"present": False}
            continue
        peak = max(vals)
        extent = 0
        for i, v in enumerate(vals):
            if v > 1.5:
                extent = i + 1
        out[side] = {"present": peak > 1.5, "peak_deltaE": round(peak, 2), "extent_px": extent}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--threshold", type=float, default=0, help="deltaE vs background (0 = auto)")
    ap.add_argument("--min-area", type=float, default=0.0015, help="min box area as fraction of image")
    ap.add_argument("--close", type=int, default=0, help="morph close kernel px (0 = auto)")
    ap.add_argument("--merge-gap", type=int, default=0, help="merge boxes closer than N px")
    ap.add_argument("--pad", type=int, default=24, help="padding for context.png")
    ap.add_argument("--no-tighten", action="store_true", help="do not trim shadow halos")
    ap.add_argument("--boxes", help="JSON file with manual boxes (skips auto detection)")
    ap.add_argument("--clean", action="store_true", help="delete existing components/ first")
    args = ap.parse_args()

    img = load_bgr(args.image)
    H, W = img.shape[:2]
    bg, border_de, uniform = detect_background(img)
    lab = to_lab(img)
    de = delta_e(lab, lab_of_bgr(bg))
    thr = args.threshold or auto_threshold(border_de)
    log(f"image {W}x{H}, page background {color_info(bg)['hex']} "
        f"({'uniform' if uniform else 'NOT uniform - check result / use --boxes'}), threshold dE={thr:.1f}")

    names = {}
    shadow_trim = {}
    if args.boxes:
        data = read_json(args.boxes)
        boxes = []
        for i, item in enumerate(data):
            b = item["box"] if isinstance(item, dict) else item
            b = [int(round(v)) for v in b]
            b[0], b[1] = max(0, b[0]), max(0, b[1])
            b[2], b[3] = min(W - b[0], b[2]), min(H - b[1], b[3])
            boxes.append(b)
            if isinstance(item, dict) and item.get("name"):
                names[tuple(b)] = item["name"]
        log(f"using {len(boxes)} manual boxes")
    else:
        smooth = cv2.medianBlur(img, 3)
        de_s = delta_e(to_lab(smooth), lab_of_bgr(bg))
        mask = (de_s > thr).astype(np.uint8) * 255
        k = args.close or max(3, int(round(min(H, W) * 0.006)))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        min_area = args.min_area * H * W
        boxes = [list(cv2.boundingRect(c)) for c in contours]
        boxes = merge_boxes(boxes, args.merge_gap)
        boxes = [b for b in boxes if b[2] * b[3] >= min_area and b[2] >= 6 and b[3] >= 6]
        if not args.no_tighten:
            gy, gx = edge_maps(img)
            tb = []
            for b in boxes:
                nb, trim = tighten(gy, gx, de, lab, float(lab_of_bgr(bg)[0]), b)
                tb.append(nb)
                shadow_trim[tuple(nb)] = trim
            boxes = tb
        log(f"detected {len(boxes)} components (close={k}px, min_area={int(min_area)}px²)")

    boxes = reading_order(boxes)
    out = ensure_dir(args.out)
    comp_root = os.path.join(out, "components")
    if args.clean and os.path.isdir(comp_root):
        shutil.rmtree(comp_root)
    ensure_dir(comp_root)

    preview = img.copy()
    manifest = {
        "source": os.path.abspath(args.image),
        "size": [W, H],
        "page_background": color_info(bg),
        "page_background_uniform": uniform,
        "threshold_deltaE": round(thr, 2),
        "components": [],
    }
    for i, b in enumerate(boxes, 1):
        x, y, w, h = b
        name = names.get(tuple(b))
        cid = f"{i:02d}"
        slug = f"{cid}-{slugify(name) if name else 'component'}"
        cdir = ensure_dir(os.path.join(comp_root, slug))
        save_png(os.path.join(cdir, "original.png"), img[y:y + h, x:x + w])
        px0, py0 = max(0, x - args.pad), max(0, y - args.pad)
        px1, py1 = min(W, x + w + args.pad), min(H, y + h + args.pad)
        save_png(os.path.join(cdir, "context.png"), img[py0:py1, px0:px1])
        prof = shadow_profile(de, b, img.shape)
        meta = {
            "id": cid,
            "name": name,
            "box": {"x": x, "y": y, "w": w, "h": h},
            "context_offset": {"x": x - px0, "y": y - py0},
            "page_background": color_info(bg)["hex"],
            "shadow_hint": summarize_shadow(prof),
            "shadow_trimmed_px": shadow_trim.get(tuple(b)),
        }
        write_json(os.path.join(cdir, "meta.json"), meta)
        manifest["components"].append({"id": cid, "name": name, "dir": f"components/{slug}",
                                       "box": [x, y, w, h]})
        cv2.rectangle(preview, (x, y), (x + w - 1, y + h - 1), (0, 0, 255), 2)
        put_label(preview, cid, (x + 4, y + 16))
        log(f"  {cid}  x={x} y={y} w={w} h={h}  -> {cdir}")

    save_png(os.path.join(out, "segments_preview.png"), preview)
    write_json(os.path.join(out, "components.json"), manifest)
    log(f"manifest: {os.path.join(out, 'components.json')}")
    log(f"preview : {os.path.join(out, 'segments_preview.png')}  <- LOOK AT THIS to verify boxes")


if __name__ == "__main__":
    main()
