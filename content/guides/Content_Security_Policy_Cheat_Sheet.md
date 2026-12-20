---
title_zh: 內容安全政策（CSP）
category: web-frontend
level: 中級
summary: 用 CSP 標頭限制網頁能載入與執行什麼，讓 XSS 更難得逞。
---

## 一句話重點

CSP 是 XSS 的第二道防線，建議用 nonce 或 hash 的嚴格政策。

## 白話解釋

想像你的網頁是一間餐廳，CSP 就是門口的「訪客名單」：廚房（瀏覽器）只接受名單上的食材（腳本、圖片、樣式）。就算壞人偷偷塞了一包毒藥（注入的惡意腳本），只要它不在名單上，廚房就拒收。

網站透過 `Content-Security-Policy` 這個 HTTP 標頭告訴瀏覽器規則：不能執行行內腳本、不能從任意網站載入腳本、不能用 `eval`、表單只能送到哪裡、誰可以把你的頁面嵌進框架。這樣即使網站有 XSS 漏洞，攻擊者也更難利用。

但 CSP 不會讓漏洞消失，它只是縱深防禦。原文明確說：不能把 CSP 當作唯一的 XSS 防禦，仍須做好輸出編碼等基本功。

## 核心觀念

- **多層防護**：CSP 可限制行內腳本、遠端腳本、`eval`、表單提交目標與 `object` 標籤，並透過 `frame-ancestors` 防止框架攻擊（取代 `X-Frame-Options`）。
- **優先用 HTTP 標頭**：支援完整功能，且要在所有回應送出；`<meta>` 標籤做不到框架保護、sandbox 與違規回報。不要用已過時的 `X-Content-Security-Policy`、`X-WebKit-CSP`。
- **先用 Report-Only 試跑**：`Content-Security-Policy-Report-Only` 只回報不阻擋，可先觀察再正式啟用。
- **嚴格 CSP 優於白名單**：白名單式容易被繞過；建議用 nonce 或 hash，並可搭配 `strict-dynamic`。
- **Nonce**：每個回應產生唯一隨機值，加在標頭與 `<script nonce>`；要用真正的範本引擎，不要用中介層把所有 script 標籤都加上 nonce，否則攻擊者注入的腳本也會被加上。
- **Hash**：對特定行內腳本內容計算雜湊，內容有任何改變（連空白）雜湊就不同。
- **常用指令**：`script-src`、`object-src 'none'`、`base-uri 'none'`、`default-src`、`form-action`、`frame-ancestors`、`connect-src`、`img-src` 等；太細又太寬鬆的非嚴格政策容易被繞過。
- **回報**：以 `report-to`（新）為主，可同時保留 `report-uri`（已棄用）相容舊瀏覽器。
- **重構行內程式碼**：行內 `<script>` 與 `onclick` 等事件處理屬性會被擋，要搬到外部檔案並用 `addEventListener`。
- **其他**：`upgrade-insecure-requests` 協助 HTTP 遷移 HTTPS；`prefetch-src`、`plugin-types` 已被移除，不要依賴。

## 實際例子

**情境：嚴格 CSP（nonce 版）**

```text
Content-Security-Policy:
  script-src 'nonce-{RANDOM}' 'strict-dynamic';
  object-src 'none';
  base-uri 'none';
```

```html
<script nonce="每次回應產生的隨機值">...</script>
```

攻擊者注入的 `<script>` 沒有正確的 nonce，瀏覽器會拒絕執行。

**情境：搬走行內事件處理**

```html
<!-- ❌ 會被 CSP 阻擋 -->
<button id="b1" onclick="doSomething()">

<!-- ✅ 改用 addEventListener -->
<script src="app.js"></script>
<!-- app.js: document.getElementById("b1").addEventListener("click", doSomething); -->
```

如果無法做到嚴格政策，原文也給了基本版本：`default-src 'self'; frame-ancestors 'self'; form-action 'self';`。

## 自我檢查清單

- [ ] 是否以 HTTP 回應標頭送出 CSP，並涵蓋所有回應而不只首頁？
- [ ] 是否先用 Report-Only 觀察違規再啟用阻擋？
- [ ] 是否使用 nonce 或 hash 的嚴格政策，而不是長長的網域白名單？
- [ ] nonce 是否每個回應都重新產生，且由範本引擎輸出？
- [ ] 是否設定 `object-src 'none'` 與 `base-uri 'none'`？
- [ ] 是否避免 `unsafe-inline`、`unsafe-eval`？
- [ ] 是否用 `frame-ancestors`、`form-action` 限制框架與表單目標？
- [ ] 是否仍然落實輸出編碼等 XSS 預防措施，而不是只靠 CSP？

## 常見誤解

- **誤解**：有了 CSP 就不用擔心 XSS。
  **事實**：CSP 不會消除漏洞，只是讓利用更困難；仍須遵循 XSS 預防的開發實務。
- **誤解**：把允許的網域一個個列入白名單就最安全。
  **事實**：原文指出現行最佳做法是嚴格 CSP，白名單更容易被繞過。
- **誤解**：沒辦法改標頭時，用 meta 標籤功能都一樣。
  **事實**：meta 版本仍能做大部分 XSS 防護，但不支援框架保護、sandbox 與違規回報端點。

## 延伸閱讀

- [跨站腳本防護](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [DOM 型 XSS 防護](DOM_based_XSS_Prevention_Cheat_Sheet.md)
- [點擊劫持防禦](Clickjacking_Defense_Cheat_Sheet.md)
- [HTTP 標頭](HTTP_Headers_Cheat_Sheet.md)
- [第三方 JavaScript 管理](Third_Party_Javascript_Management_Cheat_Sheet.md)
