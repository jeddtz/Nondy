# Code templates

Every component folder must contain the files below. `index.html` and
`Component.tsx` share **one** `styles.css` and **identical markup**, so the
React version has exactly the fidelity that was verified on `index.html`.

## Naming

- Root class: `nd-<slug>` (e.g. `nd-next-flight-card`). Every inner class
  starts with the root class + `__` (BEM-like): `nd-next-flight-card__title`.
  This keeps components isolated when several are used on one page.
- CSS custom properties on the root for every measured colour/font:
  `--nd-surface`, `--nd-text-primary`, `--nd-font-title`, …

## styles.css

```css
/* nondy · Next flight card · measured from original.png (254x227) */
@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap");

.nd-next-flight-card {
  /* measured colours */
  --nd-page-bg: #E9EAEE;        /* page background around the card */
  --nd-surface: #FCFCFC;        /* colors.json palette.solid[0] */
  --nd-text-primary: #0F0F0F;   /* measure.json element #1 ink */
  --nd-text-secondary: #8E8E8E; /* element #2 ink */
  --nd-divider: #D0D0D0;        /* element #5 ink */
  --nd-font: "Inter", "SF Pro Display", "Helvetica Neue", Arial, sans-serif;

  position: relative;
  box-sizing: border-box;
  width: 254px;                 /* = original.png width  */
  height: 227px;                /* = original.png height */
  background: var(--nd-page-bg);
  font-family: var(--nd-font);
  -webkit-font-smoothing: antialiased;
  text-rendering: geometricPrecision;
  font-kerning: normal;
}
.nd-next-flight-card *,
.nd-next-flight-card *::before,
.nd-next-flight-card *::after { box-sizing: border-box; margin: 0; padding: 0; }

.nd-next-flight-card__surface {
  position: absolute;
  left: 0; top: 0;              /* surface.rect_in_crop */
  width: 252px; height: 225px;
  background: var(--nd-surface);
  border-radius: 20px;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
}
.nd-next-flight-card__title {
  position: absolute;
  left: 19px; top: 17px;        /* tuned so ink top lands on measured y=20 */
  font-size: 13px; font-weight: 600; line-height: 16px;
  color: var(--nd-text-primary);
  white-space: nowrap;
}
```

Rules:
- `display=swap` for web fonts so text still renders cleanly with system fallbacks (`-apple-system`, `SF Pro Display`, `Helvetica Neue`) when verified in an offline environment.
- `white-space: nowrap` on single-line texts; explicit `<br>` + fixed width
  for multi-line texts so wrapping matches the image.
- Use `px` only (the component is a pixel copy). A responsive version is a
  separate, explicitly requested task.
- No CSS frameworks, no resets beyond the scoped one above.

## index.html (the verified artefact)

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Next flight card</title>
  <link rel="stylesheet" href="styles.css">
  <style>html,body{margin:0;padding:0;background:#E9EAEE;overflow:hidden}</style>
</head>
<body>
  <div class="nd-next-flight-card" id="nondy-root">
    <div class="nd-next-flight-card__surface">
      <p class="nd-next-flight-card__title">Next flight</p>
      <!-- … every element, in visual order … -->
    </div>
  </div>
</body>
</html>
```

- `body` background = page background (`meta.json → page_background`) so the
  margins and rounded corners match the crop.
- The page must be exactly the crop size. `render_compare.py` reports overflow.
- Inline SVG for icons/charts; `<img src="assets/…">` for raster assets with
  explicit `width`/`height` and absolute position from `assets.json`.
- Repetitive patterns may be generated with a tiny inline `<script>` from a data
  array, as long as it runs synchronously before paint.

## Component.tsx (React, same markup)

```tsx
import "./styles.css";

export type NextFlightCardProps = {
  title?: string;
};

/** nondy · Next flight card · 254×227 · verified SSIM 0.97 */
export default function NextFlightCard({ title = "Next flight" }: NextFlightCardProps) {
  return (
    <div className="nd-next-flight-card">
      <div className="nd-next-flight-card__surface">
        <p className="nd-next-flight-card__title">{title}</p>
        {/* … identical markup to index.html … */}
      </div>
    </div>
  );
}
```

- Text content may become props **with the original text as default value**.
- Asset paths: `import avatar from "./assets/avatar.png";` then `src={avatar}`.
- Inline SVG attributes in camelCase (`strokeWidth`, `strokeLinecap`, `fillRule`).
- No other dependencies.

## spec.json

```json
{
  "name": "Next flight card",
  "description": "Flight info card with route and a dot-matrix display",
  "size": { "w": 254, "h": 227 },
  "texts": ["Next flight", "Minsk", "Bangkok", "MINSK", "20 AUG", "02:00"],
  "fonts": [ { "role": "title", "sample_text": "Next flight", "family": "Inter", "fallbacks": ["SF Pro Display", "Arial"], "alternatives": ["SF Pro Display"], "confidence": "medium", "weight": 600, "size_px": 13, "line_height_px": 16, "letter_spacing_px": 0, "color": "#0F0F0F", "google_fonts_url": "https://fonts.google.com/specimen/Inter", "evidence": "…" } ],
  "colors": [
    { "role": "page background", "hex": "#E9EAEE" },
    { "role": "surface", "hex": "#FCFCFC" },
    { "role": "text primary", "hex": "#0F0F0F" },
    { "role": "dot on", "hex": "#5049A2" },
    { "role": "dot off", "hex": "#E4E6E6" }
  ],
  "radius_px": 20,
  "shadow": "0 2px 6px rgba(0,0,0,0.04)",
  "assets": [],
  "notes": "Dot-matrix rendered as 5x7 cell grid from a data matrix read from the image."
}
```

Colour roles to use where applicable: `page background`, `surface`,
`surface gradient start/end`, `border`, `divider`, `text primary`,
`text secondary`, `text on accent`, `accent`, `accent hover` (only if visible),
`icon`, `success`, `danger`, `chart line`, `chart fill`, `shadow`.
