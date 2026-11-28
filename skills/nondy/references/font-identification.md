# Font identification from pixels

A PNG/JPG contains no font information, so identification is an expert
judgement backed by measurements. Do it systematically and report confidence
honestly.

## 1. Collect evidence

1. From `measure.json`, list the text elements (several glyphs on one baseline).
2. Zoom in. Make an enlarged copy if needed:
   `$PY -c "import cv2;i=cv2.imread('original.png');cv2.imwrite('/tmp/zoom.png',cv2.resize(i[y:y+h,x:x+w],None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC))"`
   and view it.
3. Note for each text style: sample text, case, ink height, stroke contrast,
   weight, width (condensed/normal/wide), and the diagnostic glyphs below.

## 2. Classify

| Class | Clues |
|---|---|
| Neo-grotesque sans (Inter, SF Pro, Roboto, Helvetica, Arial) | uniform stroke, closed apertures, plain terminals |
| Geometric sans (Poppins, Montserrat, Futura, Gilroy, Manrope, DM Sans) | circular o/e/c, single-storey "a" (Poppins, Futura), wide round shapes |
| Humanist sans (Open Sans, Source Sans, Lato, Nunito Sans) | open apertures, slight stroke modulation, calligraphic feel |
| Rounded sans (Nunito, SF Rounded, Quicksand, Varela Round) | rounded stroke ends |
| Serif / slab / display / mono | obvious from serifs, fixed widths, decoration |
| Pixel / dot-matrix / LED | drawn from a grid → usually NOT a font; reproduce as a grid of cells |

## 3. Diagnostic glyphs for common UI fonts

| Font | Tell-tale signs |
|---|---|
| **Inter** | tall x-height; "t" with flat top-left cut; "1" with flag and no base; "G" with spur; "a" double-storey with straight stem; "R" straight leg; digits tabular-friendly; tight but even spacing |
| **SF Pro** (Apple, not on Google Fonts) | very similar to Inter but slightly narrower; "G" without spur; "R" leg slightly curved; "a" tail; in iOS shots almost always SF Pro. Substitute: Inter |
| **Roboto** | "R" with straight diagonal leg from bowl; "G" spur; "K" legs join at stem; squarish curves; "1" with short flag |
| **Helvetica / Arial** | Helvetica: horizontal terminals on c/e/s, "R" with curved vertical leg, "G" with spur. Arial: angled terminals, "R" straight diagonal leg, "t" slanted top |
| **Poppins** | geometric, single-storey look in many weights? no: Poppins "a" is double-storey; very round "o", "t" narrow, "G" without spur, wide letters |
| **Montserrat** | wide, geometric, "M" with vertical sides, "y" straight tail, "G" with bar |
| **Manrope** | semi-condensed geometric, "y" straight, flat-ish curves, "t" narrow |
| **DM Sans** | low contrast geometric, "y" straight tail, "a" double-storey, compact |
| **Open Sans** | humanist, open "e", "g" double-storey in regular, wide |
| **Lato** | semi-rounded details, "a" small bowl, "y" curved tail |
| **Plus Jakarta Sans** | geometric with narrow "a", high x-height, "G" with bar |
| **Space Grotesk** | quirky "a", "G", "R"; techy; monospaced-looking digits |
| **JetBrains Mono / SF Mono / Roboto Mono** | equal width, slashed/dotted zero |

Context priors: iOS / Apple-style mockups → SF Pro (substitute Inter).
Android → Roboto. Generic modern dashboards/Dribbble → Inter, SF Pro,
Manrope, Poppins, DM Sans, Plus Jakarta Sans. Korean text → Pretendard or
Apple SD Gothic Neo / Noto Sans KR. Japanese → Noto Sans JP / Hiragino.

## 4. Size, weight, line-height, letter-spacing from measurements

Font size from the measured ink height of an element:

| What the element contains | Formula |
|---|---|
| only capitals / digits (e.g. `HDR`, `20°`, `MON`) | `font-size ≈ ink_h / cap_height_ratio` |
| lowercase with ascenders (b, d, h, k, l) and no descenders | `font-size ≈ ink_h / ascender_ratio` |
| ascenders + descenders (g, j, p, q, y) | `font-size ≈ ink_h / (ascender_ratio + descender_ratio)` |
| only x-height letters (a, c, e, m, n, o, s, u…) | `font-size ≈ ink_h / x_height_ratio` |

Typical ratios (fraction of font-size):

| Font | cap height | x-height | ascender | descender |
|---|---|---|---|---|
| Inter | 0.727 | 0.545 | 0.757 | 0.200 |
| SF Pro | 0.705 | 0.525 | 0.75 | 0.21 |
| Roboto | 0.711 | 0.528 | 0.75 | 0.21 |
| Helvetica/Arial | 0.716 | 0.519 | 0.75 | 0.21 |
| Poppins | 0.70 | 0.55 | 0.74 | 0.26 |
| Montserrat | 0.70 | 0.52 | 0.74 | 0.20 |
| DM Sans | 0.70 | 0.49 | 0.73 | 0.22 |
| Manrope | 0.72 | 0.54 | 0.76 | 0.20 |

`measure.json` pre-computes `font_size_if_caps_or_digits` (÷0.72),
`font_size_if_lowercase_x_height_only` (÷0.53) and
`font_size_if_ascender_to_descender` (÷0.96) as starting points. Refine with
the font's actual ratio, then confirm in the diff loop. Remember that digits are
cap height in most fonts and that round letters overshoot by ~1px.

Vertical placement: with `line-height: L px` and font-size `S`, the baseline
sits roughly at `top + (L - (ascent + descent) * S) / 2 + ascent * S` where
ascent/descent are the font's hhea metrics (Inter: 0.969 / 0.242). Easiest is
to set `line-height` equal to `font-size × 1.2`, render once, read the ink
offset error from `compare.png` / worst regions, and shift `top` by that error.

Weight: compare stroke thickness to x-height. Thin hairlines = 300, normal
reading text = 400, slightly heavier labels = 500, titles/buttons = 600,
very heavy = 700–800. Confirm visually in `compare.png`; a weight that is one
step off shows up clearly in the heatmap.

Letter-spacing: if the rendered text is wider or narrower than the measured
element width at the right font-size, adjust `letter-spacing` by
`(measured_w − rendered_w) / (glyph_count − 1)`.

Multiple text lines: line-height = distance between baselines of consecutive
lines (measure the y of the same ink feature on both lines).

## 5. Report format (spec.json → fonts[])

```json
{
  "role": "title",
  "sample_text": "Next flight",
  "family": "Inter",
  "fallbacks": ["SF Pro Display", "Helvetica Neue", "Arial", "sans-serif"],
  "alternatives": ["SF Pro Display", "Manrope"],
  "confidence": "medium",
  "weight": 600,
  "size_px": 13,
  "line_height_px": 16,
  "letter_spacing_px": -0.1,
  "color": "#0F0F0F",
  "google_fonts_url": "https://fonts.google.com/specimen/Inter",
  "evidence": "double-storey a, flat-cut t, spurless G, tall x-height"
}
```

Confidence levels:
- **high**: several distinctive glyphs match and the diff passes with this font.
- **medium**: class and proportions match, few distinctive glyphs visible (short
  texts, small sizes), or a proprietary font substituted (SF Pro → Inter).
- **low**: tiny/blurry text, or only digits visible.
