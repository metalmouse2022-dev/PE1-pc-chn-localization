#!/usr/bin/env python3
"""Read-only scanner for hard-coded English UI strings in Android Java sources and ui_zh.tsv stats.

Usage:
  python scripts/scan_menu_gaps.py \
      --java-dir <parasite-eve-pc>/android/app/src/main/java/com/khasinski/parasiteeve \
      --tsv i18n/ui_zh.tsv \
      --out docs/ANDROID_JAVA_STRINGS_TODO.md
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

STR_RE = re.compile(r'"((?:\\.|[^"\\])*)"')
ALPHA_RE = re.compile(r"[A-Za-z]{2,}")

# Filter obvious non-UI identifiers / MIME types / keys / env vars
SKIP_EXACT = {
    "UTF-8", "application/zip", "android.intent.action.MAIN", "discs", "memory-cards",
    "disc-import", "diagnostics", "bu00", "bu10", "disc", "requiredDisc", "testProfile",
    "testHdServer", "LandscapeLeft LandscapeRight", "PE_CONFIG_HOME", "HOME",
    "PE_HD_BACKGROUNDS", "PE_HD_SERVER", "PSYZ_AUDIO_CLOCK", "SDL_AUDIO_DRIVER",
    "SDL_GAMECONTROLLER_IGNORE_DEVICES", "--headless", "--headless-gpu", "--frame-limit",
    "video", "dummy", "POST", "GET", "true", "false", "null", "text/plain",
}
SKIP_PREFIXES = (
    "parasite-eve-", "android.", "com.", "java.", "http://", "https://", "SDL_", "PE_",
    "PSYZ_", "content://", "file://", "/", "--", "BASLUS-", "BISLPS-",
)


def looks_like_ui_text(s: str) -> bool:
    t = s.strip()
    if len(t) < 2 or not ALPHA_RE.search(t):
        return False
    if t in SKIP_EXACT or any(t.startswith(p) for p in SKIP_PREFIXES):
        return False
    if re.fullmatch(r"[a-z0-9_./:-]+", t) and " " not in t:
        return False
    if re.fullmatch(r"[%sdxf0-9.:\s_-]+", t):
        return False
    return (" " in t) or (
        t[0].isupper() and re.fullmatch(r"[A-Za-z][A-Za-z0-9'’&/+\-().,:;!? ]*", t) is not None
    )


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description="Scan Android Java files for untranslated UI strings.")
    ap.add_argument(
        "--java-dir",
        type=Path,
        default=repo_root / "parasite-eve-pc/android/app/src/main/java/com/khasinski/parasiteeve",
    )
    ap.add_argument("--tsv", type=Path, default=repo_root / "i18n/ui_zh.tsv")
    ap.add_argument("--out", type=Path, default=Path("ANDROID_JAVA_STRINGS_TODO.md"))
    args = ap.parse_args()

    if not args.java_dir.exists():
        raise SystemExit(f"Java directory not found: {args.java_dir}")

    tsv_lines = 0
    tsv_pairs = 0
    if args.tsv.exists():
        for raw in args.tsv.read_text(encoding="utf-8", errors="replace").splitlines():
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            tsv_lines += 1
            if "\t" in raw:
                tsv_pairs += 1

    rows: list[tuple[str, int, str]] = []
    seen_per_file: set[tuple[str, str]] = set()
    for jf in sorted(args.java_dir.glob("*.java")):
        for idx, line in enumerate(jf.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("//") or stripped.startswith("*") or stripped.startswith("import "):
                continue
            if "Log." in stripped:
                continue
            for m in STR_RE.finditer(line):
                val = m.group(1)
                if not looks_like_ui_text(val):
                    continue
                key = (jf.name, val)
                if key in seen_per_file:
                    continue
                seen_per_file.add(key)
                rows.append((jf.name, idx, val))

    lines = [
        "# Android Java 硬编码英文文案草稿（自动扫描，仅供参考）",
        "",
        f"- `ui_zh.tsv` 现状：有效行 `{tsv_lines}`，含 TAB 译文对 `{tsv_pairs}`。",
        f"- 扫描目录：`{args.java_dir.name}`",
        f"- 疑似用户可见英文字符串：**{len(rows)}** 条（按文件去重，已粗滤 Log/路径/常量，人工需再甄别）。",
        "",
        "| 文件 | 行 | 原文 | 建议中文（待填） |",
        "|---|---:|---|---|",
    ]
    for fn, ln, val in rows:
        esc = val.replace("|", "\\|")
        lines.append(f"| `{fn}` | {ln} | `{esc}` |  |")

    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: {args.out} ({len(rows)} candidate UI strings; ui_zh.tsv pairs={tsv_pairs})")


if __name__ == "__main__":
    main()
