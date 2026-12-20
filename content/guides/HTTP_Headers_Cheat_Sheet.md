---
title_zh: HTTP 安全回應標頭
category: web-frontend
level: 入門
summary: 用幾行 HTTP 回應標頭設定，讓瀏覽器幫你擋掉多種常見網頁攻擊。
---

## 一句話重點

正確設定 HTTP 回應標頭，是成本很低的網頁安全加分項。

## 白話解釋

HTTP 回應標頭像是伺服器隨著網頁一起交給瀏覽器的「使用說明」。瀏覽器看了說明，才知道這個網頁能不能被別人嵌入、能不能載入外部腳本、要不要強制用 HTTPS。沒有這些說明，瀏覽器就用寬鬆的預設行為，攻擊者便有空間發揮。

舉例來說：沒有設定防嵌入的標頭，別人就能用透明 iframe 把你的網頁蓋住，騙使用者點擊（點擊劫持）；沒有設定 `X-Content-Type-Options`，瀏覽器可能把一個「看起來像圖片」的檔案當成腳本執行；而 `Server`、`X-Powered-By` 等標頭則會洩漏你用的軟體與版本，替攻擊者省下偵察時間。

原文提醒：標頭是「縱深防禦」的一環，不是萬靈丹，尤其要依應用情境（網頁或純 API）決定要不要設。

## 核心觀念

- **防嵌入**：優先用 CSP 的 `frame-ancestors`；備援用 `X-Frame-Options: DENY`。
- **`X-Content-Type-Options: nosniff`**：阻止瀏覽器猜測內容類型，並正確設定 `Content-Type`。
- **`Referrer-Policy: strict-origin-when-cross-origin`**：明確設定，不依賴瀏覽器預設。
- **`Strict-Transport-Security`**：強制 HTTPS；`preload` 難以撤銷，需先看清楚規則。
- **`Content-Security-Policy`**：減緩 XSS，但設定複雜，要參考專門的備忘單。
- **`Cache-Control`**：敏感回應用 `no-store`；`no-cache` 並非「不快取」。
- **CORS 標頭**：`Access-Control-Allow-Origin` 設明確來源，不使用 `*`；帶憑證時要精確比對並加 `Vary: Origin`。
- **跨來源隔離**：COOP（`same-origin`）、COEP、CORP 防範 Spectre 類攻擊。
- **`Permissions-Policy`**：關閉不需要的瀏覽器功能（相機、麥克風、定位）。
- **移除洩漏資訊的標頭**：`Server`、`X-Powered-By`、`X-AspNet-Version`。
- **不要再用**：`X-XSS-Protection`（設為 0 或不設）、`Expect-CT`、`Public-Key-Pins`。

## 實際例子

情境：網站沒有設定防嵌入標頭，攻擊者做了一個誘餌頁面，把你的轉帳頁用透明 iframe 蓋在「領獎」按鈕上。使用者以為點了領獎，其實點到轉帳確認。

```http
# ✅ 一組常見的基本設定
Content-Security-Policy: frame-ancestors 'none'
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Strict-Transport-Security: max-age=63072000; includeSubDomains
Permissions-Policy: geolocation=(), camera=(), microphone=()
```

使用 Nginx 時要注意：在 `location` 區塊中只要加了任何 `add_header`，外層 `server` 區塊設定的安全標頭就會被悄悄丟掉，需要重複設定或用 `include` 共用。

## 自我檢查清單

- [ ] 是否設定了 `X-Content-Type-Options: nosniff` 並正確設定 `Content-Type`？
- [ ] 是否用 CSP `frame-ancestors` 或 `X-Frame-Options` 防止被嵌入？
- [ ] 是否設定 HSTS，並在加 `preload` 前確認過規則？
- [ ] 敏感頁面是否使用 `Cache-Control: no-store`？
- [ ] CORS 是否沒有對需憑證的請求使用 `*`，且有 `Vary: Origin`？
- [ ] 是否已移除 `Server`、`X-Powered-By` 等版本資訊標頭？
- [ ] 不再使用 `X-XSS-Protection`、`Expect-CT`、HPKP？
- [ ] 同一個標頭是否只在一層設定，避免與上游應用重複或衝突？

## 常見誤解

- **誤解**：`Cache-Control: no-cache` 代表不會被快取。
  **事實**：它允許快取，只是每次重複使用前要向伺服器重新驗證；要禁止儲存應用 `no-store`。
- **誤解**：隱藏 `Server` 標頭，攻擊者就不知道我用什麼技術。
  **事實**：原文提醒攻擊者仍有其他指紋辨識方式，這只是減少一個洩漏點。
- **誤解**：`X-XSS-Protection` 開著比較安全。
  **事實**：它在某些情況下反而會製造 XSS 漏洞，建議設為 0 或不設，改用 CSP。

## 延伸閱讀

- [內容安全政策（CSP）](Content_Security_Policy_Cheat_Sheet.md)
- [HTTP 嚴格傳輸安全（HSTS）](HTTP_Strict_Transport_Security_Cheat_Sheet.md)
- [點擊劫持防禦](Clickjacking_Defense_Cheat_Sheet.md)
- [CORS 安全](CORS_Security_Cheat_Sheet.md)
- [工作階段管理](Session_Management_Cheat_Sheet.md)
