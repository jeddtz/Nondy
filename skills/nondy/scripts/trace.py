#!/usr/bin/env python3
"""STEP 3c - Exact pixel tracing for icons, glyphs, dot-matrix grids, and charts.

Sub-commands / modes:
  1. Zoom any sub-region with a 1px & 5px coordinate ruler (to inspect font glyphs
     or hand-trace custom SVG icons accurately):
       python trace.py <component_dir> --zoom x,y,w,h [--scale 10] [-o zoom.png]

  2. Read a dot-matrix / LED / cell grid directly from pixels (100% accurate on/off
     matrix + pitch + colours):
       python trace.py <component_dir> --grid x,y,w,h --cols C --rows R

  3. Trace a coloured sparkline / line chart inside a box into SVG <path> points:
       python trace.py <component_dir> --curve x,y,w,h --color "#388E53" [--tol 22] [--step 2]
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    color_info, cv2, delta_e, hex_to_bgr, lab_of_bgr, load_bgr, log, np, parse_box,
    save_png, to_lab, write_json,
)


def make_zoom(img, box, scale, out_path):
    H, W = img.shape[:2]
    x, y, w, h = box
    x, y = max(0, x), max(0, y)
    w, h = min(W - x, w), min(H - y, h)
    sub = img[y:y + h, x:x + w]
    big = cv2.resize(sub, (w * scale, h * scale), interpolation=cv2.INTER_NEAREST)
    for ix in range(w + 1):
        px = min(w * scale - 1, ix * scale)
        a = 0.45 if ix % 5 == 0 else 0.18
        col = np.array([255, 90, 0] if ix % 5 == 0 else [160, 160, 160], np.float32)
        big[:, px] = np.clip(big[:, px] * (1 - a) + col * a, 0, 255).astype(np.uint8)
    for iy in range(h + 1):
        py = min(h * scale - 1, iy * scale)
        a = 0.45 if iy % 5 == 0 else 0.18
        col = np.array([255, 90, 0] if iy % 5 == 0 else [160, 160, 160], np.float32)
        big[py, :] = np.clip(big[py, :] * (1 - a) + col * a, 0, 255).astype(np.uint8)
    margin = 24
    canvas = np.full((h * scale + margin, w * scale + margin, 3), 250, np.uint8)
    canvas[margin:, margin:] = big
    step_lbl = 5 if max(w, h) <= 40 else 10
    for ix in range(0, w + 1, step_lbl):
        cv2.putText(canvas, str(ix), (margin + min(w * scale - 12, ix * scale), 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, (40, 40, 40), 1, cv2.LINE_AA)
    for iy in range(0, h + 1, step_lbl):
        cv2.putText(canvas, str(iy), (2, margin + min(h * scale - 2, iy * scale + 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, (40, 40, 40), 1, cv2.LINE_AA)
    save_png(out_path, canvas)
    log(f"saved {out_path}  (local 0..{w} x 0..{h}; add ({x},{y}) for component coords)")


def read_grid(img, box, cols, rows, cdir):
    x, y, w, h = box
    sub = img[y:y + h, x:x + w]
    lab = to_lab(sub)
    pitch_x = w / float(cols)
    pitch_y = h / float(rows)
    samples = np.zeros((rows, cols, 3), np.float32)
    bgr_samples = np.zeros((rows, cols, 3), np.float32)
    for r in range(rows):
        cy = int(round((r + 0.5) * pitch_y))
        for c in range(cols):
            cx = int(round((c + 0.5) * pitch_x))
            y0, y1 = max(0, cy - 1), min(h, cy + 2)
            x0, x1 = max(0, cx - 1), min(w, cx + 2)
            samples[r, c] = np.median(lab[y0:y1, x0:x1].reshape(-1, 3), axis=0)
            bgr_samples[r, c] = np.median(sub[y0:y1, x0:x1].reshape(-1, 3), axis=0)
    # 2-means in Lab to separate ON vs OFF cells
    flat_lab = samples.reshape(-1, 3)
    lo = flat_lab[np.argmin(flat_lab[:, 0])]
    hi = flat_lab[np.argmax(flat_lab[:, 0])]
    c1, c2 = lo.copy(), hi.copy()
    for _ in range(15):
        d1 = np.linalg.norm(flat_lab - c1, axis=1)
        d2 = np.linalg.norm(flat_lab - c2, axis=1)
        sel = d1 < d2
        if sel.any():
            c1 = flat_lab[sel].mean(axis=0)
        if (~sel).any():
            c2 = flat_lab[~sel].mean(axis=0)
    # Usually "on" cells have higher contrast vs surface corners; if c1 & c2 are
    # nearly identical (<10 dE), the entire grid has uniform state (all off).
    if float(np.linalg.norm(c1 - c2)) < 10.0:
        on_mask = np.zeros((rows, cols), dtype=bool)
        on_bgr = np.median(bgr_samples.reshape(-1, 3), axis=0)
        off_bgr = on_bgr
    else:
        bg_lab = np.median(np.vstack([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]]), axis=0)
        on_is_1 = np.linalg.norm(c1 - bg_lab) >= np.linalg.norm(c2 - bg_lab)
        on_mask = (sel if on_is_1 else ~sel).reshape(rows, cols)
        flat_bgr = bgr_samples.reshape(-1, 3)
        on_bgr = np.median(flat_bgr[on_mask.reshape(-1)], axis=0)
        off_bgr = np.median(flat_bgr[~on_mask.reshape(-1)], axis=0)
    matrix_rows = ["".join("#" if on_mask[r, c] else "." for c in range(cols)) for r in range(rows)]
    data = {
        "box": {"x": x, "y": y, "w": w, "h": h},
        "cols": cols,
        "rows": rows,
        "pitch_x": round(pitch_x, 3),
        "pitch_y": round(pitch_y, 3),
        "on_color": color_info(on_bgr),
        "off_color": color_info(off_bgr),
        "matrix": matrix_rows,
    }
    out_json = os.path.join(cdir, "grid_trace.json")
    write_json(out_json, data)
    log(f"grid {cols}x{rows} in ({x},{y},{w},{h})  pitch={pitch_x:.2f}x{pitch_y:.2f}  "
        f"on={data['on_color']['hex']}  off={data['off_color']['hex']}")
    for r_str in matrix_rows:
        print("  " + r_str)
    log(f"saved {out_json}")


def trace_curve(img, box, target_hex, tol, step, cdir):
    x, y, w, h = box
    sub = img[y:y + h, x:x + w]
    lab = to_lab(sub)
    pts = []
    if target_hex:
        de = delta_e(lab, lab_of_bgr(hex_to_bgr(target_hex)))
        for ix in range(0, w, max(1, step)):
            col_de = de[:, ix]
            hits = np.where(col_de <= tol)[0]
            if len(hits):
                best = hits[np.argsort(col_de[hits])[:3]]
                pts.append([ix, round(float(np.mean(best)), 2)])
    else:
        # Auto mode: estimate background from top 2 rows of the chart box, then
        # find the topmost contrast ridge (the stroke along the top of an area/line chart)
        bg_lab = np.median(lab[:2, :, :].reshape(-1, 3), axis=0)
        de_bg = delta_e(lab, bg_lab)
        thr = max(6.0, float(np.percentile(de_bg[:2, :], 95)) * 2.2)
        xs = list(range(0, w, max(1, step)))
        if xs[-1] != w - 1:
            xs.append(w - 1)
        for ix in xs:
            col = de_bg[:, ix]
            above = np.where(col >= thr)[0]
            if not len(above):
                continue
            y0 = int(above[0])
            # Refine around the initial ridge peak (within 5px window below first hit)
            win = col[y0:min(h, y0 + 5)]
            peak_off = int(np.argmax(win))
            py = y0 + peak_off
            pts.append([ix, round(float(py), 2)])

    # Measure stroke colour along traced points & vertical fill stops
    stroke_hex = target_hex
    if pts:
        sample_bgrs = [sub[min(h - 1, max(0, int(round(py)))), px] for px, py in pts]
        stroke_hex = color_info(np.percentile(np.array(sample_bgrs, np.float32), 75, axis=0))["hex"]
    svg_line = " ".join(f"{'M' if i == 0 else 'L'}{p[0]},{p[1]}" for i, p in enumerate(pts))
    svg_area = f"{svg_line} L{pts[-1][0]},{h} L{pts[0][0]},{h} Z" if pts else ""
    data = {
        "box": {"x": x, "y": y, "w": w, "h": h},
        "measured_stroke_color": stroke_hex,
        "points_count": len(pts),
        "points": pts,
        "svg_viewBox": f"0 0 {w} {h}",
        "svg_line_d": svg_line,
        "svg_area_d": svg_area,
    }
    out_json = os.path.join(cdir, "curve_trace.json")
    write_json(out_json, data)
    log(f"traced {len(pts)} points in ({x},{y},{w},{h}), stroke≈{stroke_hex} -> {out_json}")
    log(f'SVG viewBox="0 0 {w} {h}"  d="{svg_line[:120]}{"..." if len(svg_line) > 120 else ""}"')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("component_dir")
    ap.add_argument("--zoom", help="x,y,w,h region to zoom with 1px grid")
    ap.add_argument("--scale", type=int, default=10)
    ap.add_argument("-o", "--out", help="output PNG path for --zoom")
    ap.add_argument("--grid", help="x,y,w,h bounding box of cell/dot grid")
    ap.add_argument("--cols", type=int)
    ap.add_argument("--rows", type=int)
    ap.add_argument("--curve", help="x,y,w,h bounding box of coloured line/sparkline")
    ap.add_argument("--color", help="#RRGGBB target curve colour")
    ap.add_argument("--tol", type=float, default=22.0, help="deltaE tolerance for --curve")
    ap.add_argument("--step", type=int, default=2, help="x step in px for --curve")
    args = ap.parse_args()

    img = load_bgr(os.path.join(args.component_dir, "original.png"))
    if args.zoom:
        b = parse_box(args.zoom)
        out_p = args.out or os.path.join(args.component_dir, f"zoom_{b[0]}_{b[1]}_{b[2]}_{b[3]}.png")
        make_zoom(img, b, args.scale, out_p)
    elif args.grid:
        if not (args.cols and args.rows):
            sys.exit("[nondy] --grid requires --cols and --rows")
        read_grid(img, parse_box(args.grid), args.cols, args.rows, args.component_dir)
    elif args.curve:
        trace_curve(img, parse_box(args.curve), args.color, args.tol, args.step, args.component_dir)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
