#!/usr/bin/env python3
"""STEP 4 - Extract raster assets (photos, avatars, logos, complex illustrations)
straight from the original pixels, so they are 100 % identical.

Usage:
    python extract_asset.py <component_dir> --box x,y,w,h --name avatar
                            [--shape rect|circle|ellipse] [--inpaint x,y,w,h]...
                            [--format png|webp]

  --box      region relative to original.png
  --shape    circle/ellipse -> transparent outside the shape (anti-aliased)
  --inpaint  regions (relative to original.png) to erase with OpenCV inpainting,
             to build a "clean plate" behind live HTML text. Only use on photos/
             gradients; always check the result visually.
Writes <component_dir>/assets/<name>.png and records it in assets.json.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    cv2, delta_e, ensure_dir, load_bgr, log, np, parse_box, read_json, save_png, slugify,
    to_lab, write_json,
)


def shape_alpha(w, h, shape, ss=4):
    big = np.zeros((h * ss, w * ss), np.uint8)
    if shape in ("circle", "ellipse"):
        if shape == "circle":
            r = min(w, h) * ss / 2.0
            axes = (int(r), int(r))
        else:
            axes = (int(w * ss / 2), int(h * ss / 2))
        cv2.ellipse(big, (w * ss // 2, h * ss // 2), axes, 0, 0, 360, 255, -1, cv2.LINE_AA)
    else:
        big[:] = 255
    return cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("component_dir")
    ap.add_argument("--box", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--shape", default="rect", choices=["rect", "circle", "ellipse"])
    ap.add_argument("--inpaint", action="append", default=[])
    ap.add_argument("--inpaint-radius", type=int, default=4)
    ap.add_argument("--reason", default="", help="why this is an asset (photo, logo, ...)")
    args = ap.parse_args()

    cdir = args.component_dir
    img = load_bgr(os.path.join(cdir, "original.png"))
    H, W = img.shape[:2]
    work = img.copy()
    if args.inpaint:
        lab = to_lab(work)
        mask = np.zeros((H, W), np.uint8)
        for r in args.inpaint:
            rx, ry, rw, rh = parse_box(r)
            rx0, ry0 = max(0, rx), max(0, ry)
            rx1, ry1 = min(W, rx + rw), min(H, ry + rh)
            sub_lab = lab[ry0:ry1, rx0:rx1]
            # Estimate local smooth background from a 3px ring around the box + morphological filtering
            pad = 3
            bx0, by0 = max(0, rx0 - pad), max(0, ry0 - pad)
            bx1, by1 = min(W, rx1 + pad), min(H, ry1 + pad)
            ring_mask = np.ones((by1 - by0, bx1 - bx0), bool)
            ring_mask[ry0 - by0:ry1 - by0, rx0 - bx0:rx1 - bx0] = False
            ring_px = lab[by0:by1, bx0:bx1][ring_mask]
            if len(ring_px) > 0:
                # Smooth background estimate via large median blur after filling box from border
                bg_est = cv2.medianBlur(work[by0:by1, bx0:bx1], 15)[ry0 - by0:ry1 - by0, rx0 - bx0:rx1 - bx0]
                de_local = delta_e(sub_lab, to_lab(bg_est))
                # Only mask actual foreground strokes/shapes (differs from smooth background by >8 dE)
                ink = (de_local > 8.0).astype(np.uint8) * 255
                ink = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), iterations=1)
                if ink.mean() > 255 * 0.75:
                    # Solid filled widget (like a button): mask full box
                    mask[ry0:ry1, rx0:rx1] = 255
                else:
                    mask[ry0:ry1, rx0:rx1] = np.maximum(mask[ry0:ry1, rx0:rx1], ink)
            else:
                mask[ry0:ry1, rx0:rx1] = 255
        work = cv2.inpaint(work, mask, args.inpaint_radius, cv2.INPAINT_TELEA)

    x, y, w, h = parse_box(args.box)
    x, y = max(0, x), max(0, y)
    w, h = min(W - x, w), min(H - y, h)
    crop = work[y:y + h, x:x + w]
    if args.shape != "rect":
        a = shape_alpha(w, h, args.shape)
        crop = np.dstack([crop, a])

    name = slugify(args.name)
    adir = ensure_dir(os.path.join(cdir, "assets"))
    path = os.path.join(adir, f"{name}.png")
    save_png(path, crop)

    reg = read_json(os.path.join(cdir, "assets.json"), [])
    reg = [r for r in reg if r.get("file") != f"assets/{name}.png"]
    reg.append({"file": f"assets/{name}.png", "box": {"x": x, "y": y, "w": w, "h": h},
                "shape": args.shape, "inpainted": args.inpaint, "reason": args.reason})
    write_json(os.path.join(cdir, "assets.json"), reg)
    log(f"asset {path}  ({w}x{h}, shape={args.shape}{', inpainted' if args.inpaint else ''})")
    log(f"CSS position inside component: left:{x}px; top:{y}px; width:{w}px; height:{h}px")


if __name__ == "__main__":
    main()
