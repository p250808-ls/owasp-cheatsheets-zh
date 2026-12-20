"""檢查每份中文導讀：有沒有缺、欄位對不對、必要段落齊不齊、連結有沒有壞。

用法：python scripts/check_guides.py [upstream 資料夾]
有任何問題就以非 0 結束，讓自動部署停下來。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "upstream"
GUIDES = ROOT / "content" / "guides"

CATEGORIES = {"basics", "authn", "authz", "injection", "web-frontend", "api", "crypto", "data",
              "ops", "cloud", "supply-chain", "ai", "frameworks", "special", "process"}
LEVELS = {"入門", "中級", "進階"}
SECTIONS = ["## 一句話重點", "## 白話解釋", "## 核心觀念", "## 實際例子", "## 自我檢查清單", "## 常見誤解"]
LINK_RE = re.compile(r"\]\(([^)#\s]+\.md)(#[^)]*)?\)")


def main() -> int:
    sheets = {p.name for p in (UPSTREAM / "cheatsheets").glob("*.md")}
    guides = {p.name for p in GUIDES.glob("*.md")}
    problems: list[str] = []

    for name in sorted(sheets - guides):
        problems.append(f"缺少導讀：{name}")
    for name in sorted(guides - sheets):
        problems.append(f"多出來的導讀（原文沒有這份）：{name}")

    for name in sorted(guides & sheets):
        text = (GUIDES / name).read_text(encoding="utf-8")
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
        if not m:
            problems.append(f"{name}：開頭缺少 --- 欄位區")
            continue
        try:
            meta = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError as e:
            problems.append(f"{name}：欄位區格式錯誤 {e}")
            continue
        if not meta.get("title_zh"):
            problems.append(f"{name}：缺 title_zh")
        if meta.get("category") not in CATEGORIES:
            problems.append(f"{name}：category 不合法（{meta.get('category')}）")
        if meta.get("level") not in LEVELS:
            problems.append(f"{name}：level 不合法（{meta.get('level')}）")
        if not meta.get("summary"):
            problems.append(f"{name}：缺 summary")
        for s in SECTIONS:
            if s not in text:
                problems.append(f"{name}：缺段落「{s}」")
        for link, _ in LINK_RE.findall(text):
            if "://" not in link and Path(link).name not in sheets:
                problems.append(f"{name}：連到不存在的文件 {link}")

    print(f"原文 {len(sheets)} 份，導讀 {len(guides)} 份，問題 {len(problems)} 個")
    for p in problems:
        print("  ✗", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
