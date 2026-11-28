"""Shared helpers for the nondy skill scripts (Python >= 3.9)."""
from __future__ import annotations

import colorsys
import json
import os
import re
import sys

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    sys.stderr.write(
        "[nondy] Missing dependencies. Run:  python3 <SKILL_DIR>/scripts/setup_env.py\n"
        "        then use <SKILL_DIR>/.venv/bin/python to run the scripts.\n"
    )
    raise


def log(msg: str) -> None:
    print(f"[nondy] {msg}", flush=True)


def load_bgr(path: str, warn_alpha: bool = True):
    """Load an image as uint8 BGR. Transparent pixels are composited on white."""
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        sys.exit(f"[nondy] cannot read image: {path}")
    if img.dtype != np.uint8:
        img = cv2.convertScaleAbs(img, alpha=255.0 / max(1, int(img.max())))
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    elif img.shape[2] == 4:
        alpha = img[:, :, 3:4].astype(np.float32) / 255.0
        if warn_alpha and float(alpha.min()) < 1.0:
            log("image has transparency -> composited on white for analysis")
        rgb = img[:, :, :3].astype(np.float32)
        img = (rgb * alpha + 255.0 * (1 - alpha)).round().astype(np.uint8)
    return img


def to_lab(img_bgr):
    """uint8 BGR -> float32 CIELAB (L 0..100)."""
    return cv2.cvtColor(img_bgr.astype(np.float32) / 255.0, cv2.COLOR_BGR2LAB)


def lab_of_bgr(bgr):
    px = np.array([[np.clip(np.round(bgr), 0, 255)]], dtype=np.uint8)
    return to_lab(px)[0, 0]


def delta_e(lab, ref_lab):
    return np.linalg.norm(lab - ref_lab, axis=-1)


def bgr_to_hex(bgr) -> str:
    b, g, r = [int(np.clip(round(float(v)), 0, 255)) for v in bgr[:3]]
    return f"#{r:02X}{g:02X}{b:02X}"


def hex_to_bgr(hex_str: str):
    h = hex_str.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return np.array([b, g, r], dtype=np.float32)


def color_info(bgr) -> dict:
    b, g, r = [int(np.clip(round(float(v)), 0, 255)) for v in bgr[:3]]
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    return {
        "hex": f"#{r:02X}{g:02X}{b:02X}",
        "rgb": f"rgb({r}, {g}, {b})",
        "hsl": f"hsl({round(h * 360)}, {round(s * 100)}%, {round(l * 100)}%)",
    }


def border_pixels(img, b: int = 2):
    b = max(1, min(b, img.shape[0] // 2, img.shape[1] // 2))
    return np.concatenate(
        [
            img[:b].reshape(-1, 3),
            img[-b:].reshape(-1, 3),
            img[:, :b].reshape(-1, 3),
            img[:, -b:].reshape(-1, 3),
        ]
    )


def parse_box(s: str):
    parts = [int(round(float(p))) for p in re.split(r"[ ,x]+", s.strip()) if p]
    if len(parts) != 4:
        sys.exit(f"[nondy] box must be x,y,w,h  (got: {s})")
    return parts


def parse_point(s: str):
    parts = [int(round(float(p))) for p in re.split(r"[ ,]+", s.strip()) if p]
    if len(parts) != 2:
        sys.exit(f"[nondy] point must be x,y  (got: {s})")
    return parts


def slugify(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.lower()).strip("-")
    return s or "component"


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def write_json(path: str, data) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def read_json(path: str, default=None):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_png(path: str, img) -> None:
    """Lossless PNG save (never JPEG) so pixels stay identical to the source."""
    ensure_dir(os.path.dirname(os.path.abspath(path)))
    if not cv2.imwrite(path, img, [cv2.IMWRITE_PNG_COMPRESSION, 6]):
        sys.exit(f"[nondy] failed to write {path}")


def put_label(img, text, org, scale=0.45, color=(0, 0, 255), thickness=1, bg=(255, 255, 255)):
    (tw, th), base = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    x, y = int(org[0]), int(org[1])
    cv2.rectangle(img, (x - 1, y - th - 3), (x + tw + 2, y + base), bg, -1)
    cv2.putText(img, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def launch_chromium(playwright_instance):
    """Launch headless Chromium using Playwright's bundled browser if present,
    falling back automatically to system Google Chrome, Edge, Brave, or Chromium."""
    attempts = [
        ("bundled chromium", {}),
        ("chrome channel", {"channel": "chrome"}),
        ("msedge channel", {"channel": "msedge"}),
    ]
    mac_paths = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    linux_paths = ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
    for exe in mac_paths + linux_paths:
        if os.path.exists(exe):
            attempts.append((exe, {"executable_path": exe}))

    last_err = None
    for label, kwargs in attempts:
        try:
            return playwright_instance.chromium.launch(headless=True, **kwargs)
        except Exception as e:  # pragma: no cover
            last_err = e
    sys.exit(
        f"[nondy] Could not launch Chromium/Chrome ({last_err}).\n"
        f"        Run: <SKILL_DIR>/.venv/bin/python -m playwright install chromium"
    )

