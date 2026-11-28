---
name: nondy
description: >-
  Use this skill whenever the user provides a UI image, screenshot, mockup,
  Dribbble/Behance shot, or canvas (PNG/JPG/WebP) and wants to split/separate all
  UI components from the image, generate 1:1 pixel-faithful code (HTML/CSS +
  React TSX) for every component without changing anything, and identify all
  fonts and colours used per component. Triggers include: "pisahkan komponen dari
  gambar ini", "split this UI image into components", "slice this design",
  "extract UI components and code", "convert screenshot to exact components",
  "detect fonts and colors from UI image".
---

# nondy — Exact-Replica UI Component Extractor

You turn **one UI image/canvas** into **N standalone, verified UI components** with:
1. **Lossless pixel crops** of every component (`original.png`).
2. **Exact-replica code** (`index.html` + `styles.css` + `Component.tsx`) verified via automated headless-browser rendering and pixel diffing (`SSIM` + `ΔE` heatmap).
3. **Complete typography & colour report** per component and globally (`spec.json`, `design-tokens.json`, `REPORT.md`, side-by-side `index.html` gallery).

---

## THE ZERO-MODIFICATION CONTRACT ("COPY-PASTE" MANDATE)

Your job is **forensic replication**, NOT redesign. Treat `original.png` as immutable law.
If someone places `original.png` and your rendered `index.html` side by side at 100% zoom, they must look like a copy-paste of the exact same component.

### Strictly Forbidden (Zero Tolerance)
- **NO text changes**: Never translate, reword, fix typos, change letter case, alter punctuation, or reformat numbers/currencies (`$ 113,760.40 USD` keeps the space after `$`; Korean `논리와 감성의 경계에서...` stays Korean; `+25` keeps `+`).
- **NO layout "cleanup"**: Never center an off-center element, never equalize asymmetric padding, never snap `19px` or `42.5px` to an `8px` grid, and never switch absolute coordinates to approximate flex/grid gaps unless the resulting pixel coordinates are 100% identical.
- **NO framework token guessing**: Never use Tailwind default colours (`#3b82f6`, `#111827`), generic `#000000`/`#ffffff`, or arbitrary `border-radius: 12px`. Every single hex colour, pixel coordinate, size, radius, and shadow MUST come from script measurements.
- **NO icon substitution**: Never swap a custom icon for a "similar" Lucide/FontAwesome/Heroicon glyph if stroke weight, proportions, corner caps, or details differ even slightly. Zoom in with `trace.py --zoom` and write exact inline `<svg>` paths, or extract raster/multicolour icons with `extract_asset.py`.
- **NO redrawing photography or brand marks**: Never recreate portraits, avatars, album art, 3D renders, Bitcoin/Spotify/brand logos, or complex photographic/mesh textures with CSS gradients or placeholders. Always crop the exact source pixels via `extract_asset.py`.
- **NO invented data**: Never make up random points for a sparkline/chart, approximate dot-matrix cells, or guess clock hand angles. Trace them directly from pixel coordinates (`trace.py --curve`, `trace.py --grid`, `ruler.png`).
- **NO metric gaming**: Never set the whole `original.png` as a full-card background image with invisible HTML on top, and never add `filter: blur()` to hide mismatches.

Read [references/fidelity-rules.md](./references/fidelity-rules.md) before writing code for any component.

---

## Pipeline Overview

Execute all 7 stages in order. Do not skip any stage.

1. **Bootstrap Environment** (`setup_env.py`)
2. **Segment & Verify Boxes** (`segment.py` + `rename.py`)
3. **Forensic Measurement** (`measure.py` + `colors.py` + `trace.py`)
4. **Font Identification** ([references/font-identification.md](./references/font-identification.md))
5. **Asset Extraction & Code Authoring** (`extract_asset.py` + [references/code-templates.md](./references/code-templates.md))
6. **Render, Diff & Fix Loop** (`render_compare.py` — mandatory until `SSIM >= 0.95`)
7. **Deliverables & Final Report** (`report.py`)

---

## Stage 0 — Paths & Environment Setup

Let `SKILL_DIR` be the directory containing this `SKILL.md`. All OpenCV/Playwright helpers live in `SKILL_DIR/scripts/`.

1. Check or initialize the isolated virtualenv (`SKILL_DIR/.venv`):
   ```bash
   python3 SKILL_DIR/scripts/setup_env.py --check || python3 SKILL_DIR/scripts/setup_env.py
   ```
   *(Note: `setup_env.py` automatically uses system Google Chrome/Edge/Brave/Chromium if installed, and only downloads Playwright's Chromium if no local browser is found.)*
2. Capture the printed `PYTHON=<path>` interpreter (referred to below as `$PY`). Always run scripts with `$PY`, never bare `python3`.
3. Set `$OUT` to `./ui-extract/<image-slug>` inside the user's workspace unless the user requested another folder.

---

## Stage 1 — Segment the Image into Individual Components

Run OpenCV contour + edge-gradient segmentation:

```bash
$PY SKILL_DIR/scripts/segment.py <input-image> -o $OUT --clean
```

### Mandatory Visual Gate
Immediately **view `$OUT/segments_preview.png`** with your image-reading tool and check every red bounding box:
- Does every UI component on the canvas have **exactly one** tight box?
- Are all borders, pills, outer rings (e.g. analog clock bezel), and subtle white-on-light cards completely inside their box without clipping?
- Were any two separate components accidentally merged, or was one component split into pieces?

If **anything** is imperfect, re-run `segment.py` before proceeding:

| Issue seen in `segments_preview.png` | Command adjustment |
|---|---|
| Two nearby components merged into one box | `--close 2` or higher `--threshold 4.5` |
| One component split into multiple boxes | `--merge-gap 12` (merges boxes within 12px) |
| White/light card clipped against light background | `--threshold 2.0` or `--no-tighten` |
| Tiny background specks detected as components | `--min-area 0.004` |
| Complex/non-uniform canvas background | Write `$OUT/boxes.json` manually: `[{"box":[x,y,w,h],"name":"..."}]` and run `--boxes $OUT/boxes.json` |

Once every box is accurate, inspect each `components/NN-component/original.png` and give every component a clear descriptive name:

```bash
$PY SKILL_DIR/scripts/rename.py $OUT 01 "Next Flight Card"
$PY SKILL_DIR/scripts/rename.py $OUT 02 "Analog Clock"
```

---

## Stage 2 — Forensic Pixel Measurement (Zero Eyeballing)

For **every** component directory `$COMP = $OUT/components/NN-slug`, run both measurement scripts:

```bash
$PY SKILL_DIR/scripts/measure.py $COMP
$PY SKILL_DIR/scripts/colors.py  $COMP
```

### What these scripts produce (read & view all of them!)
1. **`$COMP/measure.json`**:
   - `surface.rect_in_crop` (`x, y, w, h`): exact card/container bounds inside the crop.
   - `surface.color` & `surface.is_solid`: primary surface fill and whether it is solid vs gradient/photo.
   - `surface.corner_radius`: fitted `top_left`, `top_right`, `bottom_left`, `bottom_right` radii in `px` + `is_pill_or_circle`.
   - `outside_surface`: `page_background` hex and `shadow_hint` per side.
   - `elements[]`: every detected foreground element (text word/line, icon, divider, dot) with exact `box` (`x, y, w, h`), `ink_color` (core non-anti-aliased ink hex/rgb/hsl), and starting `font_size_*` estimates.
2. **`$COMP/elements_preview.png`**: 2× enlarged image with numbered element boxes corresponding to `measure.json`. **View this image.**
3. **`$COMP/ruler.png`**: Enlarged image overlaid with a 10px/50px pixel coordinate grid and axis numbers. **View this image** whenever placing icons, hands, dividers, or custom SVG shapes.
4. **`$COMP/colors.json`**:
   - `palette.solid`: clustered flat-area colours (excludes JPEG noise and anti-aliased edge pixels) with exact coverage %.
   - `palette.details`: thin-stroke colours (lines, icons, small badges).

### Precision Sampling Sub-Tools (use whenever needed)
- **Exact spot colour** (borders, badges, gradients, chart fills):
  ```bash
  $PY SKILL_DIR/scripts/colors.py $COMP --point 195,28 --label "HDR badge border"
  ```
- **Exact gradient stops & linearity test** (for gradient cards, buttons, toggles, skies):
  ```bash
  $PY SKILL_DIR/scripts/colors.py $COMP --line 10,10,215,155 --steps 8 --label "weather bg"
  ```
  *(If `linear-deviation dE >= 3`, use multi-stop CSS `linear-gradient` / `radial-gradient` matching all sampled stops; if it is a complex 2D mesh/glass glow that CSS gradients deviate from by >5 ΔE, extract a clean background plate with `extract_asset.py --inpaint`!)*
- **Zoom 8×–12× with 1px ruler** (mandatory for small icons, badges, and glyph inspection):
  ```bash
  $PY SKILL_DIR/scripts/trace.py $COMP --zoom x,y,w,h --scale 10
  ```
- **100% exact dot-matrix / LED / cell grid reader** (never count dots manually by eye!):
  ```bash
  $PY SKILL_DIR/scripts/trace.py $COMP --grid x,y,w,h --cols C --rows R
  ```
- **100% exact chart / sparkline curve tracer** (auto-detects ridge against chart background and outputs ready-to-use SVG `d="M... L..."` path):
  ```bash
  $PY SKILL_DIR/scripts/trace.py $COMP --curve x,y,w,h --step 2
  ```

---

## Stage 3 — Font Identification

Read and follow [references/font-identification.md](./references/font-identification.md).
1. Zoom into key text elements with `trace.py --zoom` so glyph shapes (`a`, `g`, `G`, `R`, `t`, `y`, `1`, `2`, `0`, `S`) are crisp.
2. Determine typeface category (Neo-grotesque sans, Geometric sans, Humanist sans, Rounded, Serif, Mono, CJK sans) and select the closest web-loadable family on Google Fonts (e.g. `Inter` for SF Pro / neo-grotesque UI, `Noto Sans KR` / `Pretendard` for Korean, `Plus Jakarta Sans`, `DM Sans`, `Poppins`, `JetBrains Mono`, etc.), plus system fallbacks (`"SF Pro Display"`, `"-apple-system"`, etc.).
3. Calculate `font-size` from `measure.json` ink height (`ink_h / cap_height_ratio`, e.g. `ink_h / 0.727` for Inter caps/digits), estimate `font-weight` (`400`/`500`/`600`/`700`) from stem thickness, and compute `letter-spacing` so rendered text width matches `element.box.w` to the pixel.
4. Record `family`, `alternatives`, `weight`, `size_px`, `line_height_px`, `letter_spacing_px`, `color` (exact measured `ink_color`), and honest `confidence` (`high` / `medium` / `low`) in `spec.json`.

---

## Stage 4 — Decision Matrix: Live Code vs Extracted Pixel Asset

Choose the exact representation for every visual layer inside a component:

| Element Type | Required Technique | Why |
|---|---|---|
| **All text, numbers, labels** | Live HTML text (`<span>`, `<p>`, `<div>`) with exact CSS `left`, `top`, `font-size`, `font-weight`, `letter-spacing`, `color` | Editable, crisp, semantic, verifiable |
| **Cards, pills, buttons, toggles, dividers, rings** | Live HTML/CSS (`position: absolute`, exact `px` dimensions, measured `border-radius`, `box-shadow`, `border`) | Pure UI structure |
| **Monochrome line/solid UI icons** (search magnifier, lightning, arrows, heart, user, layers, sun, cloud, gear) | Hand-crafted inline `<svg>` traced from `trace.py --zoom` with exact `viewBox`, `stroke-width`, `stroke-linecap`, `stroke`/`fill` hex | Exact vector match without library mismatch |
| **Analog dials, clock hands, ticks, gauges** | Inline `<svg>` using exact center `(cx, cy)`, radii, and hand tip coordinates read from `ruler.png` | Sub-pixel rotational accuracy |
| **Line charts / sparklines + area gradients** | Inline `<svg>` `<path>` generated by `trace.py --curve` + `<linearGradient>` sampled from pixels | Matches every peak and valley 1:1 |
| **Dot-matrix / pixel boards** | Inline `<svg>` or generated DOM grid driven by the exact `"#..."` matrix from `trace.py --grid` | Every single active/inactive cell matches |
| **Portraits, avatars, album art, photos** | `extract_asset.py --box x,y,w,h [--shape circle]` → `<img src="assets/...">` | Impossible to write photography as CSS |
| **Brand/multicolour logos** (Bitcoin coin, Spotify badge) | `extract_asset.py` (or exact traced SVG if flat geometric vector verified >=0.98 SSIM) | Preserves brand mark 100% |
| **Text overlaid on a full-bleed photo or complex mesh gradient** | Extract clean background plate via `extract_asset.py --box ... --inpaint x,y,w,h` (one `--inpaint` per foreground text/button region), inspect the clean plate visually, then place live HTML text/buttons/icons on top! | Preserves 100% of background photo/lighting while keeping all UI text & buttons real HTML/CSS |

Read [references/code-templates.md](./references/code-templates.md) and write **four files** in every `$COMP` directory:
1. `styles.css` — scoped under `.nd-<slug>`, CSS variables for every measured colour & font, zero external CSS resets.
2. `index.html` — standalone page at exact crop dimensions (`margin:0; overflow:hidden; background: <page_background>`).
3. `Component.tsx` — React TypeScript component sharing `./styles.css` and identical markup/SVG, with default props holding the exact original strings.
4. `spec.json` — structured metadata: `name`, `description`, `size`, `texts`, `fonts[]`, `colors[]`, `radius_px`, `shadow`, `assets[]`, `notes`.

---

## Stage 5 — Mandatory Visual Verification & Iterative Repair

Never claim a component is finished without running `render_compare.py`:

```bash
$PY SKILL_DIR/scripts/render_compare.py $COMP --target 0.95
```

What happens automatically:
- Launches headless Chromium/Chrome at `deviceScaleFactor: 1` with viewport equal to `original.png` (`W × H`).
- Waits for web fonts to load, screenshots `render.png`, and computes **SSIM**, **mean ΔE (CIELAB)**, and `% pixels ΔE > 15`.
- Generates `$COMP/compare.png` (`original | render | jet-heatmap diff`) and lists `worst_regions` in `score.json` with exact `(x, y, w, h)` and `original_avg` vs `render_avg` colours.

### Repair Loop Protocol (up to 6 iterations per component)
Whenever `SSIM < 0.95` OR `compare.png` shows any structural/positional/colour discrepancy:
1. **View `$COMP/compare.png`** and inspect the red/yellow hotspots in the right-hand diff panel.
2. Read the printed `worst x=... y=...` coordinates:
   - *Double ghosting on text/icon?* → Your `left` or `top` is off by 1–3px, or `font-size`/`letter-spacing` is slightly off. Shift by the exact pixel delta.
   - *Bright halo around card corners?* → Adjust `border-radius` by ±1–3px or check `surface.rect_in_crop` offset (`left`/`top`/`width`/`height`).
   - *Tint difference across surface or gradient?* → Re-sample with `colors.py --point` / `--line` and update the CSS variable.
   - *Icon shape mismatch?* → Run `trace.py --zoom` on that icon's box and fix the `<svg>` path coordinates/stroke-width.
3. Re-run `render_compare.py $COMP --target 0.95` and confirm SSIM improved.
4. Update `Component.tsx` whenever you change markup/SVG in `index.html` so HTML and React stay 100% synchronized.

Once all components are tuned, run batch verification across the entire canvas:

```bash
$PY SKILL_DIR/scripts/render_compare.py --all $OUT --target 0.95
```

*(If a component with heavy JPEG compression or small proprietary CJK/display typography plateaus around SSIM 0.92–0.94 after 6 genuine iterations, keep the highest-scoring iteration and explain the exact physical reason in `spec.json.notes`.)*

---

## Stage 6 — Generate Deliverables & Present Report

Run the report builder:

```bash
$PY SKILL_DIR/scripts/report.py $OUT
```

Verify that all three top-level deliverables exist:
- `$OUT/REPORT.md` — full per-component breakdown with embedded `original.png` & `compare.png`, font tables, and colour tables.
- `$OUT/design-tokens.json` — deduplicated global colour tokens and typography scale.
- `$OUT/index.html` — live side-by-side browser gallery comparing every `original.png` crop against its live `<iframe>` code.

In your final message to the user (in the user's language):
1. Present a summary table of all extracted components (`ID`, `Name`, `Dimensions`, `SSIM Score`, `Code Links`).
2. List the **Fonts** used per component (`Role`, `Font Family + Alternatives`, `Weight`, `Size px`, `Color HEX`, `Confidence`).
3. List the **Colours** used per component (`Role`, `HEX`, `RGB`).
4. Link directly to `$OUT/REPORT.md`, `$OUT/design-tokens.json`, `$OUT/index.html`, and each component folder.
