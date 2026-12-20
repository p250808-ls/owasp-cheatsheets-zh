"""檢查原文全文翻譯：有沒有缺、標題結構是否和原文一致、程式碼區塊是否原封不動。

用法：
  python scripts/check_translations.py                 檢查全部
  python scripts/check_translations.py A.md B.md       只檢查指定檔案
有任何問題就以非 0 結束。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "upstream" / "cheatsheets"
TRANS = ROOT / "content" / "translations"
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(?!.*\1)")  # 同一行開又關的不算程式碼區塊
HEAD_RE = re.compile(r"^(#{1,6})\s+\S")


def structure(text: str) -> tuple[list[int], list[str]]:
    """回傳（標題層級清單, 程式碼區塊內容清單）。"""
    heads, blocks, buf, fence = [], [], [], None
    for line in text.splitlines():
        m = FENCE_RE.match(line)
        if fence is None:
            if m:
                fence, buf = m.group(1)[0] * len(m.group(1)), []
                continue
            h = HEAD_RE.match(line)
            if h:
                heads.append(len(h.group(1)))
        else:
            if m and line.strip().startswith(fence[0] * 3) and line.strip().strip(fence[0]) == "":
                blocks.append("\n".join(line_.rstrip() for line_ in buf).strip())
                fence = None
            else:
                buf.append(line)
    return heads, blocks


def heading_texts(text: str) -> list[str]:
    out, fence = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            fence = not fence
        elif not fence:
            m = re.match(r"^#{1,6}\s+(.*?)\s*$", line)
            if m:
                out.append(m.group(1))
    return out


def check(name: str) -> list[str]:
    src, dst = SHEETS / name, TRANS / name
    if not dst.exists():
        return [f"缺少翻譯：{name}"]
    eh, eb = structure(src.read_text(encoding="utf-8"))
    zh, zb = structure(dst.read_text(encoding="utf-8"))
    out = []
    if eh != zh:
        out.append(f"{name}：標題結構不同（原文 {len(eh)} 個，翻譯 {len(zh)} 個）")
        for i, (a, b) in enumerate(zip(eh, zh, strict=False)):
            if a != b:
                out.append(f"    第 {i + 1} 個標題層級不同：原文 {'#' * a}，翻譯 {'#' * b}")
                break
    # 標題不可原封不動保留英文句子（第一個 H1 網站不顯示；單一名詞如標頭名稱可保留）
    et, zt = heading_texts(src.read_text(encoding="utf-8")), heading_texts(dst.read_text(encoding="utf-8"))
    same = [e for i, (e, z) in enumerate(zip(et, zt, strict=False))
            if i > 0 and e == z and len(re.findall(r"[A-Za-z]{2,}", e)) >= 3
            and len(e.split()) >= 3]
    if same:
        out.append(f"{name}：有 {len(same)} 個標題沒有翻譯，例如「{same[0]}」")
    if len(eb) != len(zb):
        out.append(f"{name}：程式碼區塊數量不同（原文 {len(eb)}，翻譯 {len(zb)}）")
    else:
        for i, (a, b) in enumerate(zip(eb, zb, strict=True)):
            if a != b:
                out.append(f"{name}：第 {i + 1} 個程式碼區塊內容被改動")
    if len(dst.read_text(encoding="utf-8")) < len(src.read_text(encoding="utf-8")) * 0.25:
        out.append(f"{name}：翻譯長度不到原文的 1/4，可能沒翻完")
    return out


def main() -> int:
    names = [Path(a).name for a in sys.argv[1:]] or sorted(p.name for p in SHEETS.glob("*.md"))
    problems = [p for n in names for p in check(n)]
    print(f"檢查 {len(names)} 份翻譯，問題 {len(problems)} 個")
    for p in problems:
        print("  ✗", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
