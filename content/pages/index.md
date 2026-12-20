---
title: 首頁
hide:
  - navigation
---

# OWASP 資安備忘錄中文學習站

這是一個**自學用**的繁體中文資安網站。教材來自全球最常被引用的應用程式安全指南之一 ——
[OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/)，共 {{TOTAL}} 份主題文件。

每一份文件都分成兩個部分：

1. **中文導讀**：用白話講這份在說什麼、為什麼重要、舉例、給你一份可以打勾的檢查清單。
2. **原文全文**：OWASP 官方完整內容的**中文翻譯**，隨時可以一鍵切換成英文原文對照。

<div id="progress-box" class="progress-box" data-total="{{TOTAL}}">📈 學習進度載入中…</div>

## 從哪裡開始？

| 如果你是… | 建議從這裡開始 |
|---|---|
| 完全新手，想知道資安在講什麼 | [學習路線 → 第一站](learning-path.md#1) |
| 想先搞懂常見名詞 | [資安名詞表](glossary.md) |
| 在找某個特定主題（例如密碼、XSS、Docker） | [全部文件清單](all.md) 或右上角搜尋 🔍 |
| 想照領域系統化地讀 | 左側「分類」選單 |
| 想動手練習用 AI 寫安全的程式 | [🧪 三個 AI 安全寫程式練習](exercises/index.md) |

## 這個網站可以怎麼用

- **標記已讀**：每篇文件標題下方有「☐ 標記為已讀」按鈕，讀完按一下，清單上就會出現 ✅。
- **檢查清單可以打勾**：導讀裡的「自我檢查清單」可以直接勾選，下次回來還在。
- **進度只存在你的瀏覽器**：不需要註冊，也不會上傳任何資料。換電腦或清除瀏覽器資料會重來。

詳細說明請看 [如何使用本站](how-to-use.md)。

## 15 個學習分類

| 分類 | 你會學到 |
|---|---|
| [🧭 入門觀念與安全設計](categories/basics.md) | 資安基本名詞、威脅建模、怎麼在設計階段就想到安全 |
| [🔑 身分驗證與工作階段](categories/authn.md) | 登入、密碼、雙重驗證、Passkey、Session、OAuth、JWT |
| [🚪 授權與存取控制](categories/authz.md) | 「登入後能做什麼」：權限設計、IDOR、多租戶隔離 |
| [💉 輸入驗證與注入攻擊](categories/injection.md) | SQL 注入、指令注入、檔案上傳、SSRF、反序列化 |
| [🌐 網頁與瀏覽器安全](categories/web-frontend.md) | XSS、CSRF、CSP、點擊劫持、Cookie、HTTP 標頭 |
| [🔌 API 與網路服務](categories/api.md) | REST、GraphQL、WebSocket、Webhook、微服務 |
| [🔐 密碼學與傳輸安全](categories/crypto.md) | TLS/HTTPS、金鑰管理、資料加密 |
| [🗄️ 資料、隱私與機密管理](categories/data.md) | 個資保護、密碼與金鑰存放、資料庫安全 |
| [📋 記錄、錯誤處理與維運防禦](categories/ops.md) | 日誌、錯誤訊息、阻斷服務、機器人防護 |
| [☁️ 雲端、容器與基礎設施](categories/cloud.md) | Docker、Kubernetes、雲端架構、零信任 |
| [📦 軟體供應鏈與 CI/CD](categories/supply-chain.md) | 第三方套件、SBOM、GitHub Actions |
| [🤖 AI 與 LLM 安全](categories/ai.md) | Prompt Injection、AI Agent、MCP、RAG |
| [🧩 程式語言與框架](categories/frameworks.md) | Java、.NET、Node.js、Django、React… 各自的注意事項 |
| [📱 行動裝置與特殊領域](categories/special.md) | 手機 App、車用、無人機、支付 |
| [🔍 開發流程與審查](categories/process.md) | 程式碼審查、安全測試自動化 |

!!! warning "關於內容正確性"
    中文導讀是根據原文整理的學習筆記，方便理解；**實際做決策或寫程式時，請以下方英文原文為準**。
    原文快照版本記錄在[關於與授權](about.md)頁。
