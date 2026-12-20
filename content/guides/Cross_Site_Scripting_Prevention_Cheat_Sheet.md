---
title_zh: 跨站腳本（XSS）防護
category: web-frontend
level: 中級
summary: 防止不可信的資料被瀏覽器當成程式執行，核心是依情境做輸出編碼。
---

## 一句話重點

把不可信資料當文字輸出，依所在情境編碼，必要時再做 HTML 淨化。

## 白話解釋

想像留言板：有人留言寫的不是「你好」，而是一段會自動執行的程式。如果網站把它原封不動放進頁面，其他使用者的瀏覽器就會把它當成網站自己的程式執行。這就是跨站腳本（Cross-Site Scripting，XSS）。後果包括冒充帳號、觀察使用者行為、載入外部內容、偷走敏感資料等。

「不可信資料」指不是你的應用程式自己產生的資料，包括表單輸入、網址參數、使用者存下來的資料，甚至其他服務的回應。防禦重點在「覆蓋率」：保護了 99 處卻漏了 1 處，仍然有漏洞。所以原文推薦預設就對所有輸出做跳脫的做法，不要靠人判斷哪些資料可信。

原文強調，沒有任何單一技術能解決 XSS，必須組合：框架保護、輸出編碼、HTML 淨化，再加上 CSP、Trusted Types 等額外控制。

## 核心觀念

- **善用現代框架，但別走後門**：React 的 `dangerouslySetInnerHTML`、Angular 的 `bypassSecurityTrustAs*`、Lit 的 `unsafeHTML` 等「逃生口」會重新引入風險。
- **輸出編碼要看情境**：HTML 本文、HTML 屬性、JavaScript、CSS、URL 的編碼方式都不同，用錯反而有漏洞。
- **HTML 本文**：把 `& < > " '` 轉成 HTML 實體；用 JavaScript 顯示文字時用 `textContent`。
- **HTML 屬性**：永遠用引號包住屬性值並使用屬性編碼；事件處理屬性（如 `onclick`）改用 `addEventListener`。
- **URL 情境**：參數值用 `encodeURIComponent()`；放進 `href`／`src` 的 URL 還要做驗證，只允許 http 與 https。
- **CSS 與 JavaScript 情境**：不要把不可信資料直接插進 CSS 原始碼；JavaScript 字串要用有維護的編碼函式庫，且編碼後也不能再丟給 `eval()`。
- **避開危險情境**：不要把變數放進 `<script>` 本體、HTML 註解、`<style>`、標籤或屬性名稱，以及 `eval()`、`setTimeout()` 字串等。
- **使用者需要編輯 HTML 時才淨化**：用 DOMPurify 之類，淨化後不要再修改，並定期更新函式庫。
- **優先用安全的 sink**：用 `textContent`、`value` 取代 `innerHTML`。
- **額外控制**：Cookie 屬性、CSP、Trusted Types（`require-trusted-types-for 'script'`）、WAF 只是補充，不能取代前述做法。
- **避免捷徑**：只靠 CSP、或用 HTTP 攔截器／過濾器統一處理輸入輸出，都因缺乏情境資訊而不可靠。

## 實際例子

**情境：留言顯示**

```js
// ❌ 不安全：把使用者輸入當 HTML 解析
elem.innerHTML = userComment;

// ✅ 安全：當作純文字
elem.textContent = userComment;
```

**情境：使用者要求能貼格式化文字**

編碼會讓粗體、清單等格式全部失效，這時才用淨化器：

```js
let clean = DOMPurify.sanitize(dirty);
elem.innerHTML = clean; // 淨化後不要再修改
```

**情境：把 URL 放進連結**

先對參數做 URL 編碼，再做 HTML 屬性編碼；若整個 URL 由使用者提供，要檢查協定只允許 http／https，避免 `javascript:`。

## 自我檢查清單

- [ ] 框架預設的自動跳脫是否保持開啟？
- [ ] 是否搜尋並審查所有 `innerHTML`、`dangerouslySetInnerHTML`、`bypassSecurityTrust*` 等用法？
- [ ] 每個輸出位置是否使用符合該情境的編碼（HTML、屬性、JS、URL、CSS）？
- [ ] 使用者提供的 URL 是否只允許 http／https？
- [ ] 是否避免在 `<script>`、事件處理屬性、`eval()` 中放入不可信資料？
- [ ] 需要 HTML 的地方是否使用 DOMPurify 等淨化器，並保持更新？
- [ ] 是否有 CSP 與 Trusted Types 作為額外防線？
- [ ] 是否沒有把攔截器、過濾器或 WAF 當成唯一防線？

## 常見誤解

- **誤解**：在輸入時過濾掉危險字元就夠了。
  **事實**：同一筆資料會出現在不同情境，需要在輸出的地方依情境編碼；輸入驗證不能取代它。
- **誤解**：有了 CSP 就不會有 XSS。
  **事實**：原文說 CSP 容易寫錯，只能是額外防線，不應是主要防禦。
- **誤解**：內部資料庫或內部服務回來的資料一定可信。
  **事實**：原文指出那可能是別的系統中的持久型 XSS，攔截器看不見，輸出時仍要編碼。

## 延伸閱讀

- [DOM 型 XSS 防護](DOM_based_XSS_Prevention_Cheat_Sheet.md)
- [內容安全政策](Content_Security_Policy_Cheat_Sheet.md)
- [XSS 過濾器繞過](XSS_Filter_Evasion_Cheat_Sheet.md)
- [輸入驗證](Input_Validation_Cheat_Sheet.md)
- [DOM Clobbering 防護](DOM_Clobbering_Prevention_Cheat_Sheet.md)
