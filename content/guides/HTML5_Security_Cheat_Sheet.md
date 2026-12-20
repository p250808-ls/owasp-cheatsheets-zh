---
title_zh: HTML5 安全
category: web-frontend
level: 中級
summary: 安全使用 postMessage、CORS、本機儲存、iframe 沙盒與 Service Worker 等 HTML5 功能。
---

## 一句話重點

HTML5 的新功能很強大，但訊息、儲存、跨來源與沙盒都要小心設定。

## 白話解釋

HTML5 讓網頁能做的事變多了：頁面之間互相傳訊（postMessage）、把資料存在瀏覽器（localStorage、IndexedDB）、在背景跑腳本（Web Worker、Service Worker）、嵌入別人的內容（iframe）。每增加一項能力，就多一個攻擊者可以嘗試的入口。

以 postMessage 為例，它像兩棟大樓之間的對講機。你如果不確認對方是誰就照著說的做，任何人都能假裝成合法的夥伴對你下令。本機儲存則像把東西放在一個誰都能打開的置物櫃：只要網站有一個 XSS 漏洞，櫃子裡的東西就被全部偷走，所以不能放工作階段識別碼這類機密。

另一個冷門但有趣的攻擊是「反向 tabnabbing」：被你連過去的新分頁可以透過 `window.opener` 偷偷把原本的分頁換成假的登入頁。

## 核心觀念

- **postMessage**：送訊息時明確指定目標來源，不用 `*`；接收時檢查 `event.origin` 且要完整相等（不要用 `indexOf`）、驗證 `data`、當資料不當程式碼（用 `textContent`，不要 `innerHTML` 或 `eval`）；來源是字串 `"null"` 的不可信任。
- **CORS**：只允許明確信任的網域，不使用 `*` 或盲目回傳 `Origin`；CORS 不能取代 CSRF 防護；不要只靠 Origin 標頭做存取控制。
- **Web Storage**：不放敏感資訊與工作階段 ID；XSS 可讀寫其中資料，讀出時要當不可信輸入；避免多個應用共用同一個來源。
- **IndexedDB**：目前的標準，仍不提供機密性，不要放權杖與憑證；Web SQL 已被移除，Application Cache 也已移除，改用 Service Worker。
- **反向 tabnabbing**：連結加 `rel="noopener noreferrer"`，`window.open` 加 `noopener,noreferrer`，並可加 `Referrer-Policy`。
- **iframe sandbox**：不可信內容放進加上 `sandbox` 屬性的 iframe；防點擊劫持用 `X-Frame-Options` 或 CSP `frame-ancestors`。
- **Service Worker**：只從自己來源、經 HTTPS 註冊；限制範圍；準備可更新或註銷的恢復流程；敏感回應不要放進 Cache API。
- **Web Worker 與表單提示**：不要用使用者輸入建立 Worker；`autocomplete="off"` 不保證不儲存。

## 實際例子

情境：頁面收到 postMessage 後，用 `indexOf(".owasp.org")` 判斷來源。攻擊者註冊 `owasp.org.attacker.com`，就通過檢查了。

```javascript
// ❌ 不安全：部分比對、且直接寫入 DOM
if (e.origin.indexOf(".owasp.org") !== -1) {
  el.innerHTML = e.data;
}

// ✅ 安全：完整比對來源，並以文字處理
if (e.origin === "https://www.owasp.org") {
  el.textContent = e.data;
}
```

另一個例子是外部連結：

```html
<!-- ✅ 切斷 window.opener -->
<a href="https://example.com" target="_blank" rel="noopener noreferrer">外部連結</a>
```

## 自我檢查清單

- [ ] `postMessage` 是否明確指定目標來源，而非 `*`？
- [ ] 接收端是否以完整相等比對 `event.origin`，且驗證並僅以文字處理 `data`？
- [ ] localStorage、sessionStorage、IndexedDB 中是否沒有權杖、工作階段 ID 或密碼？
- [ ] CORS 設定是否只允許明確的信任網域？
- [ ] 所有 `target="_blank"` 的連結是否加了 `rel="noopener noreferrer"`？
- [ ] 不可信內容的 iframe 是否有 `sandbox` 屬性？
- [ ] 是否有 `X-Frame-Options` 或 `frame-ancestors` 防止被嵌入？
- [ ] Service Worker 是否限制範圍、走 HTTPS，且不快取敏感回應？

## 常見誤解

- **誤解**：只要用 `indexOf` 檢查來源包含我的網域就安全。
  **事實**：`owasp.org.attacker.com` 也會通過，必須與完整來源相等。
- **誤解**：`autocomplete="off"` 可以防止瀏覽器儲存密碼。
  **事實**：瀏覽器仍可能提示儲存並自動填入登入憑證，不要把它當保護機制。
- **誤解**：CORS 設好了就不用做 CSRF 防護。
  **事實**：CORS 不阻止資料送到未授權的地方，仍需要一般的 CSRF 防護。

## 延伸閱讀

- [跨站腳本（XSS）防護](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [DOM 型 XSS 防護](DOM_based_XSS_Prevention_Cheat_Sheet.md)
- [CORS 安全](CORS_Security_Cheat_Sheet.md)
- [WebSocket 安全](WebSocket_Security_Cheat_Sheet.md)
- [點擊劫持防禦](Clickjacking_Defense_Cheat_Sheet.md)
