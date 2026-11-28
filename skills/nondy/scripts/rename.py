#!/usr/bin/env python3
"""Rename a component (folder + manifest) after you have identified it.

Usage:
    python rename.py <out_dir> <id> "<Human name>"
    e.g. python rename.py ui-extract/widgets 01 "Next flight card"
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import log, read_json, slugify, write_json  # noqa: E402


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    out, cid, name = sys.argv[1], sys.argv[2].zfill(2), sys.argv[3]
    man_path = os.path.join(out, "components.json")
    man = read_json(man_path)
    if not man:
        sys.exit(f"[nondy] no components.json in {out}")
    for c in man["components"]:
        if c["id"] == cid:
            old = os.path.join(out, c["dir"])
            new_rel = f"components/{cid}-{slugify(name)}"
            new = os.path.join(out, new_rel)
            if os.path.abspath(old) != os.path.abspath(new):
                if os.path.exists(new):
                    sys.exit(f"[nondy] target exists: {new}")
                os.rename(old, new)
            c["dir"], c["name"] = new_rel, name
            meta_p = os.path.join(new, "meta.json")
            meta = read_json(meta_p, {})
            meta["name"] = name
            write_json(meta_p, meta)
            write_json(man_path, man)
            log(f"{cid} -> {new_rel}")
            return
    sys.exit(f"[nondy] id {cid} not found")


if __name__ == "__main__":
    main()
