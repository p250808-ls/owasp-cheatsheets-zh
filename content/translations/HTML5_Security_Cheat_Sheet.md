# HTML5 安全 Cheat Sheet

## 簡介

以下 cheat sheet 可作為以安全方式實作 HTML 5 的指南。

## 通訊 API

### Web Messaging

Web Messaging（也稱為跨網域訊息傳遞，Cross Domain Messaging）提供了一種在不同來源（origin）的文件之間傳遞訊息的方式，一般而言比過去為完成此任務所使用的多種權宜做法更安全。不過，仍有一些建議需要牢記：

- 發送訊息時，請明確指定預期的來源作為 `postMessage` 的第二個引數，而不要使用 `*`，以避免在重新導向或目標視窗來源因其他方式改變之後，把訊息送到未知的來源。
- 接收頁面**一律**應該：
    - 檢查傳送者的 `origin` 屬性，確認資料來自預期的位置。
    - 對事件的 `data` 屬性執行輸入驗證，確保其為預期的格式。
- 不要假設您能控制 `data` 屬性。傳送頁面只要有一個[跨站腳本攻擊](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)缺陷，攻擊者就能傳送任何格式的訊息。
- 兩個頁面都應只把交換的訊息當成**資料**來解讀。絕不要把傳入的訊息當成程式碼求值（例如透過 `eval()`），或將其插入頁面 DOM（例如透過 `innerHTML`），因為那會造成基於 DOM 的 XSS 弱點。更多資訊請參閱 [DOM based XSS Prevention Cheat Sheet](DOM_based_XSS_Prevention_Cheat_Sheet.md)。
- 要將資料值指派給元素時，請不要使用 `element.innerHTML=data;` 這類不安全的方法，改用較安全的選項：`element.textContent=data;`
- 請將 `event.origin` 與您預期的完整來源精確比對，例如 `event.origin === "https://www.owasp.org"`。該值是傳送者的[序列化來源](https://html.spec.whatwg.org/multipage/browsers.html#ascii-serialisation-of-an-origin)：協定（scheme）、`://`、主機，以及僅在不是預設值時才有的連接埠。與像 `"www.owasp.org"` 這樣單純的主機名稱比較永遠不會相符。
- 部分比對並不安全。以下程式碼：`if(message.origin.indexOf(".owasp.org")!=-1) { /* ... */ }` 不會有預期的行為，因為 `owasp.org.attacker.com` 也會符合。
- 不要因為訊息的 `origin` 是字串 `"null"` 就接受它。位於沒有 `allow-same-origin` 的沙箱化 `iframe` 中的文件具有[不透明來源（opaque origin）](https://html.spec.whatwg.org/multipage/browsers.html#sandboxed-origin-browsing-context-flag)，會被序列化為 `"null"`，而任何網站都可以建立這樣的框架。如果您需要接收來自您所建立的沙箱化框架的訊息，請改為檢查 [`event.source`](https://developer.mozilla.org/en-US/docs/Web/API/MessageEvent/source) 是否為該框架的 `contentWindow`。這識別的是框架，而不是其中的文件：框架導覽時，其 [`WindowProxy`](https://html.spec.whatwg.org/multipage/nav-history-apis.html#windowproxy) 維持不變，因此請將其訊息視為不受信任的資料，且不要僅依據 `event.source` 就授予敏感動作。
- 如果您需要嵌入外部內容／不受信任的小工具（gadget）並允許使用者控制的腳本（高度不建議），請查看[沙箱化框架](HTML5_Security_Cheat_Sheet.md#sandboxed-frames)的相關資訊。

### 跨來源資源共用

- 驗證傳給 `XMLHttpRequest.open` 的 URL。目前的瀏覽器允許這些 URL 跨網域；此行為可能導致遠端攻擊者進行程式碼注入。請特別留意絕對 URL。
- 確保回應 `Access-Control-Allow-Origin: *` 的 URL 不包含任何敏感內容，或可能協助攻擊者進行後續攻擊的資訊。只在需要跨網域存取的特定 URL 上使用 `Access-Control-Allow-Origin` 標頭。不要對整個網域使用該標頭。
- 只在 `Access-Control-Allow-Origin` 標頭中允許選定、受信任的網域。優先允許特定網域，而不是封鎖或允許任何網域（不要使用 `*` 萬用字元，也不要未經任何檢查就盲目回傳 `Origin` 標頭的內容）。
- 請記住，CORS 並不能防止所請求的資料流向未經授權的位置。伺服器仍須執行一般的 [CSRF](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md) 防範。
- 雖然 [Fetch Standard](https://fetch.spec.whatwg.org/#http-cors-protocol) 建議使用 `OPTIONS` 動詞的預檢（pre-flight）請求，但目前的實作可能不會執行此請求，因此「一般」（`GET` 與 `POST`）請求必須自行執行所有必要的存取控制。
- 捨棄透過純 HTTP 收到、但來源為 HTTPS 的請求，以防止混合內容（mixed content）錯誤。
- 不要只依賴 Origin 標頭來做存取控制檢查。瀏覽器在 CORS 請求中一定會送出這個標頭，但在瀏覽器之外它可能被偽造。應使用應用層協定來保護敏感資料。

### WebSockets

- 請參閱 [WebSocket Security Cheat Sheet](WebSocket_Security_Cheat_Sheet.md) 以了解 WebSocket 專屬的防護措施。

### Server-Sent Events

- 驗證傳給 `EventSource` 建構子的 URL。[跨來源連線使用 CORS](https://html.spec.whatwg.org/multipage/server-sent-events.html#dom-eventsource)，並需要事件串流伺服器的許可。
- 如前所述，請將訊息（`event.data`）當成資料處理，絕不要把內容當成 HTML 或腳本程式碼求值。
- 一律檢查訊息的來源屬性（`event.origin`），確保訊息來自受信任的網域。請使用允許清單的做法。

## 儲存 API

### 本地儲存（Local Storage）

- 也稱為離線儲存（Offline Storage）、Web Storage。底層的儲存機制可能因不同的使用者代理程式（user agent）而異。換句話說，對於儲存該資料的機器擁有本機權限的使用者，可以繞過您的應用程式所要求的任何驗證。因此，建議避免在本地儲存中存放任何假設有驗證保護的敏感資訊。
- 由於瀏覽器的安全保證，在存取資料時不假設有驗證或授權的情況下，使用本地儲存是適當的。
- 如果不需要持久儲存，請使用 sessionStorage 物件，而不是 localStorage。sessionStorage 物件僅供該視窗／分頁使用，直到視窗關閉為止。
- 單一一個[跨站腳本攻擊](https://owasp.org/www-community/attacks/xss/)就能用來竊取這些物件中的所有資料，所以再次建議不要在本地儲存中存放敏感資訊。
- 單一一個[跨站腳本攻擊](https://owasp.org/www-community/attacks/xss/)也能用來把惡意資料載入這些物件，所以不要認為其中的物件是受信任的。
- 請特別留意 HTML5 頁面中實作的「localStorage.getItem」與 setItem 呼叫。這有助於偵測開發者何時建構出把敏感資訊放入本地儲存的解決方案；如果錯誤地假設該資料有驗證或授權，這可能是嚴重的風險。
- 不要把工作階段識別碼儲存在本地儲存中，因為 JavaScript 隨時都能存取該資料。Cookie 可以透過 `httpOnly` 旗標降低這項風險。
- 無法像 HTTP Cookie 的 path 屬性那樣，將物件的可見範圍限制在特定路徑，每個物件都在同一來源內共用，並由同源政策（Same Origin Policy）保護。請避免在同一個來源上託管多個應用程式，否則它們都會共用同一個 localStorage 物件，請改用不同的子網域。

### 用戶端資料庫

- Web SQL Database 已於 2010 年被 W3C 棄用，並且**已從所有主流瀏覽器移除**：Chromium 在 119 版（2023 年 10 月）移除支援，而 Safari/Firefox 從未為第三方來源提供此功能。請勿使用 Web SQL。如果您確實需要在瀏覽器中使用 SQL 介面，建議執行嵌入式引擎，例如官方的 [SQLite WebAssembly 版本（`sqlite-wasm`）](https://sqlite.org/wasm/doc/trunk/about.md)，並以 IndexedDB 或 Origin Private File System（OPFS）作為持久化的後端。
- 目前用戶端結構化儲存的標準是 **[IndexedDB](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API)**，這是一種具交易功能的鍵值儲存，自 2015 年起成為 W3C Recommendation，並受所有常青（evergreen）瀏覽器支援。
- 底層儲存機制因使用者代理程式與作業系統而異。能存取瀏覽器設定檔的使用者或行程，可以讀取或修改所儲存的資料；不要假設 IndexedDB 提供機密性。避免在其中存放工作階段權杖、憑證或其他機密。如果敏感資料必須儲存在本機，請針對裝置存取的威脅設計加密與金鑰管理。不可匯出的（non-extractable）`CryptoKey` 會限制 Web Crypto 的匯出操作，但[無法保證所持久化的金鑰不被裝置存取，也無法防止惡意腳本使用該金鑰](https://www.w3.org/TR/webcrypto/#security-developers)。
- 單一一個[跨站腳本攻擊](https://owasp.org/www-community/attacks/xss/)弱點就能讀取或寫入 IndexedDB 中的任何資料；讀取時請將其內容視為不受信任的輸入。
- 對來自 IndexedDB 的資料，套用與來自網路的資料相同的輸入驗證與輸出編碼規則。

## 地理位置

- [Geolocation API](https://www.w3.org/TR/2021/WD-geolocation-20211124/#security) 要求使用者代理程式在計算位置之前先徵求使用者的許可。這項決定是否被記住或如何被記住，因瀏覽器而異。有些使用者代理程式要求使用者再次造訪頁面，才能關閉「不經詢問就取得使用者位置」的功能，所以基於隱私考量，建議在呼叫 `getCurrentPosition` 或 `watchPosition` 之前，先要求使用者輸入。

## Web Workers

- 允許 Web Workers 使用 `XMLHttpRequest` 物件執行同網域與跨來源資源共用的請求。請參閱本 Cheat Sheet 的相關章節，以確保 CORS 安全。
- 雖然 Web Workers 無法存取呼叫端頁面的 DOM，但惡意的 Web Workers 可能使用過多的 CPU 進行運算，導致阻斷服務狀況，或濫用跨來源資源共用以進行進一步利用。請確保所有 Web Workers 腳本中的程式碼都不是惡意的。不要允許從使用者提供的輸入建立 Web Worker 腳本。
- 驗證與 Web Worker 交換的訊息。不要嘗試交換 JavaScript 片段來求值，例如透過 `eval()`，因為這可能引入[基於 DOM 的 XSS](DOM_based_XSS_Prevention_Cheat_Sheet.md) 弱點。

## Tabnabbing

這個攻擊在這篇[文章](https://owasp.org/www-community/attacks/Reverse_Tabnabbing)中有詳細說明。

總結來說，它是指新開啟的頁面可透過 **opener** JavaScript 物件實例所暴露的反向連結，對父頁面的內容或位置進行操作的能力。

它適用於使用 `target` 屬性／指令來指定[目標載入位置](https://www.w3schools.com/tags/att_a_target.asp)的 HTML 連結或 JavaScript `window.open` 函式，該位置不會取代目前的位置，之後並讓目前的視窗／分頁可被存取。

為了防止這個問題，可採取下列做法：

切斷父頁面與子頁面之間的反向連結：

- 對於 HTML 連結：
    - 若要切斷這個反向連結，請在用來建立從父頁面到子頁面連結的標籤上加入屬性 `rel="noopener"`。這個屬性值會切斷連結，但依瀏覽器而定，仍會讓 referrer 資訊出現在對子頁面的請求中。
    - 若要同時移除 referrer 資訊，請使用這個屬性值：`rel="noopener noreferrer"`。
- 對於 JavaScript 的 `window.open` 函式，請在 `window.open` 函式的 [windowFeatures](https://developer.mozilla.org/en-US/docs/Web/API/Window/open) 參數中加入值 `noopener,noreferrer`。

由於上述元素在不同瀏覽器之間的行為有所不同，無論是使用 HTML 連結或 JavaScript 來開啟視窗（或分頁），請使用以下設定以最大化跨瀏覽器的支援：

- 對於 [HTML 連結](https://www.scaler.com/topics/html/html-links/)，請在每個連結加入屬性 `rel="noopener noreferrer"`。
- 對於 JavaScript，請使用這個函式來開啟視窗（或分頁）：

```javascript
function openPopup(url, name, windowFeatures = "") {
  const features = ["noopener", "noreferrer", windowFeatures]
    .filter(Boolean)
    .join(",");
  window.open(url, name, features);
}
```

- 在應用程式傳送的每個 HTTP 回應中加入 HTTP 回應標頭 `Referrer-Policy: no-referrer`（[Header Referrer-Policy 資訊](https://owasp.org/www-project-secure-headers/)）。此設定可確保頁面發出的請求不會附帶任何 referrer 資訊。

相容性矩陣：

- [noopener](https://caniuse.com/#search=noopener)
- [noreferrer](https://caniuse.com/#search=noreferrer)
- [referrer-policy](https://caniuse.com/#feat=referrer-policy)

## 沙箱化框架

- 對不受信任的內容，使用 `iframe` 的 `sandbox` 屬性。
- `iframe` 的 `sandbox` 屬性會對 `iframe` 內的內容啟用限制。設定 `sandbox` 屬性時，以下限制會生效：
    1. 所有標記（markup）都被視為來自唯一的來源。
    2. 所有表單與腳本皆被停用。
    3. 所有連結都被禁止以其他瀏覽情境（browsing context）為目標。
    4. 所有會自動觸發的功能皆被封鎖。
    5. 所有外掛程式（plugin）皆被停用。

可以使用 `sandbox` 屬性的值，對 `iframe` 的能力進行[細粒度控制](https://html.spec.whatwg.org/multipage/iframe-embed-object.html#attr-iframe-sandbox)。

- 在不支援此功能的舊版使用者代理程式中，這個屬性會被忽略。請將此功能作為額外的一層保護，或檢查瀏覽器是否支援沙箱化框架，並僅在支援時才顯示不受信任的內容。
- 除了這個屬性之外，為了防止點擊劫持（Clickjacking）攻擊與未經請求的框架嵌入，建議使用值為 `DENY` 或 `SAMEORIGIN` 的 `X-Frame-Options` 標頭，或 CSP 的 `frame-ancestors` 指令（請參閱 [Clickjacking Defense Cheat Sheet](Clickjacking_Defense_Cheat_Sheet.md)）。瀏覽器會[忽略任何其他的 `X-Frame-Options` 值](https://html.spec.whatwg.org/multipage/speculative-loading.html#the-x-frame-options-header)，包括 `same-origin`，並允許頁面被嵌入框架。不建議使用其他解決方案，例如 framebusting `if(window!==window.top) { window.top.location=location;}`。

## 憑證與個人識別資訊（PII）輸入提示

表單屬性提供輸入與自動填入的提示；它們並不保證瀏覽器會避免儲存敏感值。

對於不適合自動填入的敏感欄位，`autocomplete="off"` 會要求瀏覽器不要記住或預先填入該值。然而，[瀏覽器仍可能提供儲存並自動填入登入憑證](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Attributes/autocomplete#description)。請勿將這個屬性視為在共用電腦上防止憑證被重複使用的保護措施。

```html
<input type="text" spellcheck="false" autocomplete="off" autocorrect="off" autocapitalize="off">
```

這些屬性可以調整輸入輔助功能，但不會強制執行不儲存的政策：

- `spellcheck="false"`
- `autocomplete="off"`
- `autocorrect="off"`
- `autocapitalize="off"`

## 離線應用程式

- HTML5 Application Cache（`<html manifest="...">` 與 `.appcache` 檔案）已**從所有主流瀏覽器移除**（Firefox 85、Chrome 93）。新應用程式請勿使用它，並將任何剩餘的使用方式遷移到搭配 [Cache API](https://developer.mozilla.org/en-US/docs/Web/API/Cache) 的 **Service Workers**。
- Service Workers 在獨立、可由腳本控制的執行緒上執行，並攔截已註冊範圍（scope）的網路請求。由於它們可以透明地提供快取的回應，因此具有重大的安全影響：
    - 只從您自己的來源註冊 Service Workers，並且**只透過 HTTPS 提供 worker 腳本**，檔名使用有助於繞過長期快取的名稱（例如 `sw.<hash>.js`）。
    - 驗證 Service Worker 的範圍受到限制（使用 `scope` 選項或 `Service-Worker-Allowed` 回應標頭），讓被入侵的 worker 無法攔截不相關的路徑。
    - 惡意或被入侵的 Service Worker 可以攔截它所控制的頁面發出的請求。請建立有文件記載的復原流程，以[更新或取消註冊該 worker](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API)，並移除受影響的快取。讓快取資料過期並不會取消註冊 worker。
    - 不要把包含敏感資料的回應放入 Cache API。[`Cache` 不遵循 HTTP 快取標頭，且項目不會自動過期](https://developer.mozilla.org/en-US/docs/Web/API/Cache)；service worker 程式碼必須明確排除這些回應，並刪除任何已儲存的敏感項目。請繼續傳送 `Cache-Control: no-store` 來控制 HTTP 快取。

## 漸進增強與優雅降級的風險

- 現在的最佳實務是判斷瀏覽器支援的能力，並僅針對不被直接支援的能力以替代方案加以擴充。不要退回使用過時的瀏覽器外掛程式——Adobe Flash Player 已於 2020 年 12 月 31 日終止支援，並已從所有瀏覽器移除；Java applet、Silverlight 與 ActiveX 同樣不受支援。原生的 HTML5（`<video>`、`<audio>`、`<canvas>`、WebAssembly）涵蓋了這些過去的使用情境。

## 用於增強安全性的 HTTP 標頭

請參閱 [OWASP Secure Headers](https://owasp.org/www-project-secure-headers/) 專案，以取得應用程式為了在瀏覽器層級啟用防禦而應使用的 HTTP 安全標頭清單。

## 參考資料

- [MDN: Window.postMessage() security concerns](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage)
- [MDN: IndexedDB API](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API)
