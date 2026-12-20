---
title_zh: CORS 跨來源資源共用安全
category: web-frontend
level: 中級
summary: 正確設定 CORS，只讓你信任的網站讀取使用者的資料，不要誤開大門。
---

## 一句話重點

CORS 是「允許哪些網站讀你的回應」的名單，寫得越寬越危險。

## 白話解釋

瀏覽器有個「同源政策」：A 網站的頁面預設不能讀 B 網站的回應，就像不同公寓的住戶不能隨便進對方家裡。CORS（跨來源資源共用）是 B 網站主動跟瀏覽器說「某些來源可以讀我的回應」，透過 `Access-Control-Allow-Origin` 等標頭達成。

所以 CORS 其實是在「放寬」限制。你允許的每個來源，都能讀取伺服器回傳給該使用者瀏覽器的內容。如果設定成「誰來都放行」，再加上允許帶 Cookie（`Access-Control-Allow-Credentials: true`），任何惡意網站都能讀到使用者登入後的資料。

另外要注意，CORS 只是瀏覽器的規則：用 curl 或其他程式發請求完全不受影響，也不能取代伺服器端的驗證與授權，更不能防 CSRF。

## 核心觀念

- **CORS 不是存取控制**：只有瀏覽器內的腳本受它約束，任何其他用戶端都能偽造 `Origin`；每個請求仍要在伺服器驗證與授權。
- **CORS 不能防 CSRF**：像表單 POST 這類請求不需預檢（preflight），伺服器照樣處理，只是回應讀不到；要用 CSRF 防護機制。
- **預設不送 CORS 標頭最安全**：只在真的需要被其他來源讀取的端點加上。
- **用固定白名單比對完整來源**：比對包含協定、主機、連接埠的完整 `Origin`，完全相符才回傳。
- **不要盲目反射 `Origin`、不要用前綴後綴或鬆散的正規表示式、不要允許 `null`**，也不要允許 `http://` 來源。
- **避免信任所有子網域**：任一被允許的子網域只要有 XSS，攻擊者就能讀你的回應；列出確實需要的來源即可。
- **憑證要謹慎**：只對需要的端點與來源啟用 `Access-Control-Allow-Credentials`；瀏覽器不接受帶憑證請求配 `*`，也不要用反射來繞過。
- **回應要加 `Vary: Origin`**：當 `Access-Control-Allow-Origin` 隨請求來源變動時，避免快取把某來源的結果發給別的來源。
- **預檢不等於授權**：預檢請求不要做任何動作，也要對真正的請求授權；`Allow-Methods`、`Allow-Headers` 只開需要的，`Max-Age` 不要太長。
- **內部服務不要送寬鬆的 CORS**：公開網站可讓使用者的瀏覽器去打 localhost 或內網服務，若回應 `*` 就會被讀走。

## 實際例子

**情境：反射 Origin 又允許帶 Cookie**

```javascript
// ❌ 不安全：任何來源都被信任，且允許帶憑證
res.setHeader('Access-Control-Allow-Origin', req.headers.origin);
res.setHeader('Access-Control-Allow-Credentials', 'true');

// ✅ 安全：只放行白名單內的完整來源
const allowedOrigins = new Set(['https://app.example.com']);
const origin = req.headers.origin;
if (origin && allowedOrigins.has(origin)) {
  res.setHeader('Access-Control-Allow-Origin', origin);
}
res.append('Vary', 'Origin');
```

**情境：後綴比對的陷阱**

用「結尾是 example.com」判斷，`attackerexample.com` 也會通過；用「開頭是 example.com」判斷，`example.com.attacker.net` 也會通過。應該用完整來源逐字比對。

## 自我檢查清單

- [ ] 只有真正需要跨來源讀取的端點才有 CORS 標頭嗎？
- [ ] `Access-Control-Allow-Origin` 是用固定白名單比對，而不是直接反射請求的 `Origin`？
- [ ] 白名單裡沒有 `null`、沒有 `http://` 來源、沒有用鬆散的萬用字元或正規表示式？
- [ ] `Access-Control-Allow-Credentials: true` 只用在必要的端點與特定來源？
- [ ] 隨來源變動的回應都有 `Vary: Origin`？
- [ ] 預檢請求不執行動作，真正的請求仍有授權檢查？
- [ ] 框架的 CORS 設定（如 Express `origin: true`）沒有等同於「全部允許」？
- [ ] 內網與本機開發服務沒有送出寬鬆的 CORS 標頭並要求驗證？

## 常見誤解

- **誤解**：設定了 CORS 就能擋掉別人亂打我的 API。
  **事實**：CORS 只由瀏覽器執行，其他用戶端可以任意偽造 `Origin`，所以伺服器端的驗證授權不能省。
- **誤解**：有 CORS 設定就不用擔心 CSRF。
  **事實**：某些跨來源請求不需預檢就會被送出，伺服器照樣處理；要用 CSRF 專用的防護。
- **誤解**：`Access-Control-Allow-Origin: *` 一定不安全。
  **事實**：對真正公開、不需憑證的資料（如公開 API、靜態資源）是可以的，但不要用在依使用者網路位置或環境權限而異的回應。

## 延伸閱讀

- [跨站請求偽造防護](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [HTTP 標頭](HTTP_Headers_Cheat_Sheet.md)
- [內容安全政策](Content_Security_Policy_Cheat_Sheet.md)
- [REST 安全](REST_Security_Cheat_Sheet.md)
