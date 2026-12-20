# Web 前端安全 Cheat Sheet

## 簡介

本 Cheat Sheet 先前的名稱是 AJAX 安全 Cheat Sheet。

本文件提供 AJAX 安全的起點，並期望能相當頻繁地更新與擴充，以提供更多關於特定框架與技術的詳細資訊。

對於由各自獨立部署的前端功能組合而成的應用程式，關於執行期隔離、跨應用程式訊息傳遞，以及宿主與遠端之間的信任邊界，請參閱[微前端安全 Cheat Sheet](Micro_Frontend_Security_Cheat_Sheet.md)。

**在套用任何特定控制措施之前，開發人員必須先建立基本的安全心態：**
除非已明確驗證並安全處理，否則所有資料都應視為不受信任。
這適用於：

- 用戶端輸入
- API 回應
- 第三方整合
- 內部服務與微服務
- 快取的回應
- 瀏覽器儲存空間（localStorage、sessionStorage）
- 隱藏的表單欄位

### 用戶端（JavaScript）

#### 使用 `innerHTML` 時要極度謹慎

操作文件物件模型（Document Object Model，DOM）在網頁應用程式中很常見，尤其是在單體式的伺服器端轉譯（例如 PHP、ASP.NET）與 AJAX 驅動的應用程式中。雖然 `innerHTML` 看似是注入 HTML 內容的便利方式，但對不受信任的資料而言，它會帶來重大的安全風險，特別是跨站腳本攻擊（cross-site scripting，XSS）。

##### 什麼是 `innerHTML`？

`innerHTML` 屬性用來設定或取得元素的 HTML 內容（包含標籤），瀏覽器會將其解析並轉譯為 DOM 的一部分。例如，設定 `innerHTML = "<p>Hello</p>"` 會建立一個段落元素。

##### 為什麼 `innerHTML` 需要極度謹慎？

將 `innerHTML` 用於不受信任的資料（例如 AJAX 中來自 API 回應的資料）時，可能讓惡意 JavaScript 在使用者的瀏覽器中執行，造成 XSS 漏洞。潛在風險包括：

- 竊取使用者的工作階段 cookie。
- 竄改網站外觀。
- 將使用者重新導向到惡意網站。
- 執行未經授權的動作（例如代替使用者呼叫 API）。
- 記錄使用者輸入的按鍵（keylogging）。

###### 有漏洞的範例

```javascript
    document.getElementById('content').innerHTML = data; 
    // DANGER! The server may have returned a payload that executes scripts, for example: <img src=abc onerror=alert('xss!')>.
```

##### 什麼時候可以接受使用 `innerHTML`？

基本的安全規則是絕不對不受信任的資料使用 innerHTML。然而，在有限的情況下，例如沒有可行替代方案的舊式單體應用程式，可以謹慎地使用 innerHTML：

- **靜態、寫死的 HTML**：用於屬於應用程式原始碼一部分、且不含任何使用者輸入的小型固定 HTML 片段：

```javascript
document.getElementById('footer').innerHTML = '<p>© 2025 My Company. All rights reserved.</p>';
```

- **經過清理的 HTML**：對於使用者產生的 HTML（例如在富文字編輯器中），在使用 innerHTML 之前，先以 [DOMPurify](DOM_Clobbering_Prevention_Cheat_Sheet.md#1-html-sanitization) 這類函式庫進行清理（sanitize）：

```javascript
import DOMPurify from 'dompurify';
const userInput = '<img src=abc onerror=alert("xss")>';
document.getElementById('content').innerHTML = DOMPurify.sanitize(userInput); // Safe, removes malicious code
```

##### 替代方案

- 針對可重複使用的結構化 HTML 片段，使用具備自動跳脫功能的範本引擎。
- 使用框架的文字繫結（text binding），它們通常是跳脫文字，而不是清理任意標記；[Vue 的文件說明了這項差異](https://vuejs.org/guide/best-practices/security)。像 [React 的 `dangerouslySetInnerHTML`](https://react.dev/reference/react-dom/components/common#dangerously-setting-the-inner-html) 這類原始 HTML API，需要受信任且經過清理的 HTML。URL 與樣式的繫結需要適合其情境的控制措施；請參閱[框架安全](Cross_Site_Scripting_Prevention_Cheat_Sheet.md#framework-security)。

#### 更新 DOM 時使用 `textContent` 或 `innerText`（僅限純文字內容）

在 AJAX 與單體式伺服器端轉譯的應用程式（例如 PHP、ASP.NET）中，動態更新文件物件模型（DOM）以顯示來自 API 或使用者輸入的純文字內容十分常見。

##### 什麼是 `textContent`？

`textContent` 屬性用來設定或取得元素的純文字內容。它會把插入的 HTML 標籤當作字面文字，不會解析它們。它很適合大多數僅含文字的更新，例如顯示使用者留言等。

```javascript
const userInput = '<script>alert("OWASP")</script>';
document.getElementById('content').textContent = userInput; // Displays plain text
```

##### 什麼是 `innerText`？

`innerText` 屬性用來設定或取得元素的可見文字內容，並遵循 CSS 樣式（例如忽略 `display: none` 元素中的文字）。它也會反映轉譯後的文字格式，例如換行或間距。

```javascript
const userInput = 'OWASP'; 
document.getElementById('content').innerText = userInput;
```

##### 何時使用 `textContent` 與 `innerText`

- **使用 `textContent`**：在單體式應用程式中，使用 textContent 安全地插入從 API 回傳的純文字內容。
- **使用 `innerText`**：僅在需要考量 CSS 可見性或轉譯後的文字格式（例如忽略 `display: none` 元素中的文字）時使用。

> 注意：`textContent` 稍微快一些，行為也較可預測；除非你需要遵循轉譯後的文字格式（`innerText`），否則請使用它。

##### 注意

- 雖然 `textContent` 與 `innerText` 可安全地將純文字插入 DOM，但它們無法在其他情境中防範 XSS，例如 HTML 屬性、JavaScript 事件處理常式或 URL。務必驗證並清理不受信任的輸入。
- React、Vue、Angular 或 Svelte 等現代框架會自動更新純文字內容，因此不需要手動使用 `textContent` 或 `innerText`。

#### 不要使用 `eval()`、`new Function()` 或其他程式碼求值工具

`eval()` 函式很危險，絕對不要使用。需要用到 eval() 通常代表你的設計有問題。

> 注意：使用 `eval()` 或 `new Function()` 會打開遠端程式碼執行與 XSS 的大門。請完全避免。

#### 在輸出情境中使用資料之前先編碼

當你使用資料來建構 HTML、腳本、CSS、XML、JSON 等內容時，請確認你已考量這些資料必須以何種字面形式呈現，才能保持其邏輯上的意義。

資料在以這種方式使用之前，應先經過適當的編碼，以防止注入類型的問題，並確保邏輯意義得以保留。

[請參閱 OWASP Java Encoder 專案。](https://owasp.org/www-project-java-encoder/)

#### 不要依賴用戶端邏輯來確保安全

別忘了用戶端的邏輯是由使用者控制的。有許多瀏覽器外掛可以設定中斷點、略過程式碼、修改數值等等。絕對不要依賴用戶端邏輯來確保安全。

#### 不要依賴用戶端的商業邏輯

和安全邏輯一樣，請確保任何重要的商業規則在伺服器端也有一份，使用者才無法繞過它們，否則可能導致非預期或代價高昂的行為。

#### 避免自己撰寫序列化程式碼

這很困難，即使是小小的錯誤也可能造成重大的安全問題。已經有許多框架提供這項功能。

更多資訊請參閱 [JSON 頁面](https://www.json.org/)。

#### 避免動態建構 XML 或 JSON

就像建構 HTML 或 SQL 一樣，你可能造成 XML 注入的錯誤，所以請避免這麼做，或至少使用編碼函式庫，或安全的 JSON 或 XML 函式庫，讓屬性與元素資料變得安全。

- [XSS（跨站腳本）防範](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [SQL 注入防範](SQL_Injection_Prevention_Cheat_Sheet.md)

#### 絕對不要把機密傳送給用戶端

傳送到用戶端的任何東西都可以被使用者讀取或修改，所以請把所有機密的東西都留在伺服器上。

#### 依威脅模型選擇加密方式

傳輸時使用 TLS。用戶端加密也可能適用於端對端保護，或上傳前的加密，如 [Web Cryptography 使用情境](https://www.w3.org/TR/webcrypto/#use-cases)所述。請使用經過審查的協定與實作，而不要自行設計密碼學協定。瀏覽器中的密碼學無法保護明文或金鑰免於應用程式中執行的惡意程式碼；請依照 [Web Cryptography 安全考量](https://www.w3.org/TR/webcrypto/#security-considerations)所述，將 XSS 與金鑰管理納入考量。

#### 不要在用戶端執行影響安全的邏輯

這項原則是一種故障安全（fail-safe）機制：如果某個安全決策不明確，就在伺服器上執行。

### 伺服器端

#### 使用 CSRF 防護

請參閱[跨站請求偽造（CSRF）防範](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md) Cheat Sheet。

#### 針對舊版瀏覽器防範 JSON 劫持

##### 檢視 AngularJS 的 JSON 劫持防禦機制

請參閱 AngularJS 文件中的 [JSON Vulnerability Protection](https://docs.angularjs.org/api/ng/service/$http#json-vulnerability-protection) 一節。

##### 一律回傳最外層為物件的 JSON

JSON 字串最外層的基本型別一律要是物件：

**可被利用：**

```json
[{"object": "inside an array"}]
```

**不可被利用：**

```json
{"object": "not inside an array"}
```

**同樣不可被利用：**

```json
{"result": [{"object": "inside an array"}]}
```

#### 避免在伺服器端自行撰寫序列化程式碼

請記得參照型別與值型別的差異；使用經過審查的函式庫。

#### 服務可能被使用者直接呼叫

即使你預期只有 AJAX 用戶端程式碼會呼叫這些服務，惡意使用者也可以直接呼叫它們。

驗證輸入，並將它們視為受使用者控制。

#### 避免手動建構 XML 或 JSON，請使用框架

使用框架來序列化資料；手動建構酬載可能引入安全問題。

#### 對 Web 服務使用 JSON 與 XML 結構描述（schema）

使用第三方函式庫來驗證 Web 服務的輸入。

## 參考資料

- [MDN: innerHTML Security Considerations](https://developer.mozilla.org/en-US/docs/Web/API/Element/innerHTML#security_considerations)
- [DOMPurify: HTML Sanitization](https://github.com/cure53/DOMPurify#what-does-it-do)
