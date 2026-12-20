---
title_zh: 瀏覽器擴充功能漏洞
category: special
level: 中級
summary: 列出瀏覽器擴充功能常見的 13 類弱點，如權限過大、資料外洩、訊息傳遞與資料竊取。
---

## 一句話重點

擴充功能權限要最小、通訊要加密、輸入要驗證，敏感資料絕不放進網頁的環境。

## 白話解釋

瀏覽器擴充功能就像裝在瀏覽器裡的小幫手，能讀網頁、改網頁、存資料。正因為它的權限很大，一旦設計不當，就會變成攻擊者的跳板。例如擴充功能申請了「讀取所有網站」的權限，一旦被入侵，使用者的瀏覽紀錄與帳號資料都可能外流。

擴充功能還有一個特別之處：它有自己的「隔離環境」（content script 的 isolated world），跟網頁本身的環境分開。但如果擴充功能把敏感資料直接顯示在網頁上，或把資料交給在網頁環境執行的腳本，惡意網頁就能偷看。原文把這種問題稱為 DOM 資料竊取與原型（prototype）資料竊取。

另外，擴充功能裡的背景服務（Service Worker）權限高，內容腳本與網頁權限低。如果背景服務不檢查訊息來自誰，就會被惡意網頁間接指揮去做特權動作。整份文件把這些問題整理成 13 類，每一類都附漏洞說明、範例與對策。

## 核心觀念

- **權限過大**：只申請必要的權限，盡量用選用權限；Manifest V3 把網址存取獨立宣告在 `host_permissions` 或 `optional_host_permissions`。
- **資料外洩與不安全通訊**：所有外部通訊一律用 HTTPS，限制收集範圍、公開隱私政策，並在收集前取得使用者同意。
- **跨站腳本（XSS）與程式碼注入**：使用 CSP；避免 `innerHTML`、`eval()`，改用 `textContent`；用 DOMPurify 清理輸入；優先用擴充功能的訊息 API，而非把腳本注入網頁。
- **惡意更新**：不要在擴充功能內另外抓取並執行更新腳本，應透過官方市集更新，並避免載入遠端腳本。
- **第三方依賴**：定期用 npm audit 或 OWASP Dependency-Check 稽核，優先選用持續維護的函式庫。
- **內容安全政策（CSP）**：在 `content_security_policy.extension_pages` 設定限制，腳本只從擴充套件內載入；Manifest V3 不適用一般網頁的 nonce 或 hash 建議。
- **不安全儲存**：擴充功能儲存空間不加密，不要保存敏感資料；只在瀏覽器執行期間需要時用 `chrome.storage.session`；不要寫死 API 金鑰。
- **DOM 資料竊取**：不要把敏感資料直接渲染到網頁 DOM，改用彈出視窗、選項頁或側邊欄；Shadow DOM 也不夠可靠。
- **原型資料竊取**：不要在網頁環境處理敏感資料，必要時只傳遞非敏感結果（例如驗證結果），連 `postMessage` 也可能被攔截。
- **不安全的訊息傳遞**：背景服務要驗證 `sender.id` 與 `sender.url`／`sender.origin`，並對 `request.action` 與參數做白名單檢查。

## 實際例子

情境：背景服務收到訊息就去取機密。

```javascript
// ❌ 不安全：沒有驗證寄件者，惡意網頁可透過內容腳本觸發
chrome.runtime.onMessage.addListener((request, sender) => {
  if (request.action === 'fetchSecret') fetch(SECRET_API_URL);
});

// ✅ 安全：先驗證訊息來自自己的擴充功能
chrome.runtime.onMessage.addListener((request, sender) => {
  if (sender.id !== chrome.runtime.id) return;
  if (!sender.url?.startsWith('chrome-extension://')) return;
  if (request.action === 'fetchSecret') fetch(SECRET_API_URL);
});
```

情境二：內容腳本把使用者姓名與 email 塞進網頁的 `div`，頁面自己的腳本就能讀到並外傳；改在彈出視窗顯示即可避免。

## 自我檢查清單

- [ ] 每個權限與 `host_permissions` 是否都是必要的？能否改為選用權限？
- [ ] 所有對外連線是否都用 HTTPS？
- [ ] 是否避免了 `eval()`、`innerHTML` 與載入遠端腳本？
- [ ] `content_security_policy.extension_pages` 是否已設定且限制腳本來源？
- [ ] 敏感資料是否沒有放進網頁 DOM 或網頁環境的腳本？
- [ ] 是否沒有在程式碼中寫死金鑰，也沒有把敏感資料長期存放在擴充功能儲存空間？
- [ ] 訊息處理是否驗證 `sender.id`、`sender.url`，並對 `action` 做白名單？
- [ ] 第三方依賴是否定期稽核，隱私政策是否清楚揭露？

## 常見誤解

- **誤解**：用 Shadow DOM 包起來，網頁就看不到內容。
  **事實**：網頁腳本可查詢開放的 Shadow DOM，即使是封閉的，其他擴充功能仍可能用 `openOrClosedShadowRoot()` 穿透；最可靠的是獨立的擴充功能 UI。
- **誤解**：內容腳本跟擴充功能背景服務一樣可信。
  **事實**：內容腳本信任度較低，所有訊息都要當作不可信輸入驗證。
- **誤解**：`localStorage` 或擴充功能儲存空間可以存放令牌。
  **事實**：它們沒有加密，敏感資料盡量不要持久保存。

## 延伸閱讀

- [內容安全政策（CSP）](Content_Security_Policy_Cheat_Sheet.md)
- [跨站腳本防範（XSS）](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [DOM 型 XSS 防範](DOM_based_XSS_Prevention_Cheat_Sheet.md)
- [原型污染防範](Prototype_Pollution_Prevention_Cheat_Sheet.md)
- [HTML5 安全](HTML5_Security_Cheat_Sheet.md)
