---
title_zh: 跨站請求偽造（CSRF）防護
category: web-frontend
level: 中級
summary: 防止惡意網站利用你的登入狀態，偷偷替你送出轉帳、改密碼等請求。
---

## 一句話重點

優先用框架內建的 CSRF 防護，否則在所有改變狀態的請求加上 Token。

## 白話解釋

你登入了網路銀行，沒登出就去逛別的網站。其中一個惡意網站內藏一張看不見的表單，自動送出「轉帳給壞人」的請求。瀏覽器發請求時會自動帶上你的 Cookie，銀行伺服器看到有效的登入狀態，就當成你本人的操作。這就是跨站請求偽造（Cross-Site Request Forgery，CSRF）。

攻擊者看不到回應，但只要伺服器照做，就能達成轉帳、改密碼、提升權限等使用者本來就能做的任何事。因為攻擊利用的是瀏覽器自動附帶 Cookie 的特性，所以光有「已登入」不足以證明這個請求是使用者本人想要的。

原文也強調：跨站腳本（XSS）可以破壞所有 CSRF 防護，所以兩者要一起處理；而且絕對不要用 GET 請求來做會改變狀態的操作。

## 核心觀念

- **先用框架內建防護**：.NET、Go 1.25 以上的 `CrossOriginProtection` 等已提供，比自己實作更不容易出錯。
- **同步器 Token 模式（有狀態）**：伺服器產生不可預測的隨機 Token，存在工作階段，每個請求驗證；Token 放在表單隱藏欄位或自訂標頭，不可放在 URL 或日誌。
- **簽章式雙重提交 Cookie（無狀態，建議）**：用 HMAC 並綁定工作階段，Token 要從標頭或表單欄位提交，不能只靠 Cookie；單純的「天真版」可被注入 Cookie 繞過，不建議使用。
- **Fetch Metadata 標頭**：以 `Sec-Fetch-Site` 為主，對 `cross-site` 的非安全方法（POST/PUT/PATCH/DELETE）直接拒絕；沒送標頭的舊瀏覽器必須有退而求其次的 Origin／Referer 驗證。
- **驗證 Origin／Referer**：比對時要嚴格（避免 `example.org.attacker.com` 通過）；缺少標頭或 `Origin: null` 不能當作同源證據。
- **自訂請求標頭**：AJAX／API 可要求自訂標頭（會觸發 CORS 預檢），並限制可信來源，避免用萬用字元或寬鬆的子網域規則。
- **禁止簡單內容類型**：API 不要接受 `text/plain` 等簡單請求格式。
- **SameSite Cookie**：是縱深防禦，不是萬靈丹：`Lax` 仍允許安全方法的頂層導覽；以註冊網域為範圍，兄弟子網域仍算同站；要明確設定而不是依賴預設。
- **Cookie 前綴 `__Host-`**：避免從子網域覆寫 Cookie。
- **用戶端 CSRF**：JavaScript 若用 URL 等可控輸入組出請求，會讓 Token 與 SameSite 都失效；要避免或嚴格驗證。
- **高敏感操作要使用者參與**：重新驗證或一次性 Token；不要用 CAPTCHA。
- **登入表單也要防**：用預先工作階段與 Token，登入後須重建新的工作階段。

## 實際例子

**情境：表單轉帳**

```html
<!-- ❌ 不安全：只靠 Cookie 辨識身分 -->
<form action="/transfer" method="post">...</form>

<!-- ✅ 安全：加上伺服器驗證的隨機 Token -->
<form action="/transfer" method="post">
  <input type="hidden" name="CSRFToken" value="伺服器產生的隨機值">
</form>
```

**情境：Fetch Metadata 檢查**

```js
const SAFE = new Set(['GET','HEAD','OPTIONS']);
if (req.get('Sec-Fetch-Site') === 'cross-site' && !SAFE.has(req.method)) {
  return false; // 拒絕跨站的改變狀態請求
}
```

## 自我檢查清單

- [ ] 框架是否已有內建 CSRF 防護，並已啟用且正確設定？
- [ ] 所有改變狀態的請求（POST/PUT/PATCH/DELETE）是否都要驗證 Token 或 Fetch Metadata？
- [ ] 是否沒有任何 GET 請求會改變伺服器狀態？
- [ ] Token 是否不可預測、不放在 URL 與日誌中？
- [ ] 若用雙重提交，是否為簽章版且綁定工作階段？
- [ ] 工作階段 Cookie 是否明確設定 `SameSite` 與 `Secure`，並考慮 `__Host-` 前綴？
- [ ] API 是否拒絕簡單內容類型，且 CORS 只允許明確的來源？
- [ ] 是否同時防範 XSS 與用戶端 CSRF，並對敏感操作要求重新驗證？

## 常見誤解

- **誤解**：改成 POST 就不會被 CSRF。
  **事實**：表單可以輕易送出 POST，必須有 Token 或其他驗證機制。
- **誤解**：設了 SameSite 就不用其他防護。
  **事實**：`Lax` 仍允許安全方法的頂層導覽、兄弟子網域仍算同站，且對用戶端 CSRF 無效，只能當縱深防禦。
- **誤解**：用 CAPTCHA 可以擋 CSRF。
  **事實**：CAPTCHA 是防機器人的，原文明確說不要拿來防 CSRF。

## 延伸閱讀

- [跨站腳本防護](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [CORS 安全](CORS_Security_Cheat_Sheet.md)
- [工作階段管理](Session_Management_Cheat_Sheet.md)
- [HTTP 標頭](HTTP_Headers_Cheat_Sheet.md)
- [點擊劫持防禦](Clickjacking_Defense_Cheat_Sheet.md)
