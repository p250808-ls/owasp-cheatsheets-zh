---
title_zh: DOM 型 XSS 防護
category: web-frontend
level: 進階
summary: 防止前端 JavaScript 把不可信資料寫進 DOM，變成可執行的程式碼。
---

## 一句話重點

前端程式一律把不可信資料當純文字寫入，避開會解析成程式碼的 API。

## 白話解釋

一般的 XSS 是伺服器把惡意內容塞進回應；DOM 型 XSS 則是瀏覽器裡你自己寫的 JavaScript 出了問題：它讀了網址、`location.hash` 之類的資料，然後用 `innerHTML` 或 `document.write()` 寫回頁面。惡意內容從頭到尾可能根本沒經過伺服器。

比喻來說，伺服器版 XSS 像是餐廳把毒藥放進菜裡，DOM 版則是服務生在客人桌邊自己把一包不明粉末倒進湯裡。問題的關鍵是資料流向，而不是資料從哪來。

此外，瀏覽器對 HTML、HTML 屬性、URL、CSS、JavaScript 各有不同解析規則，在 JavaScript 裡還可以再次設定這些子情境，所以規則更複雜。原文說 DOM 型 XSS 因攻擊面大而且瀏覽器標準不一，特別難防。

## 核心觀念

- **最根本的解法是選對輸出方式（sink）**：用 `textContent`（或 `innerText`）而不是 `innerHTML`，就不需要編碼。
- **不要把不可信資料放進 `eval()`**：原文說 99% 都是糟糕的寫法，直接別做，而不是嘗試淨化。
- **避免 HTML 渲染方法**：`innerHTML`、`outerHTML`、`document.write()`、`document.writeln()`；若必須使用，先 HTML 編碼再 JavaScript 編碼。
- **不執行程式碼的 HTML 屬性**：用 `setAttribute` 設定時只需 JavaScript 編碼；用 HTML 屬性編碼會造成雙重編碼而顯示錯亂。
- **事件處理與程式碼情境最危險**：JavaScript 編碼在這裡擋不住攻擊（編碼後的字串照樣執行）；`setAttribute("onclick", ...)`、`setTimeout`、`setInterval`、`Function` 都會把字串當程式碼；應指派受信任的函式。
- **CSS 與 URL 子情境**：放進 CSS `url()` 的資料要 URL 編碼；放進 URL 屬性的相對路徑要 URL 編碼；完整 URL（含 `javascript:`）若被整個編碼會讓連結失效，所以要另外驗證協定。
- **用安全 API 建立介面**：`createElement`、`setAttribute`（僅限安全屬性）、`appendChild`；`onclick`、`onblur` 這類屬性屬於危險。
- **不可信資料只放在運算式右邊**：例如 `window[userInput] = ...` 讓攻擊者能改寫 window 屬性；用 `object[x]` 存取時要加一層間接對應。
- **HTML 淨化與腳本執行要分開**：需要使用者 HTML 時用 DOMPurify；淨化器不是執行腳本的沙盒。
- **不要用 `eval()` 解析 JSON**：用 `JSON.parse()`；`JSON.stringify()` 不是輸出編碼，嵌入 HTML 時需另外保護。
- **選擇編碼函式庫要小心**：有些只做拒絕清單、漏掉 `<`、`>`；原文提到 OWASP Java Encoder 與 ESAPI。

## 實際例子

**情境：顯示目前網址**

```html
<!-- ❌ 不安全 -->
<script>
document.getElementById("contentholder").innerHTML = document.baseURI;
</script>

<!-- ✅ 安全：當作文字 -->
<script>
document.getElementById("contentholder").textContent = document.baseURI;
</script>
```

**情境：location.hash 直接寫入頁面**

```html
<script>
var x = location.hash.split("#")[1];
document.write(x);   // ❌ 網址 #<img src=x onerror=...> 會被執行
</script>
```

原文用這個例子示範變體分析（variant analysis）：可用靜態分析工具（如 Semgrep 規則）找出類似寫法。

## 自我檢查清單

- [ ] 是否搜尋過 `innerHTML`、`outerHTML`、`document.write()`，並改用 `textContent`？
- [ ] 是否沒有任何不可信資料進入 `eval()`、`setTimeout(字串)`、`setInterval(字串)`、`Function()`？
- [ ] 事件處理是否用 `addEventListener` 或指派函式，而不是字串屬性？
- [ ] `setAttribute` 是否只用在安全屬性，且屬性名稱固定？
- [ ] 讀取 `location`、`document.referrer`、`postMessage` 等來源的資料是否都視為不可信？
- [ ] 需要 HTML 時是否用 DOMPurify，且淨化後不再修改？
- [ ] JSON 是否用 `JSON.parse()` 解析？
- [ ] 是否用靜態分析工具掃描危險的 source 到 sink 流程？

## 常見誤解

- **誤解**：HTML 編碼可以一律解決 XSS。
  **事實**：JavaScript 情境與 XHTML 頁面中，HTML 編碼的資料仍可能執行；從 DOM 元素的 `value` 讀回時編碼也會被還原。
- **誤解**：JavaScript 編碼過的字串就不會被執行。
  **事實**：JavaScript 編碼過的 `\u0061\u006c...` 仍會被當成程式碼執行，所以在程式碼情境中它不是防禦。
- **誤解**：`innerText` 一定安全。
  **事實**：套用在 `script` 元素時仍會執行程式碼。

## 延伸閱讀

- [跨站腳本防護](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [DOM Clobbering 防護](DOM_Clobbering_Prevention_Cheat_Sheet.md)
- [內容安全政策](Content_Security_Policy_Cheat_Sheet.md)
- [XSS 過濾器繞過](XSS_Filter_Evasion_Cheat_Sheet.md)
