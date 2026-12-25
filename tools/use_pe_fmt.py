#!/usr/bin/env python3
"""Route the menu's run-time value strings through pe_fmt, which translates the format string
before formatting. Only calls whose first argument is out/text/buf are touched, and a format
string with no table entry is passed through unchanged, so file names and ids are unaffected.

Usage:
  python tools/use_pe_fmt.py --mods-dir <parasite-eve-pc>/mods --dry-run
"""
from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

CALL = re.compile(r"\bsnprintf\((\s*(?:out|text|buf)\b)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Rewrite snprintf(out/text/buf, ...) calls to pe_fmt(...).")
    ap.add_argument("--mods-dir", type=Path, default=Path("mods"))
    ap.add_argument("--dry-run", action="store_true", help="Report planned edits without modifying files.")
    args = ap.parse_args()

    if not args.mods_dir.exists():
        raise SystemExit(f"mods dir not found: {args.mods_dir}")

    ui_h = args.mods_dir / "host" / "ui" / "pe_ui.h"
    changed_files, replaced = [], 0
    for root, _, files in os.walk(args.mods_dir):
        for name in sorted(files):
            if not name.endswith(".c"):
                continue
            path = Path(root) / name
            text = path.read_text(encoding="utf-8", errors="replace")
            new_text, n = CALL.subn(r"pe_fmt(\1", text)
            if not n:
                continue
            if "pe_ui.h" not in new_text:
                rel = os.path.relpath(ui_h, root).replace(os.sep, "/")
                m = re.search(r"#include [^\n]+\n", new_text)
                if not m:
                    print("skip (no include to anchor):", path)
                    continue
                new_text = new_text[: m.end()] + f'#include "{rel}"\n' + new_text[m.end() :]
            if not args.dry_run:
                path.write_text(new_text, encoding="utf-8", newline="")
            changed_files.append(path)
            replaced += n

    mode = "[dry-run] " if args.dry_run else ""
    print(f"{mode}files {len(changed_files)}  calls {replaced}")


if __name__ == "__main__":
    main()
