#!/usr/bin/env python3
"""Create the nondy virtualenv (<SKILL_DIR>/.venv) and verify dependencies.

Usage:
    python3 scripts/setup_env.py                     # create/update venv + browser check
    python3 scripts/setup_env.py --install-chromium  # force download Playwright Chromium
    python3 scripts/setup_env.py --check             # only report status
Prints PYTHON=<path> to use for all other scripts.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
VENV = SKILL_DIR / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
REQ = SKILL_DIR / "scripts" / "requirements.txt"

CHECK = (
    f"import sys; sys.path.insert(0, {str(SKILL_DIR / 'scripts')!r});"
    "import cv2, numpy, skimage, PIL, playwright;"
    "from playwright.sync_api import sync_playwright;"
    "from _common import launch_chromium;"
    "p=sync_playwright().start();b=launch_chromium(p);b.close();p.stop();"
    "print('cv2', cv2.__version__, '| numpy', numpy.__version__, '| skimage', skimage.__version__, '| browser OK')"
)


def run(cmd):
    print("[nondy] $", " ".join(str(c) for c in cmd), flush=True)
    subprocess.check_call([str(c) for c in cmd])


def check() -> bool:
    if not PY.exists():
        print(f"[nondy] venv missing: {VENV}")
        return False
    r = subprocess.run([str(PY), "-c", CHECK], capture_output=True, text=True)
    if r.returncode == 0:
        print(f"[nondy] OK  {r.stdout.strip()}")
        return True
    err_lines = (r.stderr.strip() or r.stdout.strip()).splitlines()
    print("[nondy] environment incomplete:\n" + "\n".join(err_lines[-3:]))
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--install-chromium", action="store_true",
                    help="download Playwright bundled Chromium even if system Chrome exists")
    args = ap.parse_args()

    if sys.version_info < (3, 9):
        sys.exit("[nondy] Python >= 3.9 is required")

    if args.check:
        ok = check()
        print(f"[nondy] PYTHON={PY}")
        sys.exit(0 if ok else 1)

    if not PY.exists():
        print(f"[nondy] creating venv at {VENV}")
        venv.create(VENV, with_pip=True)
    run([PY, "-m", "pip", "install", "-q", "--upgrade", "pip"])
    run([PY, "-m", "pip", "install", "-q", "-r", REQ])
    if args.install_chromium or not check():
        run([PY, "-m", "playwright", "install", "chromium"])
    ok = check()
    print(f"[nondy] PYTHON={PY}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
