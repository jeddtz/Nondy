#!/usr/bin/env python3
"""STEP 7 - Build the final deliverables.

Usage:
    python report.py <out_dir>

Reads components.json + every component's meta/colors/measure/spec/score/assets
json and writes:
    REPORT.md           human summary: components, fonts, colours, fidelity
    design-tokens.json  every colour + typography style, de-duplicated
    index.html          gallery: original vs live code side by side
"""
from __future__ import annotations

import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import log, read_json, write_json  # noqa: E402


def swatch_md(hex_):
    return f"`{hex_}`"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    man = read_json(os.path.join(out, "components.json"))
    if not man:
        sys.exit("[nondy] components.json not found")

    comps = []
    tokens_colors, tokens_fonts = {}, {}
    for c in man["components"]:
        d = os.path.join(out, c["dir"])
        spec = read_json(os.path.join(d, "spec.json"), {}) or {}
        score = read_json(os.path.join(d, "score.json"), {}) or {}
        colors = read_json(os.path.join(d, "colors.json"), {}) or {}
        measure = read_json(os.path.join(d, "measure.json"), {}) or {}
        assets = read_json(os.path.join(d, "assets.json"), []) or []
        name = spec.get("name") or c.get("name") or f"Component {c['id']}"
        comps.append({"c": c, "d": d, "spec": spec, "score": score, "colors": colors,
                      "measure": measure, "assets": assets, "name": name})
        for col in spec.get("colors", []):
            hx = col.get("hex", "").upper()
            if not hx:
                continue
            t = tokens_colors.setdefault(hx, {"hex": hx, "roles": set(), "components": set()})
            t["roles"].add(col.get("role", ""))
            t["components"].add(name)
        for f in spec.get("fonts", []):
            key = (f.get("family"), f.get("weight"), f.get("size_px"))
            t = tokens_fonts.setdefault(key, {**{k: f.get(k) for k in (
                "family", "fallbacks", "weight", "size_px", "line_height_px", "letter_spacing_px",
                "confidence", "google_fonts_url")}, "roles": set(), "components": set()})
            t["roles"].add(f.get("role", ""))
            t["components"].add(name)

    tokens = {
        "source": man.get("source"),
        "page_background": man.get("page_background"),
        "colors": [{**v, "roles": sorted(r for r in v["roles"] if r), "components": sorted(v["components"])}
                   for v in tokens_colors.values()],
        "typography": [{**v, "roles": sorted(r for r in v["roles"] if r), "components": sorted(v["components"])}
                       for v in tokens_fonts.values()],
    }
    write_json(os.path.join(out, "design-tokens.json"), tokens)

    # ---------------- REPORT.md ----------------
    L = [f"# UI Component Extraction Report", "",
         f"- Source: `{man.get('source')}` ({man['size'][0]}x{man['size'][1]} px)",
         f"- Page background: `{man['page_background']['hex']}`",
         f"- Components: **{len(comps)}**", ""]
    L += ["## Summary", "", "| # | Component | Size | Fonts | SSIM | Status |", "|---|---|---|---|---|---|"]
    for k in comps:
        b = k["c"]["box"]
        fams = ", ".join(sorted({f.get("family", "?") for f in k["spec"].get("fonts", [])})) or "-"
        s = k["score"]
        ssim = f"{s['ssim']:.3f}" if "ssim" in s else "-"
        st = ("PASS" if s.get("passed") else "BELOW TARGET") if s else "NOT VERIFIED"
        L.append(f"| {k['c']['id']} | [{k['name']}]({k['c']['dir']}/index.html) | {b[2]}x{b[3]} | {fams} | {ssim} | {st} |")
    L += ["", "## Fonts (all components)", "",
          "| Family | Weight | Size | Line height | Letter spacing | Confidence | Used in |", "|---|---|---|---|---|---|---|"]
    for f in tokens["typography"]:
        L.append(f"| {f.get('family')} | {f.get('weight')} | {f.get('size_px')}px | {f.get('line_height_px')} | "
                 f"{f.get('letter_spacing_px')} | {f.get('confidence')} | {', '.join(f['components'])} |")
    L += ["", "## Colours (all components)", "", "| Hex | Roles | Used in |", "|---|---|---|"]
    for col in sorted(tokens["colors"], key=lambda x: x["hex"]):
        L.append(f"| {swatch_md(col['hex'])} | {', '.join(col['roles'])} | {', '.join(col['components'])} |")
    L += [""]
    for k in comps:
        c, spec, s = k["c"], k["spec"], k["score"]
        b = c["box"]
        L += [f"## {c['id']} · {k['name']}", "",
              f"![original]({c['dir']}/original.png)", "",
              f"- Position in source: x={b[0]}, y={b[1]}, {b[2]}x{b[3]} px",
              f"- Code: [`index.html`]({c['dir']}/index.html) · [`styles.css`]({c['dir']}/styles.css) · "
              f"[`Component.tsx`]({c['dir']}/Component.tsx)"]
        if s:
            L.append(f"- Fidelity: SSIM **{s.get('ssim')}**, mean ΔE {s.get('mean_deltaE')}, "
                     f"{s.get('pct_pixels_deltaE_gt_15')}% px with ΔE>15, iterations {s.get('iteration')}")
        if spec.get("description"):
            L.append(f"- {spec['description']}")
        if spec.get("fonts"):
            L += ["", "| Role | Text | Family | Weight | Size | Line height | Color | Confidence |",
                  "|---|---|---|---|---|---|---|---|"]
            for f in spec["fonts"]:
                L.append(f"| {f.get('role')} | {f.get('sample_text', '')} | {f.get('family')} | {f.get('weight')} | "
                         f"{f.get('size_px')}px | {f.get('line_height_px')} | `{f.get('color', '')}` | {f.get('confidence')} |")
        if spec.get("colors"):
            L += ["", "| Role | Hex | Note |", "|---|---|---|"]
            for col in spec["colors"]:
                L.append(f"| {col.get('role')} | `{col.get('hex')}` | {col.get('note', '')} |")
        if k["assets"]:
            L += ["", "Assets taken from original pixels: " + ", ".join(f"`{a['file']}`" for a in k["assets"])]
        if spec.get("notes"):
            L += ["", f"> {spec['notes']}"]
        L.append(f"\n![compare]({c['dir']}/compare.png)\n" if os.path.exists(os.path.join(k['d'], 'compare.png')) else "")
    with open(os.path.join(out, "REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")

    # ---------------- gallery ----------------
    cards = []
    for k in comps:
        c, s = k["c"], k["score"]
        w, h = c["box"][2], c["box"][3]
        fonts = "".join(f"<li>{html.escape(str(f.get('role')))}: <b>{html.escape(str(f.get('family')))}</b> "
                        f"{f.get('weight')} · {f.get('size_px')}px</li>" for f in k["spec"].get("fonts", []))
        sw = "".join(f"<span class='sw' title='{html.escape(str(col.get('role')))}' style='background:{col.get('hex')}'>"
                     f"</span><code>{col.get('hex')}</code> " for col in k["spec"].get("colors", []))
        ssim = f"SSIM {s['ssim']:.3f}" if "ssim" in s else "not verified"
        cls = "ok" if s.get("passed") else "bad"
        cards.append(f"""
<section>
  <h2>{c['id']} · {html.escape(k['name'])} <span class="{cls}">{ssim}</span></h2>
  <div class="pair">
    <figure><img src="{c['dir']}/original.png" width="{w}" height="{h}"><figcaption>original</figcaption></figure>
    <figure><iframe src="{c['dir']}/index.html" width="{w}" height="{h}" scrolling="no"></iframe><figcaption>code</figcaption></figure>
  </div>
  <ul>{fonts}</ul><p>{sw}</p>
</section>""")
    gallery = f"""<!doctype html><html><head><meta charset="utf-8"><title>nondy · extracted components</title>
<style>
body{{font:14px/1.5 system-ui,sans-serif;margin:32px;background:#f5f5f7;color:#111}}
section{{background:#fff;border-radius:12px;padding:20px;margin:0 0 24px;box-shadow:0 1px 3px #0001}}
.pair{{display:flex;gap:24px;flex-wrap:wrap;align-items:flex-start}}
figure{{margin:0}} figcaption{{color:#888;font-size:12px}} iframe{{border:0;display:block}}
img{{display:block;image-rendering:auto}}
.sw{{display:inline-block;width:14px;height:14px;border-radius:3px;border:1px solid #0002;vertical-align:middle;margin-right:4px}}
.ok{{color:#0a7d32;font-size:13px}} .bad{{color:#c0392b;font-size:13px}} code{{font-size:12px;margin-right:8px}}
</style></head><body><h1>Extracted components ({len(comps)})</h1>{''.join(cards)}</body></html>"""
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(gallery)

    log(f"wrote {os.path.join(out, 'REPORT.md')}")
    log(f"wrote {os.path.join(out, 'design-tokens.json')}")
    log(f"wrote {os.path.join(out, 'index.html')}  (open in a browser)")
    missing = [k["c"]["id"] for k in comps if not k["spec"]]
    if missing:
        log(f"WARNING: no spec.json for components {', '.join(missing)} (fonts/colours missing in report)")


if __name__ == "__main__":
    main()
