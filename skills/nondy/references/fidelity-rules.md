# Fidelity rules (mandatory)

The goal is a **1:1 copy** of each component. Anyone placing the original crop
and your render side by side should not be able to tell which is which at 100 %
zoom. These rules exist because language models tend to "clean up" designs.
Don't.

## 1. Content: copy, never rewrite

| ✅ Do | ❌ Never |
|---|---|
| Transcribe every string character by character: `$ 113,760.40 USD`, `+25`, `20°` | Reformat numbers (`$113,760.40`), change the degree symbol, translate |
| Keep the original script/language: `논리와 감성의 경계에서 …` stays Korean | Replace with Lorem ipsum or an English translation |
| Keep line breaks exactly where the image breaks lines (use `<br>` or a fixed width that reproduces the wrap) | Let text re-wrap differently |
| Keep letter case as displayed (`MON`, `HDR`) — if it is typed uppercase in the image, use uppercase text or `text-transform` | Change capitalisation |
| Keep every item: 5 weather rows stay 5, 3 stats stay 3 | Drop, add, or reorder items |
| Unknown/unreadable glyph → zoom in; if still unreadable, keep the best reading and flag it in `spec.json.notes` | Silently invent text |

## 2. Geometry: pixels are the spec

- Component root size = `original.png` size, exactly (e.g. `254px × 227px`).
- The surface (card) sits at `measure.json → surface.rect_in_crop` inside the
  root. The remaining margin holds the shadow / page background.
- Every element's position comes from its measured box. Absolute positioning
  inside the surface is acceptable and often the most faithful. Use flex/grid only
  if it reproduces the exact same coordinates.
- Use fractional values when needed (`top: 42.5px`, `font-size: 13.5px`,
  `letter-spacing: -0.2px`). Do not snap to a 4/8px grid.
- Corner radius: measured value, verified by diff. Use per-corner radii if they
  differ; for pills, use `border-radius: 9999px`.
- Borders: measure thickness and colour with `--point` on the border line.
- Text ink box ≠ CSS line box. Position text so that the **ink** lands at the
  measured `y`. See font-identification.md §4 for the cap-height offset formula.

## 3. Colour: measured values only

- Fills: `colors.json → palette.solid` / `--point` samples.
- Text and icon colours: `measure.json → elements[].ink_color`.
- Semi-transparent overlays (glass, scrims): measure the colour over two
  different backgrounds if possible and solve for alpha; otherwise sample the
  final composited colour and use it opaque.
- Gradients: `colors.py --line` stops. Match direction and angle. For radial
  glows use `radial-gradient` with measured centre and colour stops.
- Shadows: start from `meta.json → shadow_hint` (extent ≈ blur radius, peak
  side ≈ offset direction). Tune in the diff loop. A shadow that is visible in
  the crop **must** be reproduced; one that is not visible must not be added.
- Don't round to "nicer" values (`#FCFCFC` stays `#FCFCFC`). Don't use
  framework palette names.

## 4. Icons and graphics

- Each icon: same glyph, same size (measured box), same stroke width, same line
  caps/joins, same fill/outline style, same colour.
- A library icon is OK only if it is clearly the identical glyph (e.g. a known
  Lucide/Feather/SF Symbol shape) **and** the diff confirms it. Otherwise
  hand-write the SVG path.
- Brand logos (Spotify, Bitcoin, Apple, …) and anything multicolour/raster →
  `extract_asset.py` from the original pixels.
- Charts: trace the polyline points from the image (sample the line every few
  pixels) and draw it as SVG with the measured stroke/fill gradient.
- Repetitive patterns (dot-matrix displays, grids, bar charts): generate them
  with a small inline script or repeated SVG elements from a data matrix that
  you read from the image cell by cell. The on/off state of every cell must
  match.

## 5. Raster content

- Photos, avatars, illustrations, textures, 3D renders, blurred photographic
  backgrounds → exact pixels via `extract_asset.py`. Never use stock images,
  placeholders, or AI-generated substitutes.
- If text or UI sits on top of a photo, make a clean plate with `--inpaint`
  and put live text on top. Check the plate visually.
- Note that assets are only as sharp as the source image. Don't upscale them
  with "enhancement".

## 6. What is NOT allowed to fake fidelity

- Setting `original.png` (or most of it) as the background of the whole
  component and hiding live elements on top.
- Applying `filter: blur()` or opacity to hide mismatches.
- Changing the target image, the crop, or the threshold to pass.

## 7. Allowed deviations (and they must be reported)

- Font substitution when the real font is proprietary/unknown → closest free
  font; report it with its confidence.
- Sub-pixel anti-aliasing differences between the source renderer and Chromium.
- JPEG artefacts in the source (blocking, ringing) are not reproduced.
