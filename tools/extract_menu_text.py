#!/usr/bin/env python3
"""Extract every row label and description registered by PE1 mods, then report entries
missing from ui_zh.tsv. Handles both (sub, label, desc, ...) and (sub, key, label, desc, ...).

Usage:
  python tools/extract_menu_text.py --mods-dir <parasite-eve-pc>/mods --tsv i18n/ui_zh.tsv --out missing.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

FUNCS = [
    "pe_menu_register_toggle_key", "pe_menu_register_toggle", "pe_menu_register_action",
    "pe_menu_register_choice", "pe_menu_register_int", "pe_menu_register_live_int",
    "pe_menu_register_live_choice", "pe_menu_register_dynamic_choice",
    "pe_menu_register_live_dynamic_choice", "pe_menu_register_info", "pe_menu_register_digits",
]
CALL = re.compile(r"\b(" + "|".join(sorted(FUNCS, key=len, reverse=True)) + r")\s*\(")
# label / description position counted from `sub` (0-based, sub included)
POS = {
    "pe_menu_register_toggle": (1, 2),
    "pe_menu_register_toggle_key": (2, 3),
    "pe_menu_register_action": (1, 2),
    "pe_menu_register_choice": (1, 2),
    "pe_menu_register_int": (1, 2),
    "pe_menu_register_live_int": (1, 2),
    "pe_menu_register_live_choice": (1, 2),
    "pe_menu_register_dynamic_choice": (1, 2),
    "pe_menu_register_live_dynamic_choice": (1, 2),
    "pe_menu_register_info": (1, 2),
    "pe_menu_register_digits": (1, 2),
}


def split_args(body: str) -> list[str]:
    out, i, depth, cur = [], 0, 0, ""
    while i < len(body):
        ch = body[i]
        if ch == '"':
            j = i + 1
            while j < len(body):
                if body[j] == "\\":
                    j += 2
                    continue
                if body[j] == '"':
                    break
                j += 1
            cur += body[i : j + 1]
            i = j + 1
            continue
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
            i += 1
            continue
        cur += ch
        i += 1
    if cur.strip():
        out.append(cur.strip())
    return out


def pure(a: str) -> str | None:
    if a and len(a) >= 2 and a[0] == '"' and a[-1] == '"' and '"' not in a[1:-1]:
        return a[1:-1]
    return None


def body_of(text: str, start: int) -> str:
    i, depth = start, 1
    while i < len(text) and depth > 0:
        ch = text[i]
        if ch == '"':
            i += 1
            while i < len(text):
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == '"':
                    break
                i += 1
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        i += 1
    return text[start : i - 1]


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract PE1 mod menu labels/descriptions and diff against ui_zh.tsv.")
    ap.add_argument("--mods-dir", type=Path, default=Path("mods"))
    ap.add_argument("--tsv", type=Path, default=Path("i18n/ui_zh.tsv"))
    ap.add_argument("--out", type=Path, default=None, help="Optional JSON output path for missing entries.")
    args = ap.parse_args()

    if not args.mods_dir.exists():
        raise SystemExit(f"mods dir not found: {args.mods_dir}")

    rows = []
    for root, _, files in os.walk(args.mods_dir):
        for name in sorted(files):
            if not name.endswith(".c"):
                continue
            path = Path(root) / name
            text = path.read_text(encoding="utf-8", errors="replace")
            for m in CALL.finditer(text):
                fn = m.group(1)
                args_list = split_args(body_of(text, m.end()))
                li, di = POS[fn]
                label = pure(args_list[li]) if len(args_list) > li else None
                desc = pure(args_list[di]) if len(args_list) > di else None
                if label:
                    rows.append([label, desc, path.as_posix()])

    table: dict[str, str] = {}
    if args.tsv.exists():
        for line in args.tsv.read_text(encoding="utf-8").splitlines():
            if "\t" in line:
                en, zh = line.split("\t", 1)
                table[en.casefold().strip()] = zh

    miss_label, miss_desc = [], []
    for label, desc, src in rows:
        if label.casefold().strip() not in table:
            miss_label.append((label, src))
        if desc and desc.casefold().strip() not in table:
            miss_desc.append((desc, src))

    uniq_l = sorted({x for x, _ in miss_label})
    uniq_d = sorted({x for x, _ in miss_desc})
    print(f"rows {len(rows)}  labels missing {len(uniq_l)}  descriptions missing {len(uniq_d)}")
    if args.out:
        args.out.write_text(
            json.dumps({"missing_labels": uniq_l, "missing_descs": uniq_d, "rows": rows}, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        print(f"wrote {args.out}")
    print("\n--- missing labels ---")
    for t in uniq_l:
        print(t)


if __name__ == "__main__":
    main()
