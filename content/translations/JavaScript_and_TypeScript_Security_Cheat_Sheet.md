# JavaScript 與 TypeScript 安全 Cheat Sheet

## 簡介

本 Cheat Sheet 列出適用於 JavaScript 與 TypeScript 的安全開發實務，涵蓋這個語言所執行的各種環境：瀏覽器、混合式應用程式、伺服器端 Node.js，以及任何其他實作了該語言的執行環境（[MDN JavaScript](https://developer.mozilla.org/en-US/docs/Web/JavaScript)）。內容包括語言層級的陷阱（動態程式碼執行、原型污染、正規表示式）、用戶端的 sink，以及 TypeScript 特有的虛假信心。對用戶端與伺服器端同樣有效的規則只在此處說明一次；後端與執行環境的強化則留在 [Node.js Security Cheat Sheet](Nodejs_Security_Cheat_Sheet.md)，本文以連結指向它，而不重複內容。

## 相關 Cheat Sheet（頂層連結）

- [Node.js Security Cheat Sheet](Nodejs_Security_Cheat_Sheet.md) - 後端與執行環境的指引。
- [Cross Site Scripting Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md) - 依情境區分的輸出編碼規則。
- [DOM based XSS Prevention Cheat Sheet](DOM_based_XSS_Prevention_Cheat_Sheet.md) - 用戶端 XSS 的 sink 與來源。
- [Third Party JavaScript Management Cheat Sheet](Third_Party_Javascript_Management_Cheat_Sheet.md) - 管理外部指令碼。
- [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md) - TLS 設定。
- [OWASP Cheat Sheet Series 索引](https://cheatsheetseries.owasp.org/) - 從這裡開始瀏覽完整目錄。

## 危險的語言功能

### `eval`、`Function` 與 `with`

絕不要用字串組出程式碼。請參閱 [MDN 對 eval 的指引](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/eval)。`eval` 與 `new Function` 會以目前執行環境的權限執行任意程式碼，因此任何受攻擊者影響的輸入只要傳到它們，就是程式碼注入（[CWE-94](https://cwe.mitre.org/data/definitions/94.html)）。在瀏覽器中，`setTimeout` 與 `setInterval` 若傳入字串引數，會透過隱含的 `eval` 以同樣方式編譯該字串。

- 用 `JSON.parse` 解析資料，絕不要用 `eval`。
- 以靜態的函式對照表取代動態分派，而不要用名稱來組出呼叫。
- 不要使用 `with` 陳述式。它會讓作用域（scope）難以預測，在嚴格模式中被禁止，並且會阻礙引擎最佳化。
- 以 `no-eval`、`no-implied-eval` 與 `no-new-func` 這些 lint 規則進行靜態強制。
- 在瀏覽器中，以強制執行的 Content Security Policy 阻擋字串編譯，其 `script-src` 指令（或作為後備的 `default-src`）必須同時省略 `'unsafe-eval'` 與 `'trusted-types-eval'`。僅回報（report-only）的政策不會阻擋執行（[CSP `EnsureCSPDoesNotBlockStringCompilation`](https://w3c.github.io/webappsec-csp/#can-compile-strings)）。
- CSP 是瀏覽器端的控制措施，不適用於伺服器端執行環境，因此 lint 規則在各處仍是主要的強制手段。

### 惡意正規表示式（ReDoS）

巢狀量詞（例如 `(a+)+`）以及重複的歧義選擇（例如 `^(a|aa)*$`），可能讓比對在精心構造的輸入上耗費指數時間，消耗 CPU，並可能阻塞執行中的執行緒或事件迴圈（event loop）（[CWE-1333](https://cwe.mitre.org/data/definitions/1333.html)）。某個模式是否真的可被利用，取決於周圍的運算式與導致失敗的輸入，而不只是被量化的群組。

- 對電子郵件、URL 與類似的輸入，優先使用經過充分測試的驗證器，而不是手寫的模式。
- 讓模式保持線性：避免巢狀量詞，以及對相同字元的歧義選擇。
- 在比對之前先限制不受信任輸入的長度，並且在輸入不符合時直接拒絕，而不是進行清理（sanitize）。
- 關於攻擊機制與偵測工具，請參閱 [OWASP ReDoS 指引](https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS)；以線性時間的模式作為主要控制，並以輸入長度上限作為縱深防禦。

### 嚴格模式

請提供 ES 模組（預設為嚴格模式）或宣告 `'use strict'`，如 [MDN 嚴格模式文件](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Strict_mode)所述。嚴格模式會把無聲的錯誤變成例外：對未宣告變數賦值會拋出錯誤、一般函式中的 `this` 維持 `undefined` 而不是變成全域物件，而且 `with` 會被拒絕。它無法解決注入、XSS 或原型污染；請把它視為基本衛生，而不是安全邊界。

## 物件與屬性安全（包含原型污染）

當攻擊者可控制的鍵（例如 `__proto__`、`constructor` 或 `prototype`）進入遞迴合併或路徑設定函式，並修改物件的原型時，就會發生原型污染（[CWE-1321](https://cwe.mitre.org/data/definitions/1321.html)）。這可能改變繼承自該原型之物件的行為。這裡只列出 JavaScript 特有的重點；完整的防護指引在專門的 [Prototype Pollution Prevention Cheat Sheet](Prototype_Pollution_Prevention_Cheat_Sheet.md)。

- 絕不要把不受信任的輸入傳給遞迴合併或 `set-by-path` 輔助函式，並且在寫入之前拒絕 `__proto__`、`constructor` 與 `prototype` 這些鍵片段。
- 對不受信任的字典鍵，使用搭配 `set`、`get` 與 `has` 的 `Map`，讓項目與物件屬性分開（[MDN 原型污染防禦](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/Prototype_pollution#use_map_and_set_instead)）。如果必須使用物件，請以 `Object.create(null)` 建立，使其沒有原型。
- 在使用之前，先以結構描述（schema）驗證解析或複製而來的不受信任資料，並且先移除 `__proto__` 鍵：`Object.assign` 會透過原型的 setter 套用它們而改變目標的原型，而展開運算（spread）則會無聲地建立一個自有屬性。

## DOM Sink 與輸出情境

把攻擊者可控制的字串注入到 HTML、指令碼或 URL 情境中，就是跨站指令碼攻擊（XSS）（[CWE-79](https://cwe.mitre.org/data/definitions/79.html)）。依情境的編碼請遵循 [Cross Site Scripting Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)，用戶端的來源與 sink 則請遵循 [DOM based XSS Prevention Cheat Sheet](DOM_based_XSS_Prevention_Cheat_Sheet.md)。

- 以 `textContent` 與 `createElement` 建立 DOM，而不是使用 `innerHTML` 或 `insertAdjacentHTML`。
- 當必須渲染 HTML 時，使用持續維護的允許清單式清理器（sanitizer）進行清理，並強制啟用 [Trusted Types](https://w3c.github.io/trusted-types/dist/spec/)，且不設寬鬆的預設政策。
- 框架的自動跳脫機制有明確的繞過方式，絕不可對其傳入不受信任的輸入：React 的 `dangerouslySetInnerHTML`、Vue 的 `v-html`，以及 Angular 的 `bypassSecurityTrustHtml` 與其同類 API。

## 非同步錯誤處理、訊息傳遞與來源檢查

並非每個 promise 失敗都是缺陷。*預期中的*失敗屬於函式契約的一部分，例如查詢不存在的鍵而回傳 `null`，或解析格式錯誤的輸入而拋出例外；請在由呼叫端決定如何處理的地方處理它，在 `await` 外加上 `try`/`catch`，或在鏈的最後一環加上 `.catch`，並回傳具型別的結果或有文件記載的錯誤。*未處理的*拒絕（unhandled rejection）則是沒有附加任何處理器的 promise 被拒絕，因此失敗會越過呼叫點向外傳播，通常是個 bug：瀏覽器會在主控台回報並觸發 `unhandledrejection` 事件，而 Node.js 的行為則取決於其未處理拒絕的模式，可能會終止程序（[MDN promise 拒絕事件](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Using_promises#promise_rejection_events)）。請讓 promise 鏈保持扁平並加上最後的錯誤處理器，使真正意外的拒絕保持可見，且不要以空的 `catch` 將其靜音。伺服器端的細節在 [Node.js Security Cheat Sheet](Nodejs_Security_Cheat_Sheet.md)，此處不再重複。

對於 `postMessage`，接收端必須以明確的允許清單驗證 `event.origin`，在預期有對話對象時檢查 `event.source`，並在據以行動之前，依預期的結構描述驗證 `event.data`。傳送端必須傳入精確的 `targetOrigin`，對敏感資料絕不要使用 `"*"`（[MDN postMessage](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage)）。在設計允許的情況下，優先使用範圍狹窄的 `MessageChannel` 連接埠，而非廣播式訊息傳遞。

## TypeScript 特有的注意事項

型別在執行階段會被抹除，因此單靠 TypeScript 無法對惡意或格式錯誤的呼叫者強制任何事情。

- 把 `any` 視為每道檢查中的漏洞。對於型別未知的值，`unknown` 是安全的預設，因為它強迫你在使用前先縮窄型別，而 `any` 則會對該值停用型別檢查（[TypeScript Handbook: `unknown`](https://www.typescriptlang.org/docs/handbook/2/functions.html#unknown)）。
- 型別斷言（`as`）與非空斷言（`!`）只是讓編譯器閉嘴，並不會改變執行階段的值；不要把它們用在不受信任的資料上。
- 在 `tsconfig.json` 中啟用 `strict`（在負擔得起時再加上 `noUncheckedIndexedAccess`），以抓出自己程式碼中意外的不安全之處。它是程式碼品質的控制措施，而不是信任邊界。
- 在每個信任邊界（網路回應、`postMessage` 負載、儲存空間讀取），以執行階段的結構描述驗證器進行驗證。經過驗證的型別應該源自結構描述，而不是另一份平行手寫的介面。

## Lint 與相依套件工具

- 使用 [`typescript-eslint`](https://typescript-eslint.io/) 的建議規則集，加上 `no-eval`、`no-implied-eval` 與 `no-new-func` 來進行 lint。保持相依套件更新，使新規則得以套用。
- 以 lockfile 鎖定版本、審查相依套件的變更，並監控安全公告。前端相依套件審查的細節與 [Node.js Security Cheat Sheet](Nodejs_Security_Cheat_Sheet.md) 有所重疊。
- 對於從 CDN 載入的第三方指令碼，請依據 [Third Party JavaScript Management Cheat Sheet](Third_Party_Javascript_Management_Cheat_Sheet.md)，鎖定 Subresource Integrity 雜湊，並搭配 `crossorigin` 的處理。

## 參考資料

- [MDN: Window.postMessage](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage)
- [TypeScript Handbook: unknown](https://www.typescriptlang.org/docs/handbook/2/functions.html#unknown)
- [W3C Trusted Types](https://w3c.github.io/trusted-types/dist/spec/)
