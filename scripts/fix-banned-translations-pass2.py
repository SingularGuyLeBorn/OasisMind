# 第二遍: 修第一遍替换产生的两个形态问题。
# 1. 「CoT (CoT)」「MoE（MoE）」这类带空格或全角括号的重复注释 -> 去重。
# 2. 替换后中英文之间补空格(pangu): 「的CoT提示」->「的 CoT 提示」。
import re
import sys
from pathlib import Path

FENCE = re.compile(r"^\s*(```|~~~)")
LINK = re.compile(r"(\[[^\]]*\]\([^)]*\))|(`[^`]*`)")
TERMS = r"(?:CoT|MoE|MTP|MLA|Scaling Laws?|TestingTime)"
DEDUP = re.compile(r"\b(" + TERMS.replace("?:", "") + r")\s*[（(]\s*\1\s*[)）]")
SPACE_BEFORE = re.compile(r"(?<=[\u4e00-\u9fff])" + TERMS)
SPACE_AFTER = re.compile(TERMS + r"(?=[\u4e00-\u9fff])")


def rewrite_line(line: str) -> str:
    parts = []
    last = 0
    for m in LINK.finditer(line):
        parts.append((line[last:m.start()], False))
        parts.append((m.group(0), True))
        last = m.end()
    parts.append((line[last:], False))
    out = []
    for text, protected in parts:
        if protected:
            out.append(text)
            continue
        text = DEDUP.sub(r"\1", text)
        text = SPACE_BEFORE.sub(lambda m: " " + m.group(0), text)
        text = SPACE_AFTER.sub(lambda m: m.group(0) + " ", text)
        out.append(text)
    return "".join(out)


def rewrite_file(path: Path) -> int:
    in_fence = False
    changed = 0
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    out = []
    for line in lines:
        if FENCE.match(line.lstrip()):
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
    for raw in sys.argv[1:]:
        p = Path(raw)
        files = [p] if p.is_file() else sorted(p.rglob("*.md"))
        for f in files:
            n = rewrite_file(f)
            if n:
                print(f"{f}: {n} 行")


if __name__ == "__main__":
    main()
