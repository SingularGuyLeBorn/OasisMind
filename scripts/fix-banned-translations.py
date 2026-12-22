# 一次性措辞迁移脚本: 禁用中文译名 -> 规范英文专名。
# 只动正文(跳过代码围栏), 跳过 Markdown 链接目标路径, 处理「混合专家(MoE)」这类已带英文的冗余写法。
# 执行完即删属于理想情况; 为便于复查, 保留在 scripts/ 下并在 git 历史中留痕。
import re
import sys
from pathlib import Path

FENCE = re.compile(r"^\s*(```|~~~)")
LINK = re.compile(r"(\[[^\]]*\]\([^)]*\))|(`[^`]*`)")

# 顺序重要: 先处理带括号注释的冗余形式, 再处理裸词。
REPLACEMENTS = [
    (re.compile(r"混合专家[（(]\s*MoE\s*[)）]"), "MoE"),
    (re.compile(r"多令牌预测[（(]\s*MTP\s*[)）]"), "MTP"),
    (re.compile(r"多头潜变量注意力[（(]\s*MLA\s*[)）]"), "MLA"),
    (re.compile(r"思维链[（(]\s*CoT\s*[)）]"), "CoT"),
    (re.compile(r"缩放律"), "Scaling Law"),
    (re.compile(r"思维链"), "CoT"),
    (re.compile(r"混合专家"), "MoE"),
    (re.compile(r"多令牌预测"), "MTP"),
    (re.compile(r"多头潜变量注意力"), "MLA"),
]


def protect_segments(line: str):
    """把链接整体与行内代码保护起来, 返回 (段列表, 掩码)。偶数位是普通文本。"""
    parts = []
    last = 0
    for m in LINK.finditer(line):
        parts.append((line[last:m.start()], False))
        parts.append((m.group(0), True))
        last = m.end()
    parts.append((line[last:], False))
    return parts


def rewrite_line(line: str) -> str:
    parts = protect_segments(line)
    out = []
    for text, protected in parts:
        if protected:
            out.append(text)
            continue
        for pat, rep in REPLACEMENTS:
            text = pat.sub(rep, text)
        out.append(text)
    return "".join(out)


def rewrite_file(path: Path) -> int:
    in_fence = False
    changed = 0
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    out = []
    for line in lines:
        stripped = line.lstrip()
        if FENCE.match(stripped):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        new = rewrite_line(line)
        if new != line:
            changed += 1
        out.append(new)
    if changed:
        path.write_text("".join(out), encoding="utf-8")
    return changed


def main() -> None:
    total_files = 0
    total_lines = 0
    for raw in sys.argv[1:]:
        p = Path(raw)
        files = [p] if p.is_file() else sorted(p.rglob("*.md"))
        for f in files:
            n = rewrite_file(f)
            if n:
                total_files += 1
                total_lines += n
                print(f"{f}: {n} 行")
    print(f"TOTAL files={total_files} lines={total_lines}")


if __name__ == "__main__":
    main()
