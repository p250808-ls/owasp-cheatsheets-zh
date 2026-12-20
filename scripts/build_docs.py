"""把 OWASP 原文 + 中文導讀組成 MkDocs 網站的 docs/ 資料夾與 mkdocs.yml。

用法：python scripts/build_docs.py [upstream 資料夾]
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "upstream"
CONTENT = ROOT / "content"
DOCS = ROOT / "docs"

CATEGORIES = [
    ("basics", "入門觀念與安全設計", "🧭"),
    ("authn", "身分驗證與工作階段", "🔑"),
    ("authz", "授權與存取控制", "🚪"),
    ("injection", "輸入驗證與注入攻擊", "💉"),
    ("web-frontend", "網頁與瀏覽器安全", "🌐"),
    ("api", "API 與網路服務", "🔌"),
    ("crypto", "密碼學與傳輸安全", "🔐"),
    ("data", "資料、隱私與機密管理", "🗄️"),
    ("ops", "記錄、錯誤處理與維運防禦", "📋"),
    ("cloud", "雲端、容器與基礎設施", "☁️"),
    ("supply-chain", "軟體供應鏈與 CI/CD", "📦"),
    ("ai", "AI 與 LLM 安全", "🤖"),
    ("frameworks", "程式語言與框架", "🧩"),
    ("special", "行動裝置與特殊領域", "📱"),
    ("process", "開發流程與審查", "🔍"),
]
CAT_NAME = {k: n for k, n, _ in CATEGORIES}
LEVELS = ["入門", "中級", "進階"]
LEVEL_BADGE = {"入門": "🟢 入門", "中級": "🟡 中級", "進階": "🔴 進階"}

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def parse_front_matter(text: str) -> tuple[dict, str]:
    m = FM_RE.match(text)
    if not m:
        return {}, text
    return yaml.safe_load(m.group(1)) or {}, text[m.end():]


def demote_headings(md: str) -> tuple[str, str]:
    """移除第一個 H1（回傳其文字），其餘標題降一級；不動程式碼區塊。"""
    out, title, in_fence = [], "", False
    for line in md.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence and line.startswith("#"):
            m = re.match(r"^(#{1,6})\s+(.*)$", line)
            if m:
                if len(m.group(1)) == 1 and not title:
                    title = m.group(2).strip()
                    continue
                level = min(len(m.group(1)) + 1, 6)
                line = "#" * level + " " + m.group(2)
        out.append(line)
    return "\n".join(out), title


def main() -> None:
    sheets_dir = UPSTREAM / "cheatsheets"
    if not sheets_dir.is_dir():
        sys.exit(f"找不到 {sheets_dir}，請先 clone OWASP/CheatSheetSeries 到 upstream/")

    if DOCS.exists():
        shutil.rmtree(DOCS)
    shutil.copytree(CONTENT / "pages", DOCS)
    shutil.copytree(UPSTREAM / "assets", DOCS / "assets")
    shutil.copytree(CONTENT / "overrides" / "assets", DOCS / "site-assets")
    (DOCS / "cheatsheets").mkdir()
    (DOCS / "categories").mkdir()

    commit = (ROOT / "UPSTREAM_COMMIT").read_text().strip() if (ROOT / "UPSTREAM_COMMIT").exists() else "master"
    entries, missing = [], []

    for src in sorted(sheets_dir.glob("*.md")):
        name = src.name
        original, en_title = demote_headings(src.read_text(encoding="utf-8"))
        guide_path = CONTENT / "guides" / name
        if guide_path.exists():
            meta, guide = parse_front_matter(guide_path.read_text(encoding="utf-8"))
        else:
            meta, guide = {}, '!!! note "中文導讀撰寫中"\n    這份文件的中文導讀還沒寫好，請先閱讀下方英文原文。\n'
            missing.append(name)
        cat = meta.get("category") if meta.get("category") in CAT_NAME else "special"
        level = meta.get("level") if meta.get("level") in LEVELS else "中級"
        title_zh = meta.get("title_zh") or en_title
        summary = meta.get("summary", "")
        entries.append(dict(file=name, en=en_title, zh=title_zh, cat=cat, level=level, summary=summary))

        page = f"""---
title: {title_zh}
---

# {title_zh}

<div class="sheet-meta" data-sheet="{name}">
<span class="en-title">{en_title}</span>
<span class="badge">{LEVEL_BADGE[level]}</span>
<a class="badge" href="../categories/{cat}.md">{CAT_NAME[cat]}</a>
</div>

{guide.strip()}

---

## 📄 英文原文

!!! info "關於原文"
    以下是 OWASP Cheat Sheet Series 的英文原文，依 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 授權轉載，未經修改（僅調整標題層級）。
    原始頁面：<https://cheatsheetseries.owasp.org/cheatsheets/{name.replace('.md', '.html')}>
    原始檔案：<https://github.com/OWASP/CheatSheetSeries/blob/{commit}/cheatsheets/{name}>

{original.strip()}
"""
        (DOCS / "cheatsheets" / name).write_text(page, encoding="utf-8")

    # 分類頁與全部清單
    def table(items: list[dict], prefix: str, with_cat: bool = False) -> str:
        head = "| 主題 | 難度 | " + ("分類 | " if with_cat else "") + "說明 |\n|---|---|" + ("---|" if with_cat else "") + "---|\n"
        rows = []
        for e in items:
            cat_cell = f"{CAT_NAME[e['cat']]} | " if with_cat else ""
            rows.append(
                f"| [{e['zh']}]({prefix}{e['file']})<br><small>{e['en']}</small> | {LEVEL_BADGE[e['level']]} | {cat_cell}{e['summary']} |"
            )
        return head + "\n".join(rows) + "\n"

    def sort_key(e: dict):
        return (LEVELS.index(e["level"]), e["en"])

    nav_cats = []
    for key, cname, icon in CATEGORIES:
        items = sorted([e for e in entries if e["cat"] == key], key=sort_key)
        if not items:
            continue
        (DOCS / "categories" / f"{key}.md").write_text(
            f"# {icon} {cname}\n\n本分類共 {len(items)} 份文件，建議由「🟢 入門」往下讀。\n\n"
            + table(items, "../cheatsheets/"),
            encoding="utf-8",
        )
        nav_cats.append({f"{icon} {cname}": [{"本分類總覽": f"categories/{key}.md"}]
                         + [{e["zh"]: f"cheatsheets/{e['file']}"} for e in items]})

    all_sorted = sorted(entries, key=lambda e: e["en"])
    (DOCS / "all.md").write_text(
        f"# 全部 {len(entries)} 份文件\n\n在下方輸入關鍵字即可篩選（中英文都可以）。\n\n"
        '<input id="sheet-filter" type="search" placeholder="例如：密碼、XSS、Docker…">\n\n'
        + table(all_sorted, "cheatsheets/", with_cat=True),
        encoding="utf-8",
    )

    # mkdocs.yml
    cfg = yaml.safe_load((ROOT / "mkdocs.base.yml").read_text(encoding="utf-8"))
    cfg["nav"] = [
        {"首頁": "index.md"},
        {"如何使用本站": "how-to-use.md"},
        {"學習路線": "learning-path.md"},
        {"資安名詞表": "glossary.md"},
        {"全部文件清單": "all.md"},
        {"分類": nav_cats},
        {"關於與授權": "about.md"},
    ]
    with open(ROOT / "mkdocs.yml", "w", encoding="utf-8") as f:
        f.write("# 此檔由 scripts/build_docs.py 產生，請改 mkdocs.base.yml\n")
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)

    for p in DOCS.glob("*.md"):
        t = p.read_text(encoding="utf-8")
        if "{{" in t:
            t = t.replace("{{TOTAL}}", str(len(entries))).replace("{{UPSTREAM}}", commit)
            p.write_text(t, encoding="utf-8")

    print(f"完成：{len(entries)} 份文件，缺中文導讀 {len(missing)} 份")
    for m in missing:
        print("  缺：", m)


if __name__ == "__main__":
    main()
