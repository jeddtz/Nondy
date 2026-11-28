#!/usr/bin/env python3
"""STEP 3b - Measure geometry inside one component: surface rect, corner radii,
shadow, and every foreground element (text lines, icons, shapes) with exact
boxes, ink colours and font-size estimates.

Usage:
    python measure.py <component_dir> [--threshold 0] [--join 0] [--surface #hex]

Outputs:
    measure.json          all numbers (coordinates relative to original.png)
    elements_preview.png  2x enlarged crop with numbered element boxes  <- LOOK
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    color_info, cv2, delta_e, hex_to_bgr, lab_of_bgr, load_bgr, log, np, put_label,
    read_json, save_png, to_lab, write_json,
)
from colors import cluster_colors, flat_mask  # noqa: E402


def largest_filled(mask):
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    if n <= 1:
        return np.zeros_like(mask, bool)
    k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    comp = (lbl == k).astype(np.uint8) * 255
    cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(comp)
    cv2.drawContours(filled, cnts, -1, 255, -1)
    return filled > 0


def fit_radius(inset):
    """inset[y] = first surface x on row y (y from the corner). Fit circle radius."""
    inset = np.asarray(inset, np.float32)
    best_r, best_err = 0, float("inf")
    for r in range(0, len(inset) + 1):
        ys = np.arange(len(inset), dtype=np.float32) + 0.5
        pred = np.where(ys < r, r - np.sqrt(np.clip(r * r - (r - ys) ** 2, 0, None)), 0.0)
        err = float(np.mean((pred - inset) ** 2))
        if err < best_err:
            best_r, best_err = r, err
    return best_r, best_err


def corner_radii(surf, rect):
    x, y, w, h = rect
    sub = surf[y:y + h, x:x + w]
    lim = max(2, min(w, h) // 2)
    out = {}
    views = {
        "top_left": sub,
        "top_right": sub[:, ::-1],
        "bottom_left": sub[::-1, :],
        "bottom_right": sub[::-1, ::-1],
    }
    for name, v in views.items():
        inset = []
        for yy in range(lim):
            row = np.where(v[yy, :lim])[0]
            inset.append(int(row[0]) if len(row) else lim)
        r, err = fit_radius(inset)
        out[name] = {"radius_px": int(r), "fit_error": round(err, 2)}
    rs = [c["radius_px"] for c in out.values()]
    out["uniform"] = max(rs) - min(rs) <= 1
    out["is_pill_or_circle"] = min(rs) >= min(w, h) / 2 - 2
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("component_dir")
    ap.add_argument("--threshold", type=float, default=0, help="deltaE vs surface for foreground (0=auto)")
    ap.add_argument("--join", type=int, default=0, help="horizontal gap (px) to join glyphs into one element (0=auto)")
    ap.add_argument("--surface", help="force surface colour #RRGGBB")
    args = ap.parse_args()

    cdir = args.component_dir
    img = load_bgr(os.path.join(cdir, "original.png"))
    meta = read_json(os.path.join(cdir, "meta.json"), {})
    H, W = img.shape[:2]
    lab = to_lab(img)
    page_hex = meta.get("page_background")
    page_lab = lab_of_bgr(hex_to_bgr(page_hex)) if page_hex else lab_of_bgr(img[0, 0])
    de_page = delta_e(lab, page_lab)

    # ---- surface (card / container) -------------------------------------------------
    shape = largest_filled(cv2.morphologyEx((de_page > 5).astype(np.uint8), cv2.MORPH_CLOSE,
                                            np.ones((3, 3), np.uint8)))
    if shape.sum() < 0.2 * H * W:
        shape = np.ones((H, W), bool)
    ys, xs = np.where(shape)
    srect = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]

    if args.surface:
        surf_bgr = hex_to_bgr(args.surface)
    else:
        clusters = cluster_colors(img, flat_mask(img) & shape, top=6)
        surf_bgr = clusters[0]["bgr"] if clusters else np.median(img[shape].astype(np.float32), axis=0)
    de_surf = delta_e(lab, lab_of_bgr(surf_bgr))
    surf_cover = float((de_surf[shape] < 4).mean())
    if surf_cover > 0.55:
        # solid surface: refine the shape using the surface colour itself, which
        # excludes soft shadows that touch the page-background threshold
        sp = float(np.linalg.norm(lab_of_bgr(surf_bgr) - page_lab))
        rthr = float(np.clip(sp * 0.5, 1.5, 10.0))
        refined = largest_filled(cv2.morphologyEx((de_surf < rthr).astype(np.uint8), cv2.MORPH_CLOSE,
                                                  np.ones((5, 5), np.uint8)))
        if refined.sum() > 0.5 * shape.sum():
            shape = refined
            ys, xs = np.where(shape)
            srect = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
            surf_cover = float((de_surf[shape] < 4).mean())
    radii = corner_radii(shape, srect)

    # ---- foreground elements --------------------------------------------------------
    thr = args.threshold or 14.0
    fg = (de_surf > thr) & shape
    # drop a 1px ring at the surface edge (anti-aliasing against the page)
    edge = shape & ~cv2.erode(shape.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    fg &= ~edge
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), 8)
    glyph_h = [stats[i, cv2.CC_STAT_HEIGHT] for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 3]
    med_h = float(np.median(glyph_h)) if glyph_h else 8.0
    join = args.join or max(2, int(round(med_h * 0.45)))
    grouped = cv2.dilate(fg.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_RECT, (join * 2 + 1, 1)))
    m2, lbl2, stats2, _ = cv2.connectedComponentsWithStats(grouped, 8)

    elements = []
    for i in range(1, m2):
        x, y, w, h, area = [int(v) for v in stats2[i]]
        region = (lbl2[y:y + h, x:x + w] == i) & fg[y:y + h, x:x + w]
        ink_px = int(region.sum())
        if ink_px < 4:
            continue
        ys_, xs_ = np.where(region)
        x0, y0 = x + int(xs_.min()), y + int(ys_.min())
        w0, h0 = int(xs_.max() - xs_.min() + 1), int(ys_.max() - ys_.min() + 1)
        sub = img[y:y + h, x:x + w][region].astype(np.float32)
        dsub = de_surf[y:y + h, x:x + w][region]
        core = sub[dsub >= np.percentile(dsub, 60)] if len(dsub) > 5 else sub
        ink = np.median(core, axis=0)
        glyphs = int(len(np.unique(lbl[y0:y0 + h0, x0:x0 + w0][fg[y0:y0 + h0, x0:x0 + w0]])))
        el = {
            "id": len(elements) + 1,
            "box": {"x": x0, "y": y0, "w": w0, "h": h0},
            "center": {"x": round(x0 + w0 / 2, 1), "y": round(y0 + h0 / 2, 1)},
            "ink_color": color_info(ink),
            "ink_pixels": ink_px,
            "glyph_count": glyphs,
            "fill_ratio": round(ink_px / float(w0 * h0), 3),
            "font_size_if_caps_or_digits": round(h0 / 0.72, 1),
            "font_size_if_lowercase_x_height_only": round(h0 / 0.53, 1),
            "font_size_if_ascender_to_descender": round(h0 / 0.96, 1),
        }
        elements.append(el)
    elements.sort(key=lambda e: (e["box"]["y"] // max(4, int(med_h)), e["box"]["x"]))
    for k, e in enumerate(elements, 1):
        e["id"] = k

    # spacing helpers: gaps between vertically stacked elements
    for e in elements:
        b = e["box"]
        e["offset_from_surface"] = {"left": b["x"] - srect[0], "top": b["y"] - srect[1],
                                    "right": srect[0] + srect[2] - (b["x"] + b["w"]),
                                    "bottom": srect[1] + srect[3] - (b["y"] + b["h"])}

    result = {
        "component_size": {"w": W, "h": H},
        "surface": {
            "rect_in_crop": {"x": srect[0], "y": srect[1], "w": srect[2], "h": srect[3]},
            "color": color_info(surf_bgr),
            "solid_coverage": round(surf_cover, 3),
            "is_solid": surf_cover > 0.55,
            "corner_radius": radii,
            "note": ("surface is NOT a single solid colour (photo/gradient?) - sample gradients with "
                     "colors.py --line or use the original pixels as an asset") if surf_cover <= 0.55 else "",
        },
        "outside_surface": {
            "page_background": page_hex,
            "margin_in_crop": {"left": srect[0], "top": srect[1], "right": W - srect[0] - srect[2],
                               "bottom": H - srect[1] - srect[3]},
            "shadow_hint": meta.get("shadow_hint"),
        },
        "foreground_threshold_deltaE": thr,
        "element_join_px": join,
        "elements": elements,
    }
    write_json(os.path.join(cdir, "measure.json"), result)

    scale = 2 if max(W, H) < 600 else 1
    prev = cv2.resize(img, (W * scale, H * scale), interpolation=cv2.INTER_NEAREST)
    x, y, w, h = srect
    cv2.rectangle(prev, (x * scale, y * scale), ((x + w) * scale - 1, (y + h) * scale - 1), (255, 0, 255), 1)
    for e in elements:
        b = e["box"]
        cv2.rectangle(prev, (b["x"] * scale - 1, b["y"] * scale - 1),
                      ((b["x"] + b["w"]) * scale, (b["y"] + b["h"]) * scale), (0, 0, 255), 1)
        put_label(prev, str(e["id"]), (b["x"] * scale, max(10, b["y"] * scale - 2)), 0.35)
    save_png(os.path.join(cdir, "elements_preview.png"), prev)

    # Coordinate ruler image (3x zoom + pixel grid + axis numbers) for exact tracing
    rscale = 3 if max(W, H) <= 320 else (2 if max(W, H) <= 600 else 1)
    margin = 22
    canvas_img = np.full((H * rscale + margin, W * rscale + margin, 3), 248, np.uint8)
    enlarged = cv2.resize(img, (W * rscale, H * rscale), interpolation=cv2.INTER_NEAREST)
    for gx_px in range(0, W, 10):
        xx = gx_px * rscale
        alpha = 0.35 if gx_px % 50 == 0 else 0.16
        col = np.array([255, 80, 0] if gx_px % 50 == 0 else [180, 180, 180], np.float32)
        enlarged[:, xx] = np.clip(enlarged[:, xx] * (1 - alpha) + col * alpha, 0, 255).astype(np.uint8)
        if gx_px % 20 == 0:
            cv2.putText(canvas_img, str(gx_px), (margin + xx, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (60, 60, 60), 1, cv2.LINE_AA)
    for gy_px in range(0, H, 10):
        yy = gy_px * rscale
        alpha = 0.35 if gy_px % 50 == 0 else 0.16
        col = np.array([255, 80, 0] if gy_px % 50 == 0 else [180, 180, 180], np.float32)
        enlarged[yy, :] = np.clip(enlarged[yy, :] * (1 - alpha) + col * alpha, 0, 255).astype(np.uint8)
        if gy_px % 20 == 0:
            cv2.putText(canvas_img, str(gy_px), (2, margin + yy + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (60, 60, 60), 1, cv2.LINE_AA)
    canvas_img[margin:, margin:] = enlarged
    save_png(os.path.join(cdir, "ruler.png"), canvas_img)

    log(f"{cdir}: {W}x{H}")
    log(f"surface rect {srect}  colour {color_info(surf_bgr)['hex']}  solid={surf_cover:.0%}  "
        f"radius TL/TR/BL/BR = {radii['top_left']['radius_px']}/{radii['top_right']['radius_px']}/"
        f"{radii['bottom_left']['radius_px']}/{radii['bottom_right']['radius_px']}")
    for e in elements[:60]:
        b = e["box"]
        log(f"  #{e['id']:<3} x={b['x']:<4} y={b['y']:<4} w={b['w']:<4} h={b['h']:<4} ink {e['ink_color']['hex']}  "
            f"glyphs={e['glyph_count']}")
    if len(elements) > 60:
        log(f"  ... {len(elements) - 60} more elements in measure.json (repetitive pattern? "
            f"treat it as one grid/pattern element)")
    log(f"saved measure.json + elements_preview.png")


if __name__ == "__main__":
    main()
