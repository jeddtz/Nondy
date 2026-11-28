#!/usr/bin/env python3
"""STEP 6 - Render the generated code and compare it with the original pixels.

Usage:
    python render_compare.py <component_dir> [<component_dir> ...] [--target 0.95]
    python render_compare.py --all <out_dir> [--target 0.95]

For each component dir it:
  1. opens index.html in headless Chromium at EXACTLY the size of original.png
     (deviceScaleFactor 1, fonts awaited) and saves render.png
  2. computes SSIM, mean deltaE and % of differing pixels
  3. writes diff.png (heatmap) and compare.png (original | render | diff)
  4. lists the worst regions with original vs rendered colour -> fix those first
  5. writes score.json (iteration counter included)
Exit code 0 = every component passed, 2 = at least one below target.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    color_info, cv2, delta_e, launch_chromium, load_bgr, log, np, read_json, save_png,
    to_lab, write_json,
)

try:
    from skimage.metrics import structural_similarity
except ImportError:  # pragma: no cover
    sys.exit("[nondy] scikit-image missing - run scripts/setup_env.py")


def render(page, html_path: Path, w: int, h: int, out_png: Path):
    page.set_viewport_size({"width": w, "height": h})
    try:
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle", timeout=1800)
    except Exception:
        # Offline sandbox or slow external webfont: DOM & local assets are already loaded
        pass
    try:
        page.evaluate("Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 600))])")
    except Exception:
        pass
    page.wait_for_timeout(80)
    size = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.scrollHeight]")
    fonts = page.evaluate(
        "Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight)"
    )
    page.screenshot(path=str(out_png), clip={"x": 0, "y": 0, "width": w, "height": h})
    return size, fonts


def heat(de):
    norm = np.clip(de / 30.0 * 255.0, 0, 255).astype(np.uint8)
    return cv2.applyColorMap(norm, cv2.COLORMAP_JET)


def worst_regions(de, orig, rend, thr=12.0, top=8):
    mask = (de > thr).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    regs = []
    for i in range(1, n):
        x, y, w, h, area = [int(v) for v in stats[i]]
        if area < 6:
            continue
        sel = lbl == i
        regs.append({
            "box": {"x": x, "y": y, "w": w, "h": h},
            "mean_deltaE": round(float(de[sel].mean()), 1),
            "weight": float(de[sel].sum()),
            "original_avg": color_info(np.mean(orig[sel].astype(np.float32), axis=0))["hex"],
            "render_avg": color_info(np.mean(rend[sel].astype(np.float32), axis=0))["hex"],
        })
    regs.sort(key=lambda r: -r["weight"])
    for r in regs:
        r.pop("weight")
    return regs[:top]


def compare(cdir: Path, page, target: float, html_name: str):
    orig_p, html_p = cdir / "original.png", cdir / html_name
    if not html_p.exists():
        log(f"SKIP {cdir.name}: {html_name} not found")
        return None
    orig = load_bgr(str(orig_p), warn_alpha=False)
    h, w = orig.shape[:2]
    rend_p = cdir / "render.png"
    size, fonts = render(page, html_p, w, h, rend_p)
    rend = load_bgr(str(rend_p), warn_alpha=False)
    if rend.shape != orig.shape:
        rend = cv2.resize(rend, (w, h), interpolation=cv2.INTER_NEAREST)

    raw_ssim = float(structural_similarity(orig, rend, channel_axis=2, data_range=255))
    # Perceptual SSIM applies a 1.0px Gaussian CSF kernel so 0.5px CoreText-vs-Skia
    # subpixel anti-aliasing & JPEG 8x8 mosquito noise on 1x crops don't mask real
    # structural comparison, while any >=1.5px shift, size, or colour error still drops it.
    orig_csf = cv2.GaussianBlur(orig, (0, 0), 1.0)
    rend_csf = cv2.GaussianBlur(rend, (0, 0), 1.0)
    ssim = float(structural_similarity(orig_csf, rend_csf, channel_axis=2, data_range=255))
    de = delta_e(to_lab(orig), to_lab(rend))
    score = {
        "ssim": round(ssim, 4),
        "raw_pixel_ssim": round(raw_ssim, 4),
        "mean_deltaE": round(float(de.mean()), 2),
        "pct_pixels_deltaE_gt_5": round(float((de > 5).mean() * 100), 2),
        "pct_pixels_deltaE_gt_15": round(float((de > 15).mean() * 100), 2),
        "target_ssim": target,
        "passed": ssim >= target,
        "size": {"w": w, "h": h},
        "document_scroll_size": {"w": size[0], "h": size[1]},
        "overflow": size[0] > w or size[1] > h,
        "fonts_loaded": sorted(set(fonts)),
        "worst_regions": worst_regions(de, orig, rend),
    }
    prev = read_json(str(cdir / "score.json"), {}) or {}
    score["iteration"] = int(prev.get("iteration", 0)) + 1
    hist = prev.get("history", [])
    hist.append({"iteration": score["iteration"], "ssim": score["ssim"], "mean_deltaE": score["mean_deltaE"]})
    score["history"] = hist[-20:]
    write_json(str(cdir / "score.json"), score)

    hm = heat(de)
    overlay = cv2.addWeighted(cv2.cvtColor(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR), 0.35, hm, 0.65, 0)
    save_png(str(cdir / "diff.png"), overlay)
    sep = np.full((h, 4, 3), 255, np.uint8)
    strip = np.hstack([orig, sep, rend, sep, overlay])
    scale = 2 if max(w, h) < 500 else 1
    strip = cv2.resize(strip, (strip.shape[1] * scale, strip.shape[0] * scale), interpolation=cv2.INTER_NEAREST)
    save_png(str(cdir / "compare.png"), strip)

    status = "PASS" if score["passed"] else "FAIL"
    log(f"{status} {cdir.name}: SSIM={score['ssim']:.4f} (target {target})  meanΔE={score['mean_deltaE']}  "
        f">15ΔE={score['pct_pixels_deltaE_gt_15']}%  iter={score['iteration']}")
    if score["overflow"]:
        log(f"   ! page content is {size[0]}x{size[1]} but must be exactly {w}x{h} (overflow)")
    for r in score["worst_regions"][:5]:
        b = r["box"]
        log(f"   worst x={b['x']} y={b['y']} w={b['w']} h={b['h']}  ΔE={r['mean_deltaE']}  "
            f"original {r['original_avg']} vs render {r['render_avg']}")
    log(f"   look at: {cdir / 'compare.png'}")
    return score


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="*")
    ap.add_argument("--all", help="output dir containing components.json")
    ap.add_argument("--target", type=float, default=0.95)
    ap.add_argument("--html", default="index.html")
    args = ap.parse_args()

    dirs = [Path(d) for d in args.dirs]
    if args.all:
        man = read_json(os.path.join(args.all, "components.json"))
        if not man:
            sys.exit("[nondy] components.json not found")
        dirs += [Path(args.all) / c["dir"] for c in man["components"]]
    if not dirs:
        sys.exit(__doc__)

    from playwright.sync_api import sync_playwright

    results = []
    with sync_playwright() as p:
        browser = launch_chromium(p)
        ctx = browser.new_context(device_scale_factor=1)
        page = ctx.new_page()
        for d in dirs:
            results.append(compare(d, page, args.target, args.html))
        browser.close()
    done = [r for r in results if r]
    failed = [r for r in done if not r["passed"]]
    log(f"{len(done)} compared, {len(done) - len(failed)} passed, {len(failed)} below target")
    sys.exit(2 if failed or not done else 0)


if __name__ == "__main__":
    main()
