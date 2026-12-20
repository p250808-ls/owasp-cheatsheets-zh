# React 安全 Cheat Sheet

## 簡介

React 預設會跳脫透過 JSX 渲染的文字值，但原始 HTML 以及帶有 URL 的 props 需要額外的控制（[OWASP XSS Prevention Cheat Sheet, Framework Security](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html#framework-security)）。本 Cheat Sheet 涵蓋 React 特有的渲染、元件資料暴露，以及伺服器端渲染（server-side rendering，SSR）與 React Server Components（RSC）中的伺服器／用戶端邊界。範例僅用來說明個別的控制措施，仍需針對應用程式進行驗證與測試。

## 跨站腳本（XSS）防範

關於 XSS 的完整概觀，請參閱 [OWASP Cross-Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)。以下指引涵蓋 React 中會繞過 JSX 跳脫的特有模式。

### 避免以 dangerouslySetInnerHTML 進行不安全的 HTML 注入

React 提供 `dangerouslySetInnerHTML` 作為逃生出口，用來渲染來自富文字編輯器或內容管理系統（Content Management System，CMS）的原始 HTML。若未經清理，它會讓被注入的腳本在瀏覽器中執行。

可能的話，請使用 JSX 運算式將不受信任的內容以文字方式渲染，React 會自動跳脫這些內容。只有在確實需要渲染原始 HTML 時才使用 `dangerouslySetInnerHTML`，並且要先使用 [DOMPurify](https://github.com/cure53/DOMPurify) 等函式庫清理不受信任的輸入。

```jsx
import DOMPurify from "dompurify";

// rawHTML is untrusted input, e.g. from a CMS or rich text editor
function Bio({ rawHTML }) {
  const clean = DOMPurify.sanitize(rawHTML, { SANITIZE_NAMED_PROPS: true });
  return <div dangerouslySetInnerHTML={{ __html: clean }} />;
}
```

未經清理的內容也可能造成 DOM Clobbering。DOMPurify 的預設設定只會移除與內建 DOM API 衝突的 clobbering；`SANITIZE_NAMED_PROPS: true` 則透過為 `id` 與 `name` 值加上前綴，把保護延伸到自訂的變數與屬性。請參閱 [OWASP DOM Clobbering Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/DOM_Clobbering_Prevention_Cheat_Sheet.html)。

### 渲染前先驗證 URL

帶有 URL 的 props 需要依其用途進行適當的驗證。React 19 會在數個帶有 URL 的 props 中封鎖 `javascript:` URL；其 [URL sanitizer](https://github.com/react/react/blob/v19.2.0/packages/react-dom-bindings/src/shared/sanitizeURL.js) 會將它們替換為一個一旦被造訪就會擲出錯誤的 URL 字串。這並不會驗證其他協定（scheme）或目的主機，也不會清理 HTML 或 CSS。

對於 `href` 這類導覽目標，應依據預期協定的允許清單（allow-list）驗證不受信任的 URL，預設為 `https:` 與 `http:`，只有在應用程式需要時才加入 `mailto:` 或 `tel:` 等協定。可導覽的屬性絕不允許 `javascript:` 或 `data:`。協定驗證處理的是腳本執行問題，而不是傳輸安全；若應用程式只連結到自己的 HTTPS 來源，請把 `http:` 從清單中拿掉。對於會載入資源或提交到資源的 props，例如 `script src`、`iframe src`、`object data` 與 `form action`，協定驗證並不足夠：任意的 `https:` URL 仍可能載入攻擊者控制的程式碼或內容，或把表單資料送給攻擊者，所以這些 props 需要預期來源（origin）的允許清單。`srcdoc` 接受 HTML，需要上述的清理，而 `style` 的 `url()` 值則需要 CSS 情境的驗證。

```jsx
const ALLOWED_SCHEMES = ["https:", "http:"]; // add "mailto:" or "tel:" only if required

// Returns a normalized absolute URL for navigation targets (href), or null if the scheme is not allowed.
// During SSR, pass an explicit base instead of document.baseURI.
function safeHref(untrustedUrl, base = document.baseURI) {
  try {
    const url = new URL(untrustedUrl, base);
    return ALLOWED_SCHEMES.includes(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
}

// Unvalidated navigation target
function UnsafeLink({ untrustedUrl, label }) {
  return <a href={untrustedUrl}>{label}</a>;
}

// Scheme validation only; this does not establish that the destination is trustworthy
function SafeLink({ untrustedUrl, label }) {
  const href = safeHref(untrustedUrl);
  return href ? <a href={href}>{label}</a> : <span>{label}</span>;
}
```

請渲染正規化後的 `url.href`，而不是原始字串，讓檢查過的值就是被渲染的值。對於預期留在受信任網站內的導覽，也要依來源允許清單驗證目的地。僅做協定驗證會允許外部主機，包括協定相對（protocol-relative）URL。對於任意的外部連結與使用者可控制的重新導向，請遵循 [OWASP Unvalidated Redirects and Forwards Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)；被允許的協定並不代表該網站值得信任。

### 避免直接操作 DOM

React 在任何路徑上都不會清理 HTML。透過 ref 寫入 `.innerHTML`、`.outerHTML` 或 `.insertAdjacentHTML()`，與以相同輸入使用 `dangerouslySetInnerHTML` 的安全程度完全相同；關鍵的控制是清理，而不是 API 的選擇。當實際上不需要原始 HTML 時，請把值當作 JSX 文字渲染，或指派給 `textContent`，它絕不會剖析標記。需要 HTML 時，先清理，再透過 React 渲染。

### 避免透過展開語法進行 prop 注入

將不受信任的物件展開到 JSX 元素中，會把該物件的每一個鍵都當作 prop 傳給元素。如果該物件來自使用者輸入、URL 查詢字串或 API 回應，攻擊者就能控制設定了哪些 props。如果其中任何一個 prop 到達 DOM 元素，無論是直接到達，還是透過轉發 props 的包裝元件，都可能導致 XSS：`dangerouslySetInnerHTML` 鍵會注入 HTML，而 `href` 或 `formAction` 等 URL props 則可指向任何地方（請見「渲染前先驗證 URL」）。絕不要把不受信任的物件展開到元素中，也不要未經過濾就繼續往下傳遞。

當元件的 props 已知時，請明確地解構它們。這是最簡單的防禦，不需要任何輔助函式：只有被指名的 props 會到達元素，其餘都會被丟棄。

```jsx
// Every key in the untrusted object becomes a prop
function UnsafeField(props) {
  return <input {...props} />;
}

// Only the named props reach the element; onChange is an application-provided handler
function Field({ placeholder, disabled, value, onChange }) {
  return <input placeholder={placeholder} disabled={disabled} value={value} onChange={onChange} />;
}
```

只有在真正動態的 props（撰寫時無法得知 props 的集合）才使用允許清單。請依元件分別定義允許清單，而不是在多個元件間共用同一份，因為每個元素接受的 props 不同。允許清單是失敗即關閉（fail closed）：非預期的鍵會被丟棄。封鎖清單則是失敗即開放（fail open）：非預期的鍵會通過。除非允許的值也受到限制，否則避免在 input 的允許清單中放入 `type`，因為 `type="image"` 的 input 接受 `src` 與 `formAction`。

### 避免動態程式碼執行

關於避免 `eval()` 與 `new Function()` 等動態程式碼執行模式，請參閱 [OWASP DOM-based XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html)。

## 敏感資料暴露

不要把元件的 state 或 props 當作頁面內的機密性邊界。React 曾透過 DOM 節點屬性暴露元件內部，如 [React 19.2 的 DOM 整合](https://github.com/react/react/blob/v19.2.0/packages/react-dom-bindings/src/client/ReactDOMComponentTree.js)所示。雖然實作細節可能改變，但在渲染出的 HTML 中省略某個值，並不能使它對同一頁面中執行的腳本保持私密。請將傳送到瀏覽器、並與元件共享的敏感資料降到最少。

### 將驗證權杖儲存在 HttpOnly Cookie 中

React 用戶端無法設定 `HttpOnly` cookie；請使用伺服器端的層來設定工作階段 cookie。`HttpOnly` 可防止腳本讀取該 cookie，但無法阻止被注入的腳本發出已驗證的請求。權杖儲存與 cookie 屬性請遵循 [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)，針對跨站請求的防護則請遵循 [OWASP Cross-Site Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)。

### 將元件 state 與 props 中的敏感資料降到最少

將整個資料物件穿過元件樹，會把敏感欄位暴露給不需要它們的元件。每個接收到含有敏感資料之完整物件的元件，都是該資料可能被意外記錄、渲染或轉發給第三方服務的額外位置。只傳遞每個元件所需的特定欄位。在取得資料的地方就解構資料，並只分發必要的部分。

### 讓敏感資料遠離 URL

React Router 的 `navigate()` 與 `<Link>` 執行的是一般的 URL 導覽，所以在 JSX 中組出的查詢字串，會像任何其他 URL 一樣被暴露：它會留存在瀏覽器歷史紀錄中，在頁面載入時以及透過 API 請求的同源 referrer 抵達伺服器日誌，並可由任何第三方腳本透過 `window.location` 讀取。路由的 location state 也不是藏匿之處：React Router 的文件將 `state` 選項說明為 [`history.state`](https://api.reactrouter.com/v8/functions/react-router.useNavigate)，因此它會跨越重新載入而留存在工作階段歷史中，並可被頁面上的任何腳本讀取。請將工作階段識別碼保存在 `HttpOnly` cookie 中，絕不要放在路由裡。[OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) 完整涵蓋了透過 URL 暴露工作階段 ID 的問題，而 [OWASP Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html) 則涵蓋重設密碼 URL 的權杖及其控制措施。

### 不要透過環境變數暴露機密

使用 Vite 建置的 React 應用程式，會把被引用的 `VITE_` 環境變數暴露在用戶端 JavaScript 中。請把這些變數保留給刻意公開的值；請參閱 [Vite 環境變數指南](https://vite.dev/guide/env-and-mode)。請將機密保存在伺服器端設定中，並讓它們遠離會傳送到瀏覽器的程式碼、公開資產與版本控制。請檢視 Vite 的 [`envPrefix`](https://vite.dev/config/shared-options.html#envprefix) 與 [`define`](https://vite.dev/config/shared-options.html#define) 選項，因為它們可能改變哪些值會進入 bundle。Next.js 環境變數的控制措施，請見 [OWASP Next.js Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Nextjs_Security_Cheat_Sheet.html)。

## 驗證與授權

React 的路由守衛、隱藏的按鈕，以及元件中的角色檢查，控制的是使用者介面，它們並不會授權 API 請求。請在伺服器上，針對每一項受保護的操作強制執行授權，且獨立於 React 用戶端所渲染的內容；請遵循 [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)。絕不要依賴用戶端提供的角色作為權限的證明。

## 伺服器端渲染安全

SSR 與 RSC 在可直接存取資料庫、機密與內部網路資源的伺服器環境中執行 React 程式碼。這種執行情境引入了一類在純用戶端 React 應用程式中不存在的漏洞。最關鍵的架構考量，是伺服器／用戶端資料邊界，也就是在伺服器上序列化的資料被傳送到瀏覽器的那一點。從 Server Component 傳給 Client Component 的 props，會透過 React Server Components 協定自動跨越這個邊界（[Next.js: How to Think About Security](https://nextjs.org/blog/security-nextjs-server-components-actions)），而任何跨越它的資料，無論當初是如何取得或被如何標記，都會變得可被用戶端存取。針對此邊界的框架特定防護，包括 Server Actions 與 `server-only` 套件，已在 [OWASP Next.js Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Nextjs_Security_Cheat_Sheet.html) 中說明；本節涵蓋適用於任何 React SSR 或 RSC 設置的內容。

請在資料到達 React 的渲染情境之前，於伺服器端的資料存取層中過濾並授權資料；[Next.js 資料安全指南](https://nextjs.org/docs/app/guides/data-security#data-access-layer)說明了這個模式。React 實驗性的 taint API 為意外洩露提供了額外的檢查，其限制請見 [OWASP Next.js Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Nextjs_Security_Cheat_Sheet.html#control-data-crossing-into-the-browser)。標記污染（tainting）並不能取代過濾與授權。

### 在伺服器／用戶端邊界明確地塑形資料

從 Server Component 傳給 Client Component 的每個 prop，都會被序列化到傳送給瀏覽器的酬載中。請只傳遞 Client Component 所需的特定欄位，並在資料跨越邊界之處明確地塑形資料，而不是傳遞完整物件；完整的資料庫紀錄會把它的所有欄位暴露給任何檢視網路流量或瀏覽器環境的人，包括那些從未打算離開伺服器的欄位。

```jsx
// Illustrative Server Component output; user has already been authorized for this viewer.
// Avoid passing the complete record to the Client Component:
<ClientProfile user={user} />

// Pass only the fields the viewer is authorized to receive and the component needs:
<ClientProfile name={user.name} avatarUrl={user.avatarUrl} />
```

這同樣適用於環境變數與其他伺服器端的值：絕不要把機密或內部憑證當作 prop 傳給 Client Component。`server-only` 套件與 `NEXT_PUBLIC_` 前綴慣例等框架層級的防護，已在 [OWASP Next.js Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Nextjs_Security_Cheat_Sheet.html) 中說明，包括 `server-only` 的限制：它能防止模組被匯入 Client Component，但無法阻止伺服器程式碼明確回傳敏感資料。

### 在伺服器端 fetch 呼叫之前驗證使用者輸入

當 Server Component 擷取使用者選擇的資源時，請套用 [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)。該請求源自伺服器，可能到達瀏覽器無法連到的內部服務。請優先使用由伺服器控制的目的地，並驗證用於其路徑或查詢的使用者輸入。如果目的地必須變動，請套用該 Cheat Sheet 的目的地驗證與重新導向控制；僅驗證路徑區段並不能防止 SSRF。

### 對 SSR HTML 使用與伺服器相容的清理函式庫

在將不受信任的 HTML 放入 SSR 回應之前，先在伺服器上清理；用戶端的清理無法保護瀏覽器已經剖析過的 HTML。若要在 Node.js 中使用 DOMPurify，請遵循其[伺服器端設定](https://github.com/cure53/DOMPurify#running-dompurify-on-the-server)，並搭配 jsdom 等目前仍受支援的 DOM 實作。請讓這兩個相依套件都保持更新：DOMPurify 警告，舊版 jsdom 中的漏洞可能破壞清理的效果。

### JSON 狀態序列化

在 SSR hydration 期間，以 `JSON.stringify` 將狀態嵌入 `<script>` 標籤，會讓 `</script>` 這類由攻擊者控制的字串跳出腳本情境並注入標記。嵌入狀態之前，請跳脫具有 HTML 意義的字元；當你自行序列化與 JSON 相容的狀態、而不是使用框架的序列化器時，請使用 [serialize-javascript](https://github.com/yahoo/serialize-javascript) 等函式庫，並啟用 HTML 跳脫。關於腳本情境中的輸出編碼，請參閱 [OWASP Cross-Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)。

### 在 Server Function 內部進行授權

Server Function 是可由用戶端呼叫的。對於受保護的操作，請在函式內部強制執行驗證與授權。請將每個引數都當作不受信任的輸入加以驗證；[react.dev](https://react.dev/reference/rsc/use-server) 說明了這項要求。框架特定的 Server Action 與路由層控制，請見 [OWASP Next.js Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Nextjs_Security_Cheat_Sheet.html)。

## 其他考量

請使用內容安全政策（Content Security Policy）來限制本 Cheat Sheet 所述數種威脅的損害。請參閱 [OWASP Content Security Policy Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)。

## 相關 Cheat Sheet

- [Cross-Site Scripting Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
- [DOM Clobbering Prevention](https://cheatsheetseries.owasp.org/cheatsheets/DOM_Clobbering_Prevention_Cheat_Sheet.html)
- [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
- [Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- [Next.js Security](https://cheatsheetseries.owasp.org/cheatsheets/Nextjs_Security_Cheat_Sheet.html)
- [NPM Security](https://cheatsheetseries.owasp.org/cheatsheets/NPM_Security_Cheat_Sheet.html)
- [Vulnerable Dependency Management](https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html)
- [Node.js Security](https://cheatsheetseries.owasp.org/cheatsheets/Nodejs_Security_Cheat_Sheet.html)
- [Server-Side Request Forgery Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

## 參考資料

- [DOMPurify: HTML Sanitization](https://github.com/cure53/DOMPurify#what-does-it-do)
- [React: use server Security Considerations](https://react.dev/reference/rsc/use-server)
- [Vite: Environment Variables and Modes](https://vite.dev/guide/env-and-mode)
