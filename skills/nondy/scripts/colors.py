#!/usr/bin/env python3
"""STEP 3 - Measure exact colours from real pixels (never guess colours).

Usage:
    python colors.py <component_dir | image> [--region x,y,w,h]
                     [--point x,y]... [--line x1,y1,x2,y2 [--steps 8]]
                     [--top 12] [--no-save]

What you get:
  * palette  : SOLID colours = clusters of "flat" pixels (anti-aliasing and
               JPEG noise excluded), with coverage %. Use these for fills,
               backgrounds, borders, big text.
  * details  : colours of thin details (text, icons, lines). May contain
               anti-aliased blends - prefer measure.py ink colours for text.
  * points   : exact colour at given coordinates (3x3 median).
  * gradient : colour stops sampled along a line (for linear-gradient()).
Coordinates are relative to original.png of the component.
Result is saved to <component_dir>/colors.json (palette part is overwritten,
points/gradients are appended to "samples").
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    color_info, cv2, delta_e, hex_to_bgr, lab_of_bgr, load_bgr, log, np, parse_box,
    parse_point, read_json, to_lab, write_json,
)


def flat_mask(img, max_std=1.6):
    """Pixels whose 3x3 neighbourhood is (almost) uniform in Lab."""
    lab = to_lab(img)
    mean = cv2.blur(lab, (3, 3))
    sq = cv2.blur(lab * lab, (3, 3))
    std = np.sqrt(np.clip(sq - mean * mean, 0, None).sum(axis=2))
    return std < max_std


def cluster_colors(img, mask, top=12, merge_de=3.0, min_frac=0.002):
    """Greedy Lab clustering of the masked pixels. Returns list of dicts sorted
    by pixel count: bgr (median of members), count, coverage."""
    if mask is None:
        mask = np.ones(img.shape[:2], bool)
    px = img[mask].reshape(-1, 3)
    total_all = img.shape[0] * img.shape[1]
    if len(px) == 0:
        return []
    lab = to_lab(px.reshape(-1, 1, 3)).reshape(-1, 3)
    keys = np.round(lab / 2.0).astype(np.int32)
    uniq, inv, counts = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    order = np.argsort(-counts)
    centers, members = [], []
    bin_center = uniq.astype(np.float32) * 2.0
    for bi in order:
        c = bin_center[bi]
        for k, cc in enumerate(centers):
            if np.linalg.norm(cc - c) < merge_de:
                members[k].append(bi)
                break
        else:
            centers.append(c)
            members.append([bi])
    out = []
    for k, bins in enumerate(members):
        sel = np.isin(inv, np.array(bins))
        cnt = int(sel.sum())
        if cnt / total_all < min_frac and len(out) >= 3:
            continue
        bgr = np.median(px[sel].astype(np.float32), axis=0)
        out.append({"bgr": bgr, "count": cnt, "coverage": cnt / total_all})
    out.sort(key=lambda d: -d["count"])
    # second pass: merge clusters whose medians ended up close
    merged = []
    for d in out:
        for m in merged:
            if np.linalg.norm(lab_of_bgr(m["bgr"]) - lab_of_bgr(d["bgr"])) < merge_de:
                m["count"] += d["count"]
                m["coverage"] += d["coverage"]
                break
        else:
            merged.append(dict(d))
    return merged[:top]


def sample_point(img, x, y, r=1):
    h, w = img.shape[:2]
    x0, x1 = max(0, x - r), min(w, x + r + 1)
    y0, y1 = max(0, y - r), min(h, y + r + 1)
    return np.median(img[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32), axis=0)


def sample_line(img, x1, y1, x2, y2, steps=8):
    stops = []
    for i in range(steps + 1):
        t = i / steps
        x, y = int(round(x1 + (x2 - x1) * t)), int(round(y1 + (y2 - y1) * t))
        stops.append({"t": round(t * 100, 1), "x": x, "y": y, **color_info(sample_point(img, x, y, 2))})
    # linearity check: max deviation of mid stops from straight interpolation
    a, b = lab_of_bgr(hex_to_bgr(stops[0]["hex"])), lab_of_bgr(hex_to_bgr(stops[-1]["hex"]))
    dev = 0.0
    for s in stops[1:-1]:
        t = s["t"] / 100
        dev = max(dev, float(np.linalg.norm(lab_of_bgr(hex_to_bgr(s["hex"])) - (a + (b - a) * t))))
    return stops, round(dev, 2)


def palette_for(img, page_bg_hex=None, top=12):
    fm = flat_mask(img)
    solid = cluster_colors(img, fm, top=top)
    # detail colours: non-flat pixels far from every solid colour
    lab = to_lab(img)
    far = np.ones(img.shape[:2], bool)
    for s in solid[:6]:
        far &= delta_e(lab, lab_of_bgr(s["bgr"])) > 12
    details = cluster_colors(img, far & ~fm, top=8, merge_de=6.0, min_frac=0.0005)
    page_lab = lab_of_bgr(hex_to_bgr(page_bg_hex)) if page_bg_hex else None

    def fmt(lst, kind):
        res = []
        for d in lst:
            item = {**color_info(d["bgr"]), "coverage_pct": round(d["coverage"] * 100, 2), "kind": kind}
            if page_lab is not None and np.linalg.norm(lab_of_bgr(d["bgr"]) - page_lab) < 2.5:
                item["note"] = "same as page background (outside the component / corners)"
            res.append(item)
        return res

    return fmt(solid, "solid"), fmt(details, "detail")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", help="component dir (uses original.png) or an image path")
    ap.add_argument("--region", help="x,y,w,h sub-region")
    ap.add_argument("--point", action="append", default=[], help="x,y (repeatable)")
    ap.add_argument("--line", help="x1,y1,x2,y2 gradient sampling line")
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--label", default="", help="label stored with point/line samples")
    ap.add_argument("--no-save", action="store_true")
    args = ap.parse_args()

    is_dir = os.path.isdir(args.target)
    path = os.path.join(args.target, "original.png") if is_dir else args.target
    img = load_bgr(path)
    meta = read_json(os.path.join(args.target, "meta.json"), {}) if is_dir else {}
    page_bg = meta.get("page_background")
    out_path = os.path.join(args.target, "colors.json") if is_dir else None
    data = read_json(out_path, {}) if out_path else {}
    data.setdefault("samples", [])

    if args.point or args.line:
        for p in args.point:
            x, y = parse_point(p)
            c = color_info(sample_point(img, x, y))
            log(f"point ({x},{y}) {c['hex']}  {c['rgb']}  {c['hsl']}")
            data["samples"].append({"type": "point", "label": args.label, "x": x, "y": y, **c})
        if args.line:
            x1, y1, x2, y2 = parse_box(args.line)
            stops, dev = sample_line(img, x1, y1, x2, y2, args.steps)
            log(f"gradient ({x1},{y1})->({x2},{y2})  linear-deviation dE={dev} "
                f"({'linear 2-stop OK' if dev < 3 else 'use multiple stops'})")
            for s in stops:
                log(f"   {s['t']:5.1f}%  {s['hex']}  at ({s['x']},{s['y']})")
            data["samples"].append({"type": "gradient", "label": args.label, "from": [x1, y1],
                                    "to": [x2, y2], "linear_deviation_dE": dev, "stops": stops})
    else:
        region = None
        if args.region:
            x, y, w, h = parse_box(args.region)
            img = img[y:y + h, x:x + w]
            region = [x, y, w, h]
        solid, details = palette_for(img, page_bg, args.top)
        log(f"{path}{' region ' + str(region) if region else ''}  ({img.shape[1]}x{img.shape[0]})")
        log("SOLID colours (flat areas):")
        for c in solid:
            log(f"   {c['hex']}  {c['coverage_pct']:6.2f}%  {c['rgb']:<20} {c.get('note', '')}")
        log("DETAIL colours (text/icons/lines, may include AA blends):")
        for c in details:
            log(f"   {c['hex']}  {c['coverage_pct']:6.2f}%  {c['rgb']}")
        key = "palette" if not region else f"region_{'_'.join(map(str, region))}"
        data[key] = {"solid": solid, "details": details}

    if out_path and not args.no_save:
        write_json(out_path, data)
        log(f"saved {out_path}")


if __name__ == "__main__":
    main()
