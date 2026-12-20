# 跨站腳本攻擊（XSS）防護 Cheat Sheet

## 簡介

本 Cheat Sheet 協助開發者預防 XSS 漏洞。

跨站腳本攻擊（Cross-Site Scripting，XSS）這個名稱其實並不貼切。這個詞最初源自攻擊的早期版本，當時主要著重於跨站竊取資料。此後，這個詞的範圍擴大到幾乎包含任何內容的注入。XSS 攻擊很嚴重，可能導致帳號被冒充、使用者行為被觀察、外部內容被載入、敏感資料被竊取等等。

**本 Cheat Sheet 包含預防或限制 XSS 影響的技術。由於沒有任何單一技術能解決 XSS，必須使用正確組合的防禦技術才能預防 XSS。**

## 框架安全

幸運的是，以現代網頁框架建置的應用程式，XSS 錯誤比較少，因為這些框架會引導開發者採用良好的安全做法，並透過範本、自動跳脫等方式協助減輕 XSS。然而，開發者需要知道，如果以不安全的方式使用框架，仍可能出現問題，例如：

- 框架用來直接操作 DOM 的_逃生出口（escape hatches）_
- React 的 `dangerouslySetInnerHTML`，但沒有清理（sanitize）HTML
- 未驗證的 URL 值：[React 19 會封鎖 `src` 與 `href` 中的 `javascript:` URL](https://react.dev/blog/2024/04/25/react-19-upgrade-guide#other-breaking-changes)，但這無法取代應用程式專屬的 [URL 驗證](#xss-prevention-rules-summary)
- Angular 的 `bypassSecurityTrustAs*` 函式
- Lit 的 `unsafeHTML` 函式
- Polymer 的 `inner-h-t-m-l` 屬性與 `htmlLiteral` 函式
- 範本注入（Template injection）
- 過時的框架外掛或元件
- 以及更多

使用現代網頁框架時，你需要知道你的框架如何預防 XSS，以及它在哪裡有缺口。有時你需要做一些超出框架所提供保護範圍的事，這意味著輸出編碼（Output Encoding）與 HTML 清理（HTML Sanitization）可能至關重要。OWASP 將會製作針對 React、Vue 與 Angular 的框架專屬 Cheat Sheet。

## XSS 防禦理念

XSS 發生在應用程式把不受信任的資料放進頁面，而讓瀏覽器把它當作程式碼處理時。例如，使用者的留言本應以純文字顯示，卻反而以 JavaScript 執行，或加入了攻擊者控制的 HTML。不受信任的資料是指任何不是你的應用程式自己建立的東西，例如表單輸入、URL 參數、使用者儲存的資料，以及來自其他服務的回應。

要預防 XSS，每個把不受信任的資料加入頁面的地方都需要保護。重點在於涵蓋範圍：一個保護了 99 個地方卻漏掉 1 個的應用程式，仍然有漏洞。許多框架預設會跳脫它們所算繪的每個值，不論該值是否受信任。我們建議採用這種做法，因為它不依賴於正確判斷哪些資料是不受信任的。

適當的保護取決於資料如何被使用。優先使用把資料當作文字處理的安全 API。把資料插入會解譯語法的情境時，請使用適合該情境的輸出編碼。當應用程式需要接受使用者撰寫的 HTML 時，請使用持續維護的 HTML 清理器（sanitizer）。輸入驗證可以強制執行預期的格式，但它無法取代這些保護。框架的安全功能有助於預防 XSS，但不安全的 API 與框架繞過手法可能讓漏洞重新出現。

## 輸出編碼

當你需要安全地顯示使用者輸入的資料原樣時，建議使用輸出編碼。變數不應被當作程式碼解譯，而應被當作文字。本節涵蓋每一種輸出編碼的形式、使用的地方，以及何時根本不應該使用動態變數。

首先，當你想要把資料以使用者輸入的原樣顯示時，請從你的框架預設的輸出編碼保護開始。大多數框架都內建了自動編碼與跳脫函式。

如果你沒有使用框架，或需要彌補框架的缺口，那麼你應該使用輸出編碼函式庫。使用者介面中使用的每個變數，都應該傳過輸出編碼函式。附錄中包含了輸出編碼函式庫的清單。

之所以有許多不同的輸出編碼方法，是因為瀏覽器剖析 HTML、JS、URL 與 CSS 的方式各不相同。使用錯誤的編碼方法可能引入弱點，或損害應用程式的功能。

### 「HTML 情境」的輸出編碼

「HTML 情境」指的是把變數插入兩個基本 HTML 標籤之間，例如 `<div>` 或 `<b>`。例如：

```HTML
<div> $varUnsafe </div>
```

攻擊者可能修改被算繪為 `$varUnsafe` 的資料。這可能導致攻擊被加入網頁。例如：

```HTML
<div> <script>alert`1`</script> </div> // Example Attack
```

為了把變數安全地加入網頁範本中的 HTML 情境，請對該變數使用 HTML 實體編碼（HTML entity encoding）。

以下是某些特定字元的編碼值範例：

```HTML
&    &amp;
<    &lt;
>    &gt;
"    &quot;
'    &#x27;
```

使用 JavaScript 顯示文字時，請把它指派給一般元素（例如 `<div>`）的 [`textContent` 屬性](https://developer.mozilla.org/en-US/docs/Web/API/Node/textContent)。這會建立文字節點而不剖析 HTML；它並不會對值進行 HTML 編碼。請傳入原始文字，不要預先編碼。不要把它用於不受信任的 script 或 style 內容；[`HTMLScriptElement.textContent`](https://developer.mozilla.org/en-US/docs/Web/API/HTMLScriptElement/textContent) 會設定可執行的程式碼。

### 「HTML 屬性情境」的輸出編碼

對插入一般文字屬性（例如 `title` 或 `value`）的資料，使用 HTML 屬性編碼。讓元素與屬性名稱保持固定。包含 URL、CSS、HTML 或 JavaScript 的屬性，需要針對這些額外情境的控制措施。

下方的預留位置代表已針對有引號的 HTML 屬性編碼過的資料：

```html
<input value="ENCODED DATA">
```

**務必以雙引號（`"`）或單引號（`'`）包住屬性值。** 使用你的框架或函式庫的屬性編碼器，來保護外圍的引號與其他 HTML 語法。空格不會結束有引號的值，因此編碼每個空格或每個非英數字元是不必要的。[HTML 剖析規則](https://html.spec.whatwg.org/multipage/parsing.html#attribute-value-(double-quoted)-state)區分了有引號的值與沒有引號的值，在後者中，空白字元會結束該值。

單靠 HTML 屬性編碼，並不能保護事件處理屬性（event-handler attribute）中的 JavaScript：HTML 剖析器會在 JavaScript 被解譯之前，先解碼字元參照。把更多字元編碼成 HTML 實體，並不會消除第二層情境。優先使用 `addEventListener()` 搭配受信任的處理函式，並把使用者的值當作資料傳遞。對於無法避免的舊有範本，請針對有引號的 HTML 屬性內、有引號的 JavaScript 字串中的資料，遵循該函式庫[有文件記載的 HTML 內 JavaScript 情境](https://github.com/OWASP/owasp-java-encoder/blob/main/docs/contexts.md#encode-for-the-parser-that-receives-the-value)；編碼器無法讓不受信任的處理程式碼變得安全。

從 JavaScript 更新既有元素時，`element.setAttribute("title", value)` 會直接指派該值；它不會對其進行 HTML 編碼。不要對這個一般文字屬性預先編碼執行階段的值。讓屬性名稱保持固定且安全：[事件處理屬性與 `srcdoc` 可以把它們的值解譯為程式碼或 HTML](https://developer.mozilla.org/en-US/docs/Web/API/Element/setAttribute#security_considerations)。

### 「JavaScript 情境」的輸出編碼

當伺服器範本把字串資料插入內嵌腳本時，請使用同時針對 JavaScript 字串與外圍 HTML script 都有文件記載的編碼器。下方的預留位置代表已針對該位置編碼過的資料；引號由範本提供：

```html
<script>const message = "ENCODED DATA";</script>
```

不要插入不受信任的程式碼、識別字或運算式。請使用持續維護的編碼器，並遵循它的情境約定，而不是手動跳脫引號，或套用通用的 `\xHH` 規則。[OWASP Java Encoder 情境指南](https://github.com/OWASP/owasp-java-encoder/blob/main/docs/contexts.md#encode-for-the-parser-that-receives-the-value)區分了 script 區塊、有引號的事件處理字串與獨立的 JavaScript。對一般範本字面值（template literal）的支援取決於函式庫與版本；這並不表示支援帶標籤的範本（tagged template）或 `${...}` 運算式本體。

這些編碼器保護的是字串的放置，而不是後續的使用：把產生的值傳給 `eval()` 或另一個會解譯程式碼的 sink，仍然是不安全的。

對於 JSON，請確認 `Content-Type` 標頭是 `application/json` 而不是 `text/html`，以防止 XSS。

### 「CSS 情境」的輸出編碼

「CSS 情境」指的是插入 CSS 的資料，例如內嵌樣式或樣式表。不要把不受信任的資料直接插入 CSS 原始碼，包括選擇器、屬性名稱或宣告區塊。把資料放在 CSS 屬性值裡，本身並不會讓任意輸入變得安全，因為輸入可能改變預期的 CSS 語法。

```HTML
<style> selector { property : $varUnsafe; } </style>
<style> selector { property : "$varUnsafe"; } </style>
<span style="property : $varUnsafe">Oh no</span>
```

需要動態樣式時，請使用 CSSOM API，例如 [`element.style.setProperty()`](https://developer.mozilla.org/en-US/docs/Web/API/CSSStyleDeclaration/setProperty)，搭配固定的屬性名稱，以及受限於該屬性專屬允許清單的值。該 API 會設定 CSS 屬性值，但不會驗證該值是否適合你的應用程式的安全需求。可以載入資源的屬性（例如 `background-image`），需要另外針對你的應用程式所允許的 scheme 與目的地進行 URL 驗證。

### 「URL 情境」的輸出編碼

「URL 情境」指的是放在 URL 中的變數。最常見的情況是，開發者在 URL 基底後面加上參數或 URL 片段，然後顯示它或用於某些操作。在這些情境中使用 URL 編碼。

```HTML
<a href="http://www.owasp.org?test=$varUnsafe">link</a >
```

以 `%HH` 編碼格式編碼所有字元。確保任何屬性都完整加上引號，與 JS 和 CSS 相同。

#### 常見錯誤

在某些情況下，你會在不同的情境中使用 URL。最常見的是把它加入 `<a>` 標籤的 `href` 或 `src` 屬性。在這些情境中，你應該先進行 URL 編碼，再進行 HTML 屬性編碼。

```HTML
url = "https://site.com?data=" + urlencode(parameter)
<a href='attributeEncode(url)'>link</a>
```

使用 JavaScript 建構 URL 時，請使用 [`encodeURIComponent()`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/encodeURIComponent) 來編碼每個不受信任的查詢參數值。它編碼的是 URL 元件；並不會驗證完整的 URL。

[Base64url](https://www.rfc-editor.org/rfc/rfc4648.html#section-5) 使用對 URL 安全的字母表來表示位元組。像 [JSON Web Token（JWT）](JSON_Web_Token_Cheat_Sheet.md)這類協定使用的是 `encodeURIComponent()` 不會更動的[無填充形式](https://www.rfc-editor.org/rfc/rfc7515.html#section-2)。只有在接收方預期使用 base64url 時才使用它。解碼之後，請套用目的地情境所需的輸出編碼或清理。

### 危險的情境

輸出編碼並不完美。它不一定能防止 XSS。這些位置被稱為**危險情境（dangerous contexts）**。危險情境包括：

```HTML
<script>Directly in a script</script>
<!-- Inside an HTML comment -->
<style>Directly in CSS</style>
<div ToDefineAnAttribute=test />
<ToDefineATag href="/test" />
```

其他需要小心的地方包括：

- 回呼函式（Callback functions）
- 在程式碼中處理 URL 的地方，例如這個 CSS { background-url : “javascript:alert(xss)”; }
- 不受信任的 JavaScript 事件處理程式碼（例如整個 `onclick` 的值）。優先使用以 `addEventListener()` 註冊的受信任函式；關於舊有的字串插值，請參閱 HTML 屬性情境一節。
- 不安全的 JS 函式，例如 `eval()`、`setInterval()`、`setTimeout()`

不要把變數放進危險情境中，因為即使使用了輸出編碼，也無法完全防止 XSS 攻擊。

## HTML 清理

當使用者需要撰寫 HTML 時，開發者可能會讓使用者在所見即所得（WYSIWYG）編輯器中變更內容的樣式或結構。在這種情況下，輸出編碼會防止 XSS，但會破壞應用程式的預期功能。樣式將不會被算繪出來。在這些情況下，應該使用 HTML 清理（HTML Sanitization）。

HTML 清理會從變數中移除危險的 HTML，並回傳安全的 HTML 字串。OWASP 建議使用 [DOMPurify](https://github.com/cure53/DOMPurify) 進行 HTML 清理。

```js
let clean = DOMPurify.sanitize(dirty);
```

還有一些需要進一步考慮的事項：

- 如果你清理了內容，之後又修改它，你很容易就讓你的安全努力化為烏有。
- 如果你清理了內容，然後把它送給函式庫使用，請檢查它是否以某種方式更動了該字串。否則，同樣地，你的安全努力也會化為烏有。
- 你必須定期修補 DOMPurify 或你所使用的其他 HTML 清理函式庫。瀏覽器的功能會改變，而繞過手法也不斷被發現。

## 安全的接收點（Sink）

資安專業人員經常用來源（source）與匯點（sink）來談論問題。如果你汙染了一條河，它會往下游流到某處。電腦安全也是一樣。XSS 的 sink 是變數被放進你的網頁的地方。

值得慶幸的是，許多可以放置變數的 sink 是安全的。這是因為這些 sink 把變數當作文字，絕不會執行它。請嘗試重構你的程式碼，移除對 innerHTML 這類不安全 sink 的引用，改用 textContent 或 value。

```js
elem.textContent = dangerVariable;
elem.insertAdjacentText("beforeend", dangerVariable);
elem.className = dangerVariable;
elem.setAttribute(safeName, dangerVariable);
formfield.value = dangerVariable;
document.createTextNode(dangerVariable);
elem.innerHTML = DOMPurify.sanitize(dangerVar);
```

`document.createElement()` 不是文字 sink：它的引數用來選擇元素名稱。請對該名稱使用常數或允許清單；不要直接傳入不受信任的輸入。[`createElement()` 的文件](https://developer.mozilla.org/en-US/docs/Web/API/Document/createElement)描述了這個引數。

```js
const allowedTags = new Set(["p", "span"]);
const tagName = allowedTags.has(input) ? input : "span";
const element = document.createElement(tagName);
```

建立元素並不會把它的名稱當作標記（markup）執行，但所選的元素仍然具有瀏覽器定義的行為。
例如，動態建立的 `script` 元素，在之後的程式碼填入內容並插入時，可以執行（[HTML Standard](https://html.spec.whatwg.org/multipage/scripting.html#the-script-element)）。
請把後續的內容與屬性指派，視為各自獨立的安全決策。

要另外驗證屬性。允許某個標籤名稱，並不會讓之後的 DOM 操作變得安全。

[`insertAdjacentText()`](https://developer.mozilla.org/en-US/docs/Web/API/Element/insertAdjacentText) 需要一個位置與一個文字值。在範例中，`"beforeend"` 會在元素內部附加一個文字節點。請對一般元素使用文字 sink，而不是對 script 或 style 元素。

並不存在普遍安全的 HTML 屬性清單。安全性取決於元素、屬性、值，以及該值的使用方式。讓元素與屬性名稱保持固定，並套用上述針對各情境的保護措施。特別是，帶有 URL 的屬性需要 URL 驗證，而會解譯程式碼或 HTML 的屬性，則需要適合這些情境的保護。

## 其他控制措施

框架安全保護、輸出編碼與 HTML 清理，會為你的應用程式提供最佳的保護。OWASP 建議在所有情況下都使用這些。

除了上述之外，請考慮採用下列控制措施。

- Cookie 屬性（Cookie Attributes）- 這些會改變 JavaScript 與瀏覽器能如何與 cookie 互動。Cookie 屬性試圖限制 XSS 攻擊的影響，但並不會阻止惡意內容的執行，也無法處理漏洞的根本原因。
- 內容安全政策（Content Security Policy）- 一種防止內容被載入的允許清單。實作時很容易出錯，所以它不應該是你的主要防禦機制。請把 CSP 當作額外的一層防禦，並參閱[這裡的 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)。
- Trusted Types - 在受支援的情況下，使用 Content Security Policy 指令 `require-trusted-types-for 'script'` 強制執行 [Trusted Types](https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API)。這會讓涵蓋範圍內的 DOM XSS 注入 sink 拒絕純字串，並要求透過政策（policy）建立、具有適當型別的值。Trusted Types 本身並不會清理輸入：政策必須套用適當的驗證或清理，而過於寬鬆的政策可能破壞這項保護。考慮使用 `trusted-types` CSP 指令，限制可以建立的政策名稱。請查看 [MDN 的瀏覽器相容性資訊](https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API#browser_compatibility)，確認你的目標瀏覽器。polyfill 或 tinyfill 可以協助重複使用政策程式碼，但在不支援 Trusted Types 的瀏覽器中，並不能提供等效的原生 sink 層級強制執行。
- 網頁應用程式防火牆（Web Application Firewalls，WAF）- WAF 可以提供額外一層的防禦，但它們無法可靠地預防所有 XSS 攻擊，也無法修復有漏洞的應用程式程式碼。它們可能漏掉完全發生在瀏覽器內的 DOM 型 XSS。不要把 WAF 當作情境感知的輸出編碼、安全的 DOM API 或 HTML 清理的替代品。

### XSS 防護規則摘要

這些 HTML 片段示範如何在各種不同的情境中安全地算繪不受信任的資料。

資料類型：字串
情境：HTML 本文
程式碼： `<span>UNTRUSTED DATA </span>`
範例防禦：HTML 實體編碼（規則 \#1）

資料類型：字串
情境：安全的 HTML 屬性
程式碼： `<input type="text" name="fname" value="UNTRUSTED DATA ">`
範例防禦： 為值加上引號並使用 HTML 屬性編碼。讓屬性名稱保持固定並使用一般文字屬性；對 URL、CSS、HTML 或 JavaScript 的值，套用額外的控制措施。

資料類型：字串
情境：GET 參數
程式碼： `<a href="/site/search?value=UNTRUSTED DATA ">clickme</a>`
範例防禦：URL 編碼（規則 \#5）。

資料類型：字串
情境：SRC 或 HREF 屬性中的不受信任 URL
程式碼： `<a href="UNTRUSTED URL ">clickme</a> <iframe src="UNTRUSTED URL " />`
範例防禦： 正規化輸入、URL 驗證、安全 URL 驗證、只允許 http 與 HTTPS URL（避免使用 JavaScript 協定開啟新視窗）、屬性編碼器。

資料類型：字串
情境：CSS 值
程式碼： `HTML <div style="width: UNTRUSTED DATA ;">Selection</div>`
範例防禦： 嚴格的結構驗證（rule \#4）、CSS 十六進位編碼、良好的 CSS 功能設計。

資料類型：字串
情境：JavaScript 變數
程式碼： `<script>var currentValue='UNTRUSTED DATA ';</script> <script>someFunction('UNTRUSTED DATA ');</script>`
範例防禦： 只在有引號的字串內插入字串資料，並使用同時保護外圍 HTML script 情境的編碼器。不要只依賴引號跳脫。

資料類型：HTML
情境：HTML 本文
程式碼： `<div>UNTRUSTED HTML</div>`
範例防禦： HTML 驗證（JSoup、AntiSamy、HTML Sanitizer...）。

資料類型：字串
情境：DOM 型 XSS
程式碼： `<script>document.write("UNTRUSTED INPUT: " + document.location.hash );</script>`
範例防禦： [DOM based XSS Prevention Cheat Sheet](DOM_based_XSS_Prevention_Cheat_Sheet.md)

### 輸出編碼規則摘要

輸出編碼（就它與跨站腳本攻擊的關係而言）的目的，是把不受信任的輸入轉換成安全的形式，使輸入以**資料**的形式顯示給使用者，而不是在瀏覽器中以**程式碼**執行。下列圖表列出阻止跨站腳本攻擊所需的關鍵輸出編碼方法。

編碼類型：HTML 實體
編碼機制：將 `&` 轉為 `&amp;`、`<` 轉為 `&lt;`、`>` 轉為 `&gt;`、`"` 轉為 `&quot;`、`'` 轉為 `&#x27;`

編碼類型：HTML 屬性編碼
編碼機制： 對有引號的 HTML 文字屬性使用框架或函式庫的編碼器，並以 `"` 或 `'` 包住值。編碼每個空格或非英數字元是不必要的。這並不會驗證 URL，也不會編碼屬性中所含的 JavaScript、CSS 或 HTML。

編碼類型：URL 編碼
編碼機制： 使用標準的百分比編碼（percent encoding），如 [W3C 規範](http://www.w3.org/TR/html401/interact/forms.html#h-17.13.4.1)所指定，來編碼參數值。要小心，只編碼參數值，而不是整個 URL 或 URL 的路徑片段。

編碼類型：JavaScript 編碼
編碼機制： 對實際所處的外圍情境中的 JavaScript 字串資料，使用函式庫編碼器。它必須保護字串分隔符號，並在嵌入 HTML 時，保護外圍的 script 或屬性。請遵循函式庫所支援的情境；單靠十六進位或 Unicode 跳脫，無法取代該約定。

編碼類型：CSS 十六進位編碼
編碼機制： CSS 編碼支援 `\XX` 與 `\XXXXXX` 兩種格式。為確保正確編碼，請考慮這些選項：(a) 在 CSS 編碼之後加上一個空格（CSS 剖析器會忽略它），或 (b) 透過補零使用完整的六字元 CSS 編碼格式。例如，`A` 會變成 `\41`（短格式）或 `\000041`（完整格式）。英數字元（字母 A 到 Z、a 到 z，以及數字 0 到 9）保持不編碼。

## 常見反模式：應避免的無效做法

防禦 XSS 很困難。因此，有些人試圖尋找預防 XSS 的捷徑。

我們要檢視兩種常見的[反模式（anti-patterns）](https://en.wikipedia.org/wiki/Anti-pattern)，它們經常出現在古老的文章中，但在 Stack Overflow 等程式設計師論壇與其他開發者聚集處，關於 XSS 防禦的現代文章中，仍然經常被引為解決方案。

### 僅依賴 Content-Security-Policy（CSP）標頭

首先，讓我們說清楚，在正確使用的前提下，我們是 CSP 的強力支持者。在 XSS 防禦的情境中，CSP 在符合以下條件時效果最好：

- 作為縱深防禦技術使用。
- 針對每個應用程式個別客製化，而不是作為通用的企業解決方案全面部署。

我們反對的是對整個企業一體適用的 CSP 政策。這種做法的問題是：

#### 問題 1：假設各瀏覽器版本對 CSP 的支援程度相同

通常存在一個隱含的假設，認為所有客戶的瀏覽器都支援你的一體適用 CSP 政策所使用的所有 CSP 構造。此外，這個假設往往是在沒有明確測試 `User-Agent` 請求標頭、確認它確實是受支援的瀏覽器類型，並在不是時拒絕使用網站的情況下做出的。為什麼？因為大多數企業不想拒絕那些使用過時瀏覽器的客戶，這些瀏覽器不支援他們用來預防 XSS 所依賴的某些 CSP Level 2 或 Level 3 構造。（從統計上看，幾乎所有瀏覽器都支援 CSP Level 1 指令，因此除非你擔心爺爺拿出他的舊 Windows 98 筆電，使用某個古老版本的 Internet Explorer 存取你的網站，否則大概可以假設支援 CSP Level 1。）

#### 問題 2：支援舊有應用程式的困難

強制全企業通用的 CSP 回應標頭，勢必會破壞某些網頁應用程式，尤其是舊有的應用程式。這會導致業務單位抵制應用程式安全（AppSec）指引，並不可避免地讓 AppSec 核發豁免和／或安全例外，直到應用程式程式碼被修補為止。但這些安全例外會在你的 XSS 護甲上留下裂縫，即使裂縫是暫時的，仍可能影響你的業務，至少在聲譽上是如此。

### 依賴 HTTP 攔截器

我們觀察到的另一個常見反模式，是嘗試在某種攔截器（interceptor）中處理驗證和／或輸出編碼，例如通常實作 `org.springframework.web.servlet.HandlerInterceptor` 的 Spring Interceptor，或實作 `javax.servlet.Filter` 的 JavaEE servlet filter。雖然這對非常特定的應用程式可能成功（例如，如果你驗證所有曾被算繪的輸入請求都只是英數字資料），但它違反了 XSS 防禦的主要原則，也就是要盡可能在靠近資料被算繪的地方執行輸出編碼。一般而言，只會檢查 HTTP 請求的查詢與 POST 參數，但其他可能被算繪的東西，例如 cookie 資料這類 HTTP 請求標頭，則不會被檢查。我們看到的常見做法是，有人會呼叫 `ESAPI.validator().getValidSafeHTML()` 或 `ESAPI.encoder.canonicalize()`，然後根據結果重新導向到錯誤頁面，或呼叫類似 `ESAPI.encoder().encodeForHTML()` 的東西。除了這種做法經常漏掉請求標頭或 URI 中「額外路徑資訊」這類受汙染的輸入之外，它還完全忽略了輸出編碼完全不具情境性的事實。例如，servlet filter 怎麼知道某個輸入的查詢參數，將被算繪在 HTML 情境中（也就是 HTML 標籤之間），而不是 JavaScript 情境中，例如在 `<script>` 標籤內或用於 JavaScript 事件處理屬性？它不知道。而且因為 JavaScript 與 HTML 編碼不能互換，你仍然讓自己暴露在 XSS 攻擊之下。

除非你的過濾器或攔截器完全了解你的應用程式，特別是了解你的應用程式針對特定請求如何使用每個參數，否則它不可能在所有可能的邊緣情況下都成功。我們認為，使用這種做法，它永遠也做不到，因為提供那些額外必要的情境，是太過複雜的設計，而嘗試這麼做，幾乎必然會意外引入其他漏洞（可能是影響比 XSS 糟糕得多的漏洞）。

這種天真的做法通常至少有以下四個問題之一。

#### 問題 1：針對特定情境的編碼無法滿足所有 URI 路徑

一個問題是不當的編碼，仍可能在你的應用程式的某些 URI 路徑中允許可被利用的 XSS。例如，POST 的「lastname」表單參數，通常顯示在 HTML 標籤之間，所以 HTML 編碼就足夠了，但可能有一兩個邊緣情況，lastname 實際上被算繪為 JavaScript 區塊的一部分，在那裡 HTML 編碼不夠，因此容易受到 XSS 攻擊。

#### 問題 2：攔截器做法可能因不當或重複編碼而導致算繪錯誤

這種做法的第二個問題是，應用程式可能導致不正確或重複編碼。例如，假設在前一個例子中，開發者已經為 lastname 的 JavaScript 算繪做了適當的輸出編碼。但如果它也已經被 HTML 輸出編碼過，那麼在算繪時，像「O'Hara」這樣合法的姓氏，可能會被算繪成「O\&#39;Hara」。

雖然第二種情況嚴格來說不是資安問題，但如果發生得夠頻繁，可能導致業務單位抵制使用該過濾器，因此業務單位可能決定停用過濾器，或是指定對某些頁面或被過濾的參數設定例外的方式，而這反過來又會削弱它所提供的任何 XSS 防禦。

#### 問題 3：攔截器無法有效防禦 DOM 型 XSS

第三個問題是，它對 DOM 型 XSS 無效。要做到這一點，攔截器或過濾器必須掃描 HTTP 回應中所有的 JavaScript 內容，試圖找出受汙染的輸出，並判斷它是否容易受到 DOM 型 XSS 影響。這根本不切實際。

#### 問題 4：當回應中的資料來自應用程式之外時，攔截器無效

攔截器的最後一個問題是，它們通常不會注意到你的應用程式回應中，來自其他內部來源（例如內部的 REST 式網頁服務，甚至是內部資料庫）的資料。問題在於，除非你的應用程式_在取得資料的當下_就嚴格驗證該資料（這通常是你的應用程式唯一有足夠情境、能以允許清單方式進行嚴格資料驗證的時刻），否則該資料都應被視為受汙染的。但如果你試圖在攔截器（例如 Java servlet filter）的 HTTP 回應端，對所有受汙染的資料進行輸出編碼或嚴格資料驗證，那麼此時，你的應用程式的攔截器將不知道，來自你所使用的那些 REST 網頁服務或其他資料庫的資料中，是否存在受汙染的資料。在回應端攔截器試圖提供 XSS 防禦時，通常使用的做法是只把相符的「輸入參數」視為受汙染，並對它們進行輸出編碼或 HTML 清理，其他一切都被視為安全。但有時並非如此？雖然人們經常假設所有內部網頁服務與所有內部資料庫都可以被「信任」並原樣使用，但除非你已把它納入對應用程式的深入威脅建模，否則這是非常糟糕的假設。

例如，假設你正在開發一個應用程式，向客戶顯示其詳細的月帳單。假設你的應用程式正在查詢一個外部的（意即不屬於你特定應用程式的）內部資料庫，或你的應用程式用來取得使用者全名、地址等的 REST 網頁服務。但該資料來自另一個你假設是「受信任」的應用程式，而它在各個與客戶地址相關的欄位上，其實有未被回報的持久性 XSS 漏洞。此外，假設你公司的客服人員可以檢視客戶的詳細帳單，以便在客戶對帳單有疑問時提供協助。於是，一位心懷不軌的客戶決定在地址欄位植入 XSS 炸彈，然後打電話給客服尋求帳單方面的協助。一旦這種情節上演，試圖預防 XSS 的攔截器將完全漏掉它，結果會比只是彈出警示框顯示「1」、「XSS」或「pwn'd」嚴重得多。

### 摘要

最後再提一點：如果部署攔截器／過濾器作為 XSS 防禦，是對付 XSS 攻擊的有效做法，你不覺得它早就被納入所有商用網頁應用程式防火牆（WAF），並成為 OWASP 在本 Cheat Sheet 中建議的做法了嗎？

## 相關文章

請參閱 [XSS Filter Evasion Cheat Sheet](XSS_Filter_Evasion_Cheat_Sheet.md)，其中的範例說明了為什麼單靠過濾是不夠的。

## 參考資料

- [OWASP Java Encoder: Output Contexts and Boundaries](https://github.com/OWASP/owasp-java-encoder/blob/main/docs/contexts.md#encode-for-the-parser-that-receives-the-value)
- [DOMPurify Documentation](https://github.com/cure53/DOMPurify)
- [CSSStyleDeclaration: setProperty() method](https://developer.mozilla.org/en-US/docs/Web/API/CSSStyleDeclaration/setProperty)
- [Trusted Types API](https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API)
