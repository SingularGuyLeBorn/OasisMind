#!/usr/bin/env python3
"""中文正文标点英文化批量整理(writing-spec §3.1).

只处理自然语言正文, 跳过:
- YAML frontmatter
- 围栏代码块与行内代码
- $...$ / $$...$$ 数学
- URL
- 图片/链接语法中的路径部分 (alt 文本会整理)
- 表格行内的分隔符 | 不动, 但单元格内的中文标点会整理

映射: ，→, 。→. ；→; ：→: ？→? ！→! （→( ）→) “”→" ‘’→' 、→,
转换后自动补一个空格当后面紧跟中文/英文/数字字符且原标点后面没有空格时,
与库内既有风格(", xxx")保持一致.

用法: python scripts/punct-normalize.py <path>... [--write]
默认 dry-run 只打印会改动的行数; --write 实际写入.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PUNCT_MAP = {
    "，": ",",
    "。": ".",
    "；": ";",
    "：": ":",
    "？": "?",
    "！": "!",
    "（": "(",
    "）": ")",
    "“": '"',
    "”": '"',
    "‘": "'",
    "’": "'",
    "、": ",",
}
PUNCT_RE = re.compile("[" + "".join(PUNCT_MAP) + "]")

FENCE_RE = re.compile(r"^\s*(```|~~~)")
# 保护段: 行内代码 / 行内数学 / 链接与图片的路径 / URL
PROTECT_RE = re.compile(
    r"(`[^`\n]*`)"                      # 行内代码
    r"|(\$[^$\n]+\$)"                   # 行内数学
    r"|(!?\[[^\]\n]*\]\([^)\n]*\))"     # 图片/链接整体(alt 也不动, 避免误伤路径)
    r"|(https?://[^\s)\]]+)"            # 裸 URL
)


def convert_segment(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        ch = m.group(0)
        return PUNCT_MAP[ch]

    out = PUNCT_RE.sub(repl, text)
    # 标点后若紧跟非空格字符(且不是标点/闭括号), 补一个空格
    out = re.sub(r"([,;:!?])(?=[^\s,;:!?.\)\]\"'])", r"\1 ", out)
    out = re.sub(r"(\.)(?=[^\s,;:!?.\)\]\"'\d])", r"\1 ", out)
    # 开括号前若是中文字符, 不需要空格; 闭括号后紧跟中文不加空格, 由上一规则统一处理
    return out


def convert_line(line: str) -> str:
    parts = PROTECT_RE.split(line)
    # split 带捕获组: 命中的段落在奇数/捕获位置, 逐一保留
    result = []
    for part in parts:
        if part is None:
            continue
        if PROTECT_RE.fullmatch(part):
            result.append(part)
        else:
            result.append(convert_segment(part))
    return "".join(result)


def convert_file(path: Path) -> tuple[str, int]:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    out: list[str] = []
    changed = 0
    in_fence = False
    in_frontmatter = False
    for idx, raw in enumerate(lines):
        line = raw.rstrip("\n")
        eol = raw[len(line):]
        if idx == 0 and line.strip() == "---":
            in_frontmatter = True
            out.append(raw)
            continue
        if in_frontmatter:
            out.append(raw)
            if line.strip() == "---":
                in_frontmatter = False
            continue
        if FENCE_RE.match(line):
            in_fence = not in_fence
            out.append(raw)
            continue
        if in_fence:
            out.append(raw)
            continue
        new = convert_line(line)
        if new != line:
            changed += 1
        out.append(new + eol)
    return "".join(out), changed


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    files: list[Path] = []
    for raw in args.paths:
        p = Path(raw)
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            files.extend(sorted(p.rglob("*.md")))

    total_changed = 0
    total_files = 0
    for path in files:
        new_text, changed = convert_file(path)
        if changed:
            total_files += 1
            total_changed += changed
            print(f"{changed}\t{path}")
            if args.write:
                path.write_text(new_text, encoding="utf-8", newline="")
    print(f"SUMMARY files_changed={total_files} lines_changed={total_changed} write={args.write}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
