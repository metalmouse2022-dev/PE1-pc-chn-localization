#!/usr/bin/env python3
"""提取 khasinski/parasite-eve-pc 中 PC 内置设置菜单（Escape 菜单等）的英文 UI 字符串。

扫描以下源码文件：
- src/main/boot/settings_overlay.h
- src/main/boot/native_registry.h
- src/main/boot/import_overlay.h

导出为 UTF-8-SIG（Excel 友好）CSV 模板，列包括：
  file, line, context, english, chinese

用法：
  python3 extract_overlay_strings.py /path/to/parasite-eve-pc -o overlay_strings_template.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

TARGET_FILES = [
    "src/main/boot/settings_overlay.h",
    "src/main/boot/native_registry.h",
    "src/main/boot/import_overlay.h",
]

# 匹配 C 字符串字面量（允许内部转义引号）
C_STR_RE = re.compile(r'"((?:\\.|[^"\\])*)"')

# 过滤明显非 UI 文本的字串（如路径、格式符、内部宏/INI 键等）
SKIP_EXACT = {
    "", " ", "%s", "%d", "%u", "%d%%", "\\n", "\n", "/", "\\", ".", "..",
}
SKIP_PATTERNS = [
    re.compile(r"^https?://"),
    re.compile(r"^[a-z0-9_./\\-]+\.(h|c|png|ttf|otf|toml|ini|bin|cue|chd|mcd|pec|txt)$", re.I),
    re.compile(r"^%[\d.\-+]*[dfsuxc%]+$"),
    re.compile(r"^[a-z0-9_]+/[a-z0-9_]+$"),
]


def is_likely_ui_text(s: str, line: str) -> bool:
    if not s or s in SKIP_EXACT:
        return False
    stripped_line = line.strip()
    if stripped_line.startswith("#include") or stripped_line.startswith("/*") or stripped_line.startswith("*"):
        return False
    if any(p.match(s) for p in SKIP_PATTERNS):
        return False
    # 至少包含一个英文字母
    if not re.search(r"[A-Za-z]", s):
        return False
    # 排除纯全小写蛇形标识符（多为配置键或变量名）
    if re.fullmatch(r"[a-z][a-z0-9_]+", s) and "_" in s:
        return False
    return True


def detect_context(line: str) -> str:
    s = line.strip()
    if "SETTING(" in s:
        return "SETTING"
    if "PaintValueRow" in s or "DrawText" in s or "FitRowText" in s:
        return "DRAW_ROW"
    if "Names[]" in s or "Labels[]" in s or "Tabs[]" in s:
        return "OPTION_ARRAY"
    if "return \"" in s or "? \"" in s:
        return "LABEL_RETURN"
    return "OTHER"


def extract_from_repo(repo_dir: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for rel in TARGET_FILES:
        path = repo_dir / rel
        if not path.exists():
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        for lineno, line in enumerate(lines, start=1):
            # 去掉行尾注释中的非代码干扰（简单处理 // 注释）
            code_part = line.split("//", 1)[0]
            ctx = detect_context(code_part)
            for m in C_STR_RE.finditer(code_part):
                val = m.group(1)
                if not is_likely_ui_text(val, code_part):
                    continue
                key = (rel, val)
                if key in seen:
                    continue
                seen.add(key)
                rows.append(
                    {
                        "file": rel,
                        "line": str(lineno),
                        "context": ctx,
                        "english": val,
                        "chinese": "",
                    }
                )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="提取 parasite-eve-pc 内置菜单英文字符串为 CSV")
    parser.add_argument("repo", type=Path, help="khasinski/parasite-eve-pc 本地仓库根目录")
    parser.add_argument("-o", "--out", type=Path, default=Path("overlay_strings_template.csv"), help="输出 CSV 路径")
    args = parser.parse_args()

    if not args.repo.exists():
        print(f"[错误] 仓库路径不存在: {args.repo}", file=sys.stderr)
        return 1

    rows = extract_from_repo(args.repo)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["file", "line", "context", "english", "chinese"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"已提取 {len(rows)} 条内置菜单候选英文词条 -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
