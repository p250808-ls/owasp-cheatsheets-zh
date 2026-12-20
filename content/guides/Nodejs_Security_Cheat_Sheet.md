---
title_zh: Node.js 安全
category: frameworks
level: 中級
summary: Node.js 應用程式在請求處理、錯誤處理、伺服器設定與平台層面的安全實務。
---

## 一句話重點

限制輸入大小、驗證輸入型別、做好錯誤處理，並善用 Helmet 與權限模型。

## 白話解釋

Node.js 跟其他網頁框架一樣會遇到各種網頁漏洞，但它有自己的特色：單執行緒、事件驅動。這就像一家只有一位櫃台人員的店，他很會同時處理很多事，但只要有一位客人拿出一大疊文件讓他處理很久，後面所有人都得等。所以大型請求、耗時運算、糟糕的正規表示式都可能造成阻斷服務。

另一個特色是 JavaScript 的動態性：同一個查詢參數 `?foo=bar`，可能被解析成字串、陣列或物件，取決於網址怎麼寫（例如 `?foo[bar]=baz`）。如果程式假設它永遠是字串，攻擊者就能送出物件造成非預期行為。

原文把建議分成四類：應用程式安全、錯誤與例外處理、伺服器安全、平台安全。

## 核心觀念

- **設定請求大小限制**：針對各路由設定 body 解析上限（如 JSON `100kb`），並在反向代理處再限制；上傳用串流解析並限制檔案大小與數量。
- **不要阻塞事件迴圈**：耗時運算改非同步；同步與非同步混用可能產生競態條件。
- **輸入驗證**：用白名單最好；留意查詢參數可能是陣列或物件；可用 validator 等套件。
- **輸出編碼**：依輸出情境（HTML、JavaScript、URL 等）編碼；要顯示使用者 HTML 時用 DOMPurify 或 sanitize-html。
- **記錄安全事件**：用 Pino 或 Winston 輸出結構化日誌，清理換行字元防止日誌注入，絕不記錄密碼、金鑰、權杖。
- **防暴力破解與 CSRF**：對登入、重設密碼等端點限流（express-rate-limit），多實例要用共用儲存；`trust proxy` 不要設成 `true`；使用框架內建 CSRF 防護，避免已封存的 `csurf`。
- **移除不必要的路由**：Sails、Feathers 這類框架會自動產生 REST 端點，要關掉不用的。
- **防 HTTP 參數污染（HPP）與只回傳必要欄位**：可用 `hpp`；回傳使用者物件時只給需要的欄位。
- **Node.js 權限模型**：用 `--permission` 搭配 `--allow-fs-read` 等旗標限制檔案、子程序等；注意符號連結仍會被跟隨。
- **錯誤處理**：`uncaughtException` 只能當最後手段，做完同步清理就以非零代碼結束；`EventEmitter` 要註冊 `'error'` 監聽器。
- **伺服器設定**：Cookie 設 `httpOnly`、`Secure`、`SameSite`；用 Helmet 設安全標頭，但要檢視 CSP 與 HSTS 設定，並自行設 `Cache-Control`。
- **平台層面**：更新套件（`npm audit`）、避免 `eval()` 與 `child_process.exec`（`node:vm` 不是安全機制）、避免 ReDoS 正規表示式、使用安全 linter 與嚴格模式。

## 實際例子

情境：搜尋 API 以 `req.query.keyword` 組查詢。

```javascript
// ❌ 不安全：假設 keyword 一定是字串，且 body 解析沒有限制大小
app.use(express.json());
const keyword = req.query.keyword;     // ?keyword[$ne]=x 時會是物件

// ✅ 安全：限制大小、驗證型別
app.post('/json', express.json({ limit: '100kb' }), handler);
if (typeof req.query.keyword !== 'string') return res.status(400).end();
```

另一個例子：把 `child_process.exec("convert " + filename)` 改為不經 shell 的方式並驗證檔名，避免指令注入。

## 自我檢查清單

- [ ] 各路由的 body 解析是否設定大小上限，且反向代理有總量限制？
- [ ] 是否驗證查詢參數與 body 的型別（字串、陣列、物件）？
- [ ] 登入與重設密碼等端點是否有限流，且多實例共用儲存？
- [ ] 是否使用 Helmet，並檢查 CSP 與 HSTS 是否符合部署？
- [ ] Cookie 是否設定 `httpOnly`、`Secure`、`SameSite`？
- [ ] 是否避免 `eval()`、`child_process.exec` 帶入使用者輸入？
- [ ] `uncaughtException` 處理器是否以非零代碼結束，錯誤細節是否不回傳給使用者？
- [ ] 是否定期 `npm audit`，並使用安全 linter 與 SAST？

## 常見誤解

- **誤解**：Express 的 body 解析器已經幫我限制了所有請求。
  **事實**：若內容類型不符，解析器會直接略過；全域解析器先執行，也會讓後面路由的限制失效。
- **誤解**：`uncaughtException` 捕捉到之後可以繼續執行。
  **事實**：應用程式已處於未定義狀態，只應做同步清理後結束。
- **誤解**：用 `node:vm` 就能安全執行不可信的程式碼。
  **事實**：原文明確說它不是安全機制。

## 延伸閱讀

- [輸入驗證](Input_Validation_Cheat_Sheet.md)
- [跨站腳本防禦（XSS）](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [跨站請求偽造防禦（CSRF）](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [HTTP 安全標頭](HTTP_Headers_Cheat_Sheet.md)
- [日誌記錄](Logging_Cheat_Sheet.md)
- [NPM 安全](NPM_Security_Cheat_Sheet.md)
