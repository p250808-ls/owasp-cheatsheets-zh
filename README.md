# OWASP 資安備忘錄中文學習站

以 [OWASP Cheat Sheet Series](https://github.com/OWASP/CheatSheetSeries) 為教材的繁體中文資安自學網站。
每份文件都有中文導讀（白話說明、例子、檢查清單），後面附英文原文。

🌐 網站：<https://p250808-ls.github.io/owasp-cheatsheets-zh/>

## 資料夾說明

| 位置 | 內容 |
|---|---|
| `content/guides/` | 每份 Cheat Sheet 的中文導讀（檔名與原文相同） |
| `content/translations/` | 每份 Cheat Sheet 的中文全文翻譯（規範見 `content/TRANSLATION.md`） |
| `scripts/check_translations.py` | 檢查翻譯有沒有缺、標題結構與程式碼是否和原文一致 |
| `content/exercises/` | 「用 AI 寫安全程式」練習的範例與參考答案程式（網頁直接引用） |
| `scripts/verify_exercises.py` | 實際執行參考答案，確認安全版真的安全、示範的不安全版真的有漏洞 |
| `content/pages/` | 首頁、學習路線、名詞表等中文頁面 |
| `content/STYLE.md` | 中文導讀的寫作規範 |
| `content/overrides/assets/` | 網站樣式與「學習進度」功能 |
| `scripts/check_guides.py` | 檢查導讀有沒有缺、格式對不對、連結有沒有壞 |
| `scripts/build_docs.py` | 把原文＋導讀組成網站內容 |
| `UPSTREAM_COMMIT` | 使用的 OWASP 原文版本（固定，避免原文更新後與導讀不一致） |
| `upstream/` | OWASP 原文（不放進這個倉庫，建置時才下載） |

## 自動部署

推送到 `main` 後，GitHub Actions 會：下載固定版本原文 → 檢查導讀與翻譯 → 組合 → 建置 → 發佈到 GitHub Pages。
開 PR 時只會檢查與建置，不會發佈。

## 在自己電腦上預覽

```powershell
git clone https://github.com/OWASP/CheatSheetSeries.git upstream
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python scripts\check_guides.py
.venv\Scripts\python scripts\build_docs.py
.venv\Scripts\mkdocs serve
```

## 授權

- 英文原文 © OWASP Cheat Sheet Series Team，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。
- 中文導讀與本站內容同樣以 CC BY-SA 4.0 釋出（見 `LICENSE.md`）。
- 本站非 OWASP 官方網站。
