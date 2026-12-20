# 基於 DOM 的 XSS 防範 Cheat Sheet

## 簡介

常被討論、且彼此重疊的 [XSS（跨站腳本攻擊，Cross-Site Scripting）](https://owasp.org/www-community/attacks/xss/)類別包括：

- [反射型或儲存型（Reflected or Stored）](https://owasp.org/www-community/attacks/xss/#stored-and-reflected-xss-attacks)
- [DOM 型 XSS（DOM Based XSS）](https://owasp.org/www-community/attacks/DOM_Based_XSS)。

[XSS Prevention Cheatsheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md) 對反射型與儲存型 XSS 的處理非常出色。本 Cheat Sheet 處理 DOM（文件物件模型，Document Object Model）型 XSS，是 [XSS Prevention Cheatsheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md) 的延伸（並假設讀者已理解該文件）。

儲存型與反射型描述的是攻擊酬載如何抵達受害者；伺服器端與用戶端則描述不受信任的資料是在何處被不安全地處理。[儲存型與反射型 XSS 都可能發生在用戶端或伺服器端](https://community.owasp.org/Types_of_Cross-Site_Scripting#types-of-cross-site-scripting)，包括儲存型與反射型的 DOM 型 XSS。

對於伺服器端 XSS，伺服器將不受信任的資料插入回應中，卻沒有針對其輸出情境將其處理安全。DOM 型 XSS 則源自於不安全的用戶端處理。無論是哪一種，被注入的腳本都會在瀏覽器中執行；請針對實際的資料流與輸出情境選擇控制措施。

當瀏覽器算繪 HTML 以及任何其他相關內容（如 CSS 或 JavaScript）時，它會為不同種類的輸入辨識出不同的算繪情境，並對每種情境遵循不同的規則。算繪情境與 HTML 標籤及其屬性的解析相關。

- 算繪情境的 HTML 解析器決定資料如何在頁面上呈現與排版，並可進一步細分為 HTML、HTML 屬性、URL 與 CSS 這幾種標準情境。
- 執行情境的 JavaScript 或 VBScript 解析器，則與腳本程式碼的解析與執行相關。每個解析器在可能執行腳本程式碼的方式上，都有各自獨特且分離的語意，這使得為各種情境中的漏洞緩解建立一致的規則變得困難。在執行情境中的每個子情境（HTML、HTML 屬性、URL 與 CSS）內，編碼值的不同意義與處理方式，更使複雜度加劇。

就本文的目的而言，我們將 HTML、HTML 屬性、URL 與 CSS 情境稱為子情境（subcontext），因為這些情境都可以在 JavaScript 執行情境中被觸及並設定。

在 JavaScript 程式碼中，主要的情境是 JavaScript，但只要有適當的標籤與情境結束字元，攻擊者就可以嘗試使用等效的 JavaScript DOM 方法來攻擊其他 4 種情境。

以下是發生在 JavaScript 情境與 HTML 子情境中的漏洞範例：

```html
 <script>
 var x = '<%= taintedVar %>';
 var d = document.createElement('div');
 d.innerHTML = x;
 document.body.appendChild(d);
 </script>
```

讓我們依序檢視執行情境中的各個子情境。

## 規則 1 — 在將不受信任的資料插入執行情境中的 HTML 子情境之前，先做 HTML 跳脫，再做 JavaScript 跳脫

有數種方法與屬性可用來在 JavaScript 中直接算繪 HTML 內容。這些方法構成執行情境中的 HTML 子情境。如果這些方法被提供了不受信任的輸入，就可能造成 XSS 漏洞。例如：

### 危險的 HTML 方法範例

#### 屬性

```javascript
 element.innerHTML = "<HTML> Tags and markup";
 element.outerHTML = "<HTML> Tags and markup";
```

#### 方法

```javascript
 document.write("<HTML> Tags and markup");
 document.writeln("<HTML> Tags and markup");
```

### 指引

為了讓 DOM 中對 HTML 的動態更新變得安全，我們建議：

 1. 先做 HTML 編碼，然後
 2. 對所有不受信任的輸入做 JavaScript 編碼，如以下範例所示：

```javascript
 var ESAPI = require('node-esapi');
 element.innerHTML = "<%=ESAPI.encoder().encodeForJavascript(ESAPI.encoder().encodeForHTML(untrustedData))%>";
 element.outerHTML = "<%=ESAPI.encoder().encodeForJavascript(ESAPI.encoder().encodeForHTML(untrustedData))%>";
```

```javascript
 var ESAPI = require('node-esapi');
 document.write("<%=ESAPI.encoder().encodeForJavascript(ESAPI.encoder().encodeForHTML(untrustedData))%>");
 document.writeln("<%=ESAPI.encoder().encodeForJavascript(ESAPI.encoder().encodeForHTML(untrustedData))%>");
```

## 規則 2 — 在將不受信任的資料插入執行情境中的 HTML 屬性子情境之前，先做 JavaScript 跳脫

執行*情境*中的 HTML 屬性*子情境*，與標準的編碼規則有所不同。這是因為在 HTML 屬性算繪情境中，對 HTML 屬性進行編碼的規則，是為了緩解那些試圖跳出 HTML 屬性、或試圖新增額外屬性而可能導致 XSS 的攻擊所必需的。

當你處於 DOM 執行情境中時，你只需要對不執行程式碼的 HTML 屬性（事件處理常式、CSS 與 URL 屬性以外的屬性）進行 JavaScript 編碼。

例如，一般規則是對放置在 HTML 屬性中的不受信任資料（來自資料庫、HTTP 請求、使用者、後端系統等的資料）進行 HTML 屬性編碼。這是在算繪情境中輸出資料時應採取的適當步驟，然而在執行情境中使用 HTML 屬性編碼，會破壞應用程式對資料的顯示。

### 安全但會壞掉的範例

```javascript
 var ESAPI = require('node-esapi');
 var x = document.createElement("input");
 x.setAttribute("name", "company_name");
 // In the following line of code, companyName represents untrusted user input
 // The ESAPI.encoder().encodeForHTMLAttribute() is unnecessary and causes double-encoding
 x.setAttribute("value", '<%=ESAPI.encoder().encodeForJavascript(ESAPI.encoder().encodeForHTMLAttribute(companyName))%>');
 var form1 = document.forms[0];
 form1.appendChild(x);
```

問題在於，如果 companyName 的值是 "Johnson & Johnson"，輸入文字欄位中顯示的會是 "Johnson &#x26;amp; Johnson"。在上述情況下，適當的編碼應該只使用 JavaScript 編碼，以防止攻擊者關閉單引號並內嵌程式碼，或跳脫到 HTML 並開啟新的 script 標籤。

### 安全且功能正確的範例

```javascript
 var ESAPI = require('node-esapi');
 var x = document.createElement("input");
 x.setAttribute("name", "company_name");
 x.setAttribute("value", '<%=ESAPI.encoder().encodeForJavascript(companyName)%>');
 var form1 = document.forms[0];
 form1.appendChild(x);
```

值得注意的是，當設定不執行程式碼的 HTML 屬性時，該值是直接設定在 HTML 元素的物件屬性內，因此不必擔心向上注入。

## 規則 3 — 在將不受信任的資料插入執行情境中的事件處理常式與 JavaScript 程式碼子情境時要小心

將動態資料放入 JavaScript 程式碼中特別危險，因為與其他編碼相比，JavaScript 編碼對於經 JavaScript 編碼的資料有不同的語意。在許多情況下，JavaScript 編碼並無法阻止執行情境中的攻擊。例如，經 JavaScript 編碼的字串即使已被編碼，仍然會被執行。

因此，首要建議是**避免在此情境中包含不受信任的資料**。如果你必須這麼做，以下範例說明了一些可行與不可行的做法。

```javascript
var x = document.createElement("a");
x.href="#";
// In the line of code below, the encoded data on the right (the second argument to setAttribute)
// is an example of untrusted data that was properly JavaScript encoded but still executes.
x.setAttribute("onclick", "\u0061\u006c\u0065\u0072\u0074\u0028\u0032\u0032\u0029");
var y = document.createTextNode("Click To Test");
x.appendChild(y);
document.body.appendChild(x);
```

`setAttribute(name_string,value_string)` 方法之所以危險，是因為它會隱含地將 *value_string* 強制轉換為 *name_string* 的 DOM 屬性資料型別。

在上述情況中，屬性名稱是 JavaScript 事件處理常式，因此屬性值會被隱含地轉換為 JavaScript 程式碼並被求值。在上述情況中，JavaScript 編碼並無法緩解 DOM 型 XSS。

其他將字串解讀為程式碼的 JavaScript 方法，例如 `setTimeout`、`setInterval` 與 `Function`，具有相同的風險。HTML 事件處理常式屬性也包含 [JavaScript 函式本文](https://html.spec.whatwg.org/multipage/webappapis.html#event-handler-content-attributes)。對單一酬載中的每個字元都做跳脫，可能會產生語法錯誤，但 JavaScript 編碼並不是此情境的防禦：只要周圍的語法有效，被跳脫的識別字仍然是可執行的。

```html
<!-- Executes alert(1) when clicked; encoding the identifier does not make it safe. -->
<a id="bb" href="#" onclick="\u0061\u006c\u0065\u0072\u0074(1)">Test Me</a>
```

設定 JavaScript 的 `onclick` 屬性（property）與設定 HTML 屬性（attribute）不同。它預期的是一個回呼函式；指派原始字串會[將其設為 null](https://webidl.spec.whatwg.org/#LegacyTreatNonObjectAsNull)，不論該字串是否已編碼。這是型別轉換，而不是 JavaScript 編碼帶來的好處。請指派受信任的函式，並讓不受信任的值在該函式內保持為資料，而不是將它們編譯為程式碼。

```html
<a id="bb" href="#">Test Me</a>
```

```javascript
// Neither string becomes a handler.
document.getElementById("bb").onclick = "alert(7)";
document.getElementById("bb").onclick = "\u0061\u006c\u0065\u0072\u0074\u0028\u0037\u0029";

// A trusted function is a handler.
document.getElementById("bb").onclick = function () {
    alert("I was called.");
};
```

在 JavaScript 的其他地方，JavaScript 編碼也被接受為有效的可執行程式碼。

```javascript
 for(var \u0062=0; \u0062 < 10; \u0062++){
     \u0064\u006f\u0063\u0075\u006d\u0065\u006e\u0074
     .\u0077\u0072\u0069\u0074\u0065\u006c\u006e
     ("\u0048\u0065\u006c\u006c\u006f\u0020\u0057\u006f\u0072\u006c\u0064");
 }
 \u0077\u0069\u006e\u0064\u006f\u0077
 .\u0065\u0076\u0061\u006c
 \u0064\u006f\u0063\u0075\u006d\u0065\u006e\u0074
 .\u0077\u0072\u0069\u0074\u0065(111111111);
```

或

```javascript
 var s = "\u0065\u0076\u0061\u006c";
 var t = "\u0061\u006c\u0065\u0072\u0074\u0028\u0031\u0031\u0029";
 window[s](t);
```

由於 JavaScript 是以國際標準（ECMAScript）為基礎，JavaScript 編碼除了允許字串的替代表示法（字串跳脫）之外，也支援在程式結構與變數中使用國際字元。

然而，HTML 編碼的情況則恰好相反。HTML 標籤元素有明確的定義，並不支援同一個標籤的替代表示法。因此，HTML 編碼無法讓開發人員為例如 `<a>` 標籤使用替代的表示法。

### HTML 編碼的解除武裝特性

一般而言，HTML 編碼的作用是廢掉被放置在 HTML 與 HTML 屬性情境中的 HTML 標籤。可運作的範例（沒有 HTML 編碼）：

```html
<a href="..." >
```

一般編碼的範例（無法運作 – Does Not Work，DNW）：

```html
&#x3c;a href=... &#x3e;
```

用來凸顯與 JavaScript 編碼值之根本差異的 HTML 編碼範例（DNW）：

```html
<&#x61; href=...>
```

如果 HTML 編碼遵循與 JavaScript 編碼相同的語意，上面那一行或許就能運作並算繪出連結。這項差異使得 JavaScript 編碼成為我們對抗 XSS 時較不可行的武器。

## 規則 4 — 在將不受信任的資料插入執行情境中的 CSS 屬性子情境之前，先做 JavaScript 跳脫

通常，要從 CSS 情境執行 JavaScript，需要將 `javascript:attackCode()` 傳給 CSS 的 `url()` 方法，或是呼叫 CSS 的 `expression()` 方法並傳入要直接執行的 JavaScript 程式碼。

依我的經驗，從執行情境（JavaScript）呼叫 `expression()` 函式已被停用。為了緩解針對 CSS `url()` 方法的攻擊，請確保你對傳給 CSS `url()` 方法的資料進行 URL 編碼。

```javascript
var ESAPI = require('node-esapi');
document.body.style.backgroundImage = "url(<%=ESAPI.encoder().encodeForJavascript(ESAPI.encoder().encodeForURL(companyName))%>)";
```

## 規則 5 — 在將不受信任的資料插入執行情境中的 URL 屬性子情境之前，先做 URL 跳脫，再做 JavaScript 跳脫

在執行情境與算繪情境中，解析 URL 的邏輯看起來是相同的。因此，URL 屬性在執行（DOM）情境中的編碼規則變化不大。

```javascript
var ESAPI = require('node-esapi');
var x = document.createElement("a");
x.setAttribute("href", '<%=ESAPI.encoder().encodeForJavascript(ESAPI.encoder().encodeForURL(userRelativePath))%>');
var y = document.createTextElement("Click Me To Test");
x.appendChild(y);
document.body.appendChild(x);
```

如果你使用完整限定的 URL，這會破壞連結，因為協定識別字中的冒號（`http:` 或 `javascript:`）會被 URL 編碼，導致 `http` 與 `javascript` 協定無法被呼叫。

## 規則 6 — 使用安全的 JavaScript 函式或屬性來填入 DOM

以不受信任的資料填入 DOM 最基本的安全方式，是使用安全的指派屬性 `textContent`。

以下是安全用法的範例。

```html
<script>
element.textContent = untrustedData;  //does not execute code
</script>
```

## 規則 7 — 修復 DOM 跨站腳本漏洞

修復 DOM 型跨站腳本的最佳方式，是使用正確的輸出方法（sink）。例如，如果你想使用使用者的輸入寫入 `div tag` 元素，不要使用 `innerHtml`，而是使用 `innerText` 或 `textContent`。這樣就能解決問題，而且這是修補 DOM 型 XSS 漏洞的正確做法。

**在 eval 等危險的來源中使用使用者可控制的輸入，永遠是個壞主意。有 99% 的時候，這代表糟糕或偷懶的程式設計習慣，所以直接不要這麼做，而不是試圖清理輸入。**

最後，要修復我們最初程式碼中的問題，與其嘗試正確地編碼輸出（這很麻煩且容易出錯），我們只需使用 `element.textContent` 來將它寫入內容中，如下所示：

```html
<b>Current URL:</b> <span id="contentholder"></span>
...
<script>
document.getElementById("contentholder").textContent = document.baseURI;
</script>
```

它做的是同樣的事情，但這次它不會受到 DOM 型跨站腳本漏洞的影響。

## 開發使用 JavaScript 之安全應用程式的指引

DOM 型 XSS 極難緩解，因為它的攻擊面很大，且各瀏覽器之間缺乏標準化。

以下指引旨在為開發人員在開發以 Web 為基礎的 JavaScript 應用程式（Web 2.0）時提供準則，使他們能夠避免 XSS。

### 指引 1 — 不受信任的資料只應被當作可顯示的文字

避免在 JavaScript 程式碼中，將不受信任的資料當作程式碼或標記（markup）處理。

### 指引 2 — 在建構範本化的 JavaScript 時，不受信任的資料進入應用程式時，一律進行 JavaScript 編碼並以引號字串界定

不受信任的資料進入應用程式時，一律進行 JavaScript 編碼並以引號字串界定，如以下範例所示。

```javascript
var x = "<%= Encode.forJavaScript(untrustedData) %>";
```

### 指引 3 — 使用 document.createElement("...")、element.setAttribute("...","value")、element.appendChild(...) 等類似方法來建構動態介面

`document.createElement("...")`、`element.setAttribute("...","value")`、`element.appendChild(...)` 與類似的方法，是建構動態介面的安全方式。

請注意，`element.setAttribute` 只對有限數量的屬性是安全的。

危險的屬性包括任何屬於命令執行情境的屬性，例如 `onclick` 或 `onblur`。

安全屬性的範例包括：`align`、`alink`、`alt`、`bgcolor`、`border`、`cellpadding`、`cellspacing`、`class`、`color`、`cols`、`colspan`、`coords`、`dir`、`face`、`height`、`hspace`、`ismap`、`lang`、`marginheight`、`marginwidth`、`multiple`、`nohref`、`noresize`、`noshade`、`nowrap`、`ref`、`rel`、`rev`、`rows`、`rowspan`、`scrolling`、`shape`、`span`、`summary`、`tabindex`、`title`、`usemap`、`valign`、`value`、`vlink`、`vspace`、`width`。

### 指引 4 — 避免將不受信任的資料送入 HTML 算繪方法

避免以不受信任的資料填入以下方法。

1. `element.innerHTML = "...";`
2. `element.outerHTML = "...";`
3. `document.write(...);`
4. `document.writeln(...);`

### 指引 5 — 避免眾多會對傳入資料隱含執行 eval() 的方法

有許多會對傳入資料隱含執行 `eval()` 的方法必須避免。

請確保傳給這些方法的任何不受信任資料都：

1. 以字串分隔符號界定
2. 被包在閉包（closure）內，或依用法進行 N 層的 JavaScript 編碼
3. 被包裝在自訂函式中。

請確實遵循上述第 3 步，確保不受信任的資料不會在自訂函式內被送入危險的方法，或是以增加一層額外編碼的方式來處理。

#### 使用封閉函式（Enclosure，由 Gaz 所建議）

（使用封閉（Enclosure）— 由 Gaz 建議）

以下範例說明如何使用閉包來避免重複的 JavaScript 編碼。

```javascript
 var ESAPI = require('node-esapi');
 setTimeout((function(param) { return function() {
          customFunction(param);
        }
 })("<%=ESAPI.encoder().encodeForJavascript(untrustedData)%>"), y);
```

另一個替代方案是使用 N 層編碼。

#### N 層編碼

如果你的程式碼如下所示，你只需要對輸入資料做兩次 JavaScript 編碼。

```javascript
setTimeout("customFunction('<%=doubleJavaScriptEncodedData%>', y)");
function customFunction (firstName, lastName)
     alert("Hello" + firstName + " " + lastName);
}
```

`doubleJavaScriptEncodedData` 的第一層 JavaScript 編碼，會在執行時於單引號中被還原。

接著 `setTimeout` 的隱含 `eval` 會還原另一層 JavaScript 編碼，以將正確的值傳給 `customFunction`。

你只需要做兩次 JavaScript 編碼的原因，是 `customFunction` 函式本身沒有將輸入傳給另一個隱含或明確呼叫 `eval` 的方法。如果 *firstName* 被傳給另一個隱含或明確呼叫 `eval()` 的 JavaScript 方法，則上面的 `<%=doubleJavaScriptEncodedData%>` 就需要改成 `<%=tripleJavaScriptEncodedData%>`。

一個重要的實作注意事項是：如果 JavaScript 程式碼試圖在字串比較中使用經過兩次或三次編碼的資料，則取決於資料在傳給 if 比較之前所經過的 `evals()` 次數，以及該值被 JavaScript 編碼的次數，該值可能會被解讀為不同的值。

如果 **A** 經過兩次 JavaScript 編碼，則以下的 **if** 檢查會回傳 false。

``` javascript
 var x = "doubleJavaScriptEncodedA";  //\u005c\u0075\u0030\u0030\u0034\u0031
 if (x == "A") {
    alert("x is A");
 } else if (x == "\u0041") {
    alert("This is what pops");
 }
```

這帶出了一個有趣的設計重點。理想上，套用編碼並避免上述問題的正確方式，是在資料被引入應用程式的輸出情境處，進行伺服器端編碼。

然後再針對不受信任的資料被傳入的個別子情境（DOM 方法），進行用戶端編碼（使用 JavaScript 編碼函式庫，例如 [node-esapi](https://github.com/ESAPI/node-esapi/)）。

以下是它們如何被使用的一些範例：

```javascript
//server-side encoding
var ESAPI = require('node-esapi');
var input = "<%=ESAPI.encoder().encodeForJavascript(untrustedData)%>";
```

```javascript
//HTML encoding is happening in JavaScript
var ESAPI = require('node-esapi');
document.writeln(ESAPI.encoder().encodeForHTML(input));
```

一個選項是在 JavaScript 函式庫中利用 ECMAScript 5 的不可變屬性（immutable properties）。
Gaz（Gareth）提供的另一個選項，是使用特定的程式碼結構，以匿名閉包來限制可變性。

範例如下：

```javascript
function escapeHTML(str) {
     str = str + "''";
     var out = "''";
     for(var i=0; i<str.length; i++) {
         if(str[i] === '<') {
             out += '&lt;';
         } else if(str[i] === '>') {
             out += '&gt;';
         } else if(str[i] === "'") {
             out += '&#39;';
         } else if(str[i] === '"') {
             out += '&quot;';
         } else {
             out += str[i];
         }
     }
     return out;
}
```

### 指引 6 — 只在運算式的右側使用不受信任的資料

只在運算式的右側使用不受信任的資料，特別是那些看起來像程式碼、且可能被傳入應用程式的資料（例如 `location` 與 `eval()`）。

```javascript
window[userDataOnLeftSide] = "userDataOnRightSide";
```

在運算式的左側使用不受信任的使用者資料，會讓攻擊者得以破壞 window 物件的內部與外部屬性，而在運算式的右側使用使用者輸入，則不允許直接操弄。

### 指引 7 — 在 DOM 中做 URL 編碼時，要留意字元集問題

在 DOM 中做 URL 編碼時，要留意字元集問題，因為 JavaScript DOM 中的字元集並未被明確定義（Mike Samuel）。

### 指引 8 — 使用 object\[x\] 存取子時，要限制對物件屬性的存取

使用 `object[x]` 存取子時，要限制對物件屬性的存取（Mike Samuel）。換句話說，在不受信任的輸入與指定的物件屬性之間，加入一層間接層。

以下是使用映射（map）型別的問題範例：

```javascript
var myMapType = {};
myMapType[<%=untrustedData%>] = "moreUntrustedData";
```

撰寫上述程式碼的開發人員試圖在 `myMapType` 物件中新增額外的鍵值元素。然而，這可能被攻擊者利用來破壞 `myMapType` 物件的內部與外部屬性。

較好的做法是使用以下方式：

```javascript
if (untrustedData === 'location') {
  myMapType.location = "moreUntrustedData";
}
```

### 指引 9 — 讓 HTML 清理與 JavaScript 執行保持分離

當應用程式必須算繪不受信任的標記時，請使用 HTML 清理器，例如 [DOMPurify](https://github.com/cure53/DOMPurify#what-does-it-do)；請參閱 [HTML 清理指引](Cross_Site_Scripting_Prevention_Cheat_Sheet.md#html-sanitization)。HTML 清理器過濾的是標記，並不提供執行任意 JavaScript 的沙箱。不要將不受信任的程式碼傳給 [`eval()` 或 `Function()`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/eval#never_use_direct_eval!)。

### 指引 10 — 不要用 eval() 將 JSON 轉換為原生 JavaScript 物件

不要用 `eval()` 將 JSON 轉換為原生 JavaScript 物件。請使用內建的 `JSON.parse()` 將 JSON 還原序列化為 JavaScript 值，並使用 `JSON.stringify()` 將 JavaScript 值序列化為 JSON。`JSON.parse()` 會拒絕任何不是有效 JSON 的內容，因此它無法像 `eval()` 那樣執行攻擊者提供的程式碼。

> [!WARNING]
> `JSON.stringify()` **不是**輸出編碼函式。它的輸出是有效的 JSON，但將其嵌入 HTML 中需要針對目的地情境的保護。優先採用以 `Content-Type: application/json` 傳送的獨立回應，並在用戶端以 `JSON.parse()` 解析。如果 JSON 必須嵌入內嵌腳本中，請使用針對該確切位置文件化的序列化器或編碼器，同時保護 JavaScript 語法與[外圍的 HTML script 情境](https://html.spec.whatwg.org/multipage/scripting.html#restrictions-for-contents-of-script-elements)，包括字面上的 `</script` 序列。僅做 HTML 實體編碼或 JavaScript 引號跳脫，不足以應付此種位置。對於其他位置，請遵循[特定情境的 XSS 編碼規則](Cross_Site_Scripting_Prevention_Cheat_Sheet.md#output-encoding)。

## 緩解 DOM 型 XSS 時常見的問題

### 複雜的情境

在許多情況下，情境並不總是容易辨別。

```html
<a href="javascript:myFunction('<%=untrustedData%>', 'test');">Click Me</a>
 ...
<script>
Function myFunction (url,name) {
    window.location = url;
}
</script>
```

在上面的範例中，不受信任的資料一開始位於算繪的 URL 情境（`a` 標籤的 `href` 屬性），接著變成 JavaScript 執行情境（`javascript:` 協定處理常式），該情境再將不受信任的資料傳給執行的 URL 子情境（`myFunction` 的 `window.location`）。

由於資料是在 JavaScript 程式碼中被引入並傳給 URL 子情境，適當的伺服器端編碼如下：

```html
<a href="javascript:myFunction('<%=ESAPI.encoder().encodeForJavascript(ESAPI.encoder().encodeForURL(untrustedData)) %>', 'test');">
Click Me</a>
 ...
```

或者，如果你使用的是 ECMAScript 5 並搭配不可變的 JavaScript 用戶端編碼函式庫，你可以這樣做：

```html
<!-- server side URL encoding has been removed.  Now only JavaScript encoding on server side. -->
<a href="javascript:myFunction('<%=ESAPI.encoder().encodeForJavascript(untrustedData)%>', 'test');">Click Me</a>
 ...
<script>
Function myFunction (url,name) {
    var encodedURL = ESAPI.encoder().encodeForURL(url);  //URL encoding using client-side scripts
    window.location = encodedURL;
}
</script>
```

### 編碼函式庫的不一致

市面上有許多開源的編碼函式庫：

1. OWASP [ESAPI](https://owasp.org/www-project-enterprise-security-api/)
2. OWASP [Java Encoder](https://owasp.org/www-project-java-encoder/)
3. Apache Commons Text [StringEscapeUtils](https://commons.apache.org/proper/commons-text/javadocs/api-release/org/apache/commons/text/StringEscapeUtils.html)，用來取代 [Apache Commons Lang3](https://commons.apache.org/proper/commons-lang/apidocs/org/apache/commons/lang3/StringEscapeUtils.html) 中的那一個
4. [Jtidy](http://jtidy.sourceforge.net/)
5. 你公司的自訂實作。

有些函式庫採用拒絕清單的方式運作，另一些則忽略像 "&lt;" 與 "&gt;" 這類重要的字元。

Java Encoder 是一個活躍的專案，支援 HTML、CSS 與 JavaScript 編碼。

ESAPI 是少數以允許清單方式運作、並編碼所有非英數字元的函式庫之一。使用一個了解哪些字元可在各自情境中被用來利用漏洞的編碼函式庫，是很重要的。關於所需的適當編碼，存在許多誤解。

### 編碼的誤解

許多資安訓練課程與論文提倡盲目地使用 HTML 編碼來解決 XSS。

這在邏輯上似乎是審慎的建議，因為 JavaScript 解析器並不理解 HTML 編碼。

然而，如果你的網頁應用程式所回傳的頁面使用 `text/xhtml` 的內容類型，或 `*.xhtml` 的副檔名，那麼 HTML 編碼可能無法緩解 XSS。

例如：

```html
<script>
&#x61;lert(1);
</script>
```

上面經過 HTML 編碼的值仍然是可執行的。如果這還不足以讓你警惕，你還必須記住：當你使用 DOM 元素的 value 屬性取回編碼後的值時，編碼會遺失。

讓我們來看看範例頁面與腳本：

```html
<form name="myForm" ...>
  <input type="text" name="lName" value="<%=ESAPI.encoder().encodeForHTML(last_name)%>">
 ...
</form>
<script>
  var x = document.myForm.lName.value;  //when the value is retrieved the encoding is reversed
  document.writeln(x);  //any code passed into lName is now executable.
</script>
```

最後還有一個問題，就是 JavaScript 中某些通常安全的方法，在特定情境下可能是不安全的。

### 通常安全的方法

一個被認為安全的屬性範例是 `innerText`。

有些論文或指南提倡將它作為 `innerHTML` 的替代方案，以緩解 `innerHTML` 的 XSS。然而，視 `innerText` 所套用的標籤而定，程式碼仍可能被執行。

```html
<script>
 var tag = document.createElement("script");
 tag.innerText = "<%=untrustedData%>";  //executes code
</script>
```

`innerText` 功能最初是由 Internet Explorer 引入的，並在被所有主要瀏覽器廠商採用之後，於 2016 年被正式納入 HTML 標準。

### 使用變體分析偵測 DOM XSS

**有漏洞的程式碼：**

```
<script>
var x = location.hash.split("#")[1];
document.write(x);
</script>
```

用來辨識上述 DOM XSS 的 Semgrep 規則：[連結](https://semgrep.dev/s/we30)。

## 參考資料

- [MDN：innerHTML 安全性考量](https://developer.mozilla.org/en-US/docs/Web/API/Element/innerHTML#security_considerations)
- [DOMPurify：HTML 清理](https://github.com/cure53/DOMPurify#what-does-it-do)
