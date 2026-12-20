# Next.js 資安 Cheat Sheet

## 簡介

關於底層的執行階段與機密處理，請參閱 [Node.js Security Cheat Sheet](Nodejs_Security_Cheat_Sheet.md) 與 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)。

Next.js 應用程式有多個伺服器進入點，並且可以在伺服器／用戶端邊界的兩側算繪（render）或快取資料。該框架的[驗證指引](https://nextjs.org/docs/app/guides/authentication)建議把授權放在靠近資料來源的地方，而不是依賴路由或使用者介面的檢查。

請把這些原則套用到相關的框架層面：

- 為每個伺服器進入點分類，並依其對象與影響，強制執行適當的控制。
- 只回傳瀏覽器有權接收、且應用程式需要的資料。
- 每個快取決策都要納入預期的對象（audience）。
- 把路由與圖片設定視為與資安相關的程式碼。
- 直接呼叫進入點來測試控制措施，而不透過使用者介面。

本文涵蓋 App Router 與 Pages Router。一般的 JavaScript、驗證、跨站腳本攻擊（XSS）、跨站請求偽造（CSRF）與伺服器端請求偽造（SSRF）指引，以連結方式提供，不在此重複。

## 分類並保護伺服器端進入點

Next.js 應用程式有多個伺服器進入點。在其中一個進行的檢查，並不能保護另一條可獨立呼叫的路徑。對於受保護的操作，請在每條相關路徑都必須經過的邊界上強制執行授權。[Next.js Data Security 指南](https://nextjs.org/docs/app/guides/data-security#data-access-layer)建議使用僅限伺服器端的資料存取層（Data Access Layer，DAL），由它執行授權並回傳最精簡的資料傳輸物件（Data Transfer Object，DTO）。當所有受保護的路徑必然會經過時，等效的服務層政策執行點或資料庫控制，也可以提供這個邊界。

| 進入點 | 安全的使用方式 |
|-------------|------------|
| Proxy（Next.js 16+ 中的 `proxy.ts`；已棄用的 `middleware.ts` 在遷移期間仍可使用） | 用於樂觀式（optimistic）重新導向與請求過濾。不要讓它成為唯一的授權層。 |
| Server Action | 把每個可到達的 action 視為用戶端可呼叫的 POST 進入點。先驗證輸入，然後在操作受保護時套用驗證與資源授權。 |
| Route Handler（`route.ts`）或 Pages API Route（`pages/api`） | 把它視為有明確對象的 HTTP 端點。套用適合公開端點、已驗證 API、服務端點或 webhook 的控制措施。 |
| Server Component、頁面或資料載入器 | 在讀取受保護資料之前先授權。回傳精簡的 DTO，而不是資料庫紀錄。 |
| Layout 或 Client Component | Layout 可以在算繪時強制執行存取控制，但它無法保護可獨立呼叫的子代。Client Component 的檢查只控制使用者介面顯示什麼。 |

### 不要只依賴 Proxy 或中介層（middleware）

Proxy 可以及早把未驗證的使用者重新導向，但它的 `matcher` 可能遺漏某條路由，而且路由的變更可能悄悄地讓某個操作脫離其涵蓋範圍。Next.js 明確表示 [Proxy 不應該是唯一的防線](https://nextjs.org/docs/app/guides/authentication#optimistic-checks-with-proxy-optional)。請在 handler 或資料來源再次對受保護的操作進行授權。

這也是對抗框架缺陷的防禦。[CVE-2025-29927](https://github.com/vercel/next.js/security/advisories/GHSA-f82v-jwr5-mffw) 讓受影響的自行代管（self-hosted）Next.js 版本，能夠繞過只在 middleware 中實作的授權。請修補框架，但也要把授權保留在路由層之後，使單一的繞過不會暴露資料。

### 把 Server Actions 當作端點來保護

應用程式所參照的 Server Action，可以獨立於算繪其表單的頁面，接收來自用戶端的 POST。只在受保護的頁面上算繪表單，並不會對該 action 請求進行驗證。Next.js 記載了[頁面層級的驗證不會延伸到 Server Action](https://nextjs.org/docs/app/guides/data-security#authentication-and-authorization)。

把每個 action 分類為公開或受保護，然後套用相關的控制措施：

- 把所有引數都當作不受信任的輸入進行驗證。
- 對於受保護的 action，在伺服器端取得目前的驗證情境，而不是接受其引數中的身分宣稱。
- 對正在讀取或變更的確切受保護物件檢查權限；把用戶端提交的使用者或租戶識別碼視為選擇器（selector），而不是授權證明。
- 只回傳已授權的結果欄位，因為 Server Action 的回傳值會被序列化後送到用戶端。
- 對成本高或影響大的操作，套用速率限制或更強的重新驗證。

Next.js 會把請求的 `Origin` 與主機進行比對，以處理 Server Action。當受信任的代理需要額外的來源時，請讓 [`serverActions.allowedOrigins`](https://nextjs.org/docs/app/api-reference/config/next-config-js/serverActions#allowedorigins) 保持精簡。在自行代管的部署中，確保只有受信任的基礎設施能建立應用程式所看到的標準 `Host` 或 `X-Forwarded-Host` 值。一則[歷史上的 Server Action SSRF 公告](https://github.com/vercel/next.js/security/advisories/GHSA-fr5h-rqp8-mj6g)（已在 Next.js 14.1.1 修正），說明了為什麼修補與可信任的主機處理兩者都很重要。這個內建的 Origin 檢查，並不能取代驗證、授權，或 [CSRF Prevention Cheat Sheet](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md) 中的一般控制措施。

### 分別保護 Route Handlers 與 Pages API Routes

保護頁面並不會保護提供相關資料的 Route Handler 或 API Route。Next.js 指出要把 [Route Handler 視為面向公眾的 API 端點](https://nextjs.org/docs/app/guides/authentication#route-handlers)。請為每個 handler 的對象分類：刻意公開的端點可能需要輸入驗證與濫用控制，webhook 可能要驗證簽章，而受保護的 API 則需要適用的驗證，加上 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md) 中的物件層級或租戶層級授權。

不要因為只有 Server Component 會呼叫某個 handler，就推斷它是私有的。如果沒有瀏覽器、服務、webhook 或外部用戶端需要這個 HTTP API，就直接從 Server Component 呼叫 DAL，並移除多餘的進入點。

### 把 Draft Mode 當作特權狀態變更來保護

如果應用程式使用 Draft Mode，請把啟用它的 handler 視為受保護的進入點。對 `await draftMode()` 回傳的值呼叫 `enable()` 會設定 `__prerender_bypass` cookie；它本身並不會驗證呼叫者，也不會驗證密鑰。[Draft Mode 指南](https://nextjs.org/docs/app/guides/draft-mode)建議在啟用該模式之前，先驗證共用密鑰，並確認所請求的內容確實存在。

- 驗證 CMS 或其他呼叫者，並在適合採用共用密鑰整合時，使用高熵（high-entropy）的密鑰。
- 在啟用 Draft Mode 之前，依據受信任的內容來源驗證任何被請求的內容識別碼。
- 重新導向到由該來源回傳、由伺服器建立的路徑，而不是直接導向不受信任的查詢參數。
- 測試未驗證的呼叫者無法取得 `__prerender_bypass` cookie，也無法利用 Draft Mode 進入點暴露未發布的內容。

## 控管傳入瀏覽器的資料

只在伺服器上執行的程式碼，仍然可能把它的回傳值送到瀏覽器。App Router 會[序列化傳給 Client Component 的值](https://nextjs.org/docs/app/guides/data-security#passing-data-from-server-to-client)，而 Pages Router 則會在初始 HTML 中暴露頁面的 props。[Pages Router 文件](https://nextjs.org/docs/pages/building-your-application/data-fetching/get-server-side-props#behavior)警告，`getServerSideProps` 的值對用戶端是可見的。

- 建構明確的 DTO，只包含瀏覽器有權接收的欄位。在資料來源只選取所需的欄位，可提供額外的縱深防禦。
- 不要只因為 ORM 紀錄、工作階段物件或設定可用，就傳遞它們。不要把機密傳給 Client Component。任何刻意送到瀏覽器的權杖，都必須有狹窄的範圍，並視為已暴露；設定必須明確分類為公開。
- 讓 Server Action 的回傳值保持已授權且精簡；伺服器端函式並不會讓它回傳的值變成機密。
- 把 `getStaticProps`、`getServerSideProps` 與 [`getInitialProps`](https://nextjs.org/docs/pages/api-reference/functions/get-initial-props) 在 `props` 中回傳的值，視為該頁面的瀏覽器可見。
- 只有在環境變數的值刻意要公開時，才為它加上 `NEXT_PUBLIC_` 前綴。依據 [Next.js 環境變數指南](https://nextjs.org/docs/app/guides/environment-variables#bundling-environment-variables-for-the-browser)，該值會被包含在用戶端 JavaScript 中。

在敏感模組中匯入 `server-only` 是有用的建置期防護，因為它能防止該模組被匯入 Client Component。但它無法阻止伺服器端程式碼明確地回傳敏感資料。React 的 taint API 可以再加一道防護，但 Next.js 把[污染標記（tainting）描述為縱深防禦](https://nextjs.org/docs/app/guides/data-security#tainting)，而不是取代資料塑形的做法。

對於瀏覽器算繪的 sink 以及 React 專屬的用戶端議題，請使用 [XSS Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md) 與 [DOM-based XSS Prevention Cheat Sheet](DOM_based_XSS_Prevention_Cheat_Sheet.md)。

## 依受眾劃分快取範圍

在快取回應或函式結果之前，先為其對象分類，例如公開、租戶範圍、使用者範圍、權限集合、語系、群組（cohort）或特定請求。快取項目不得被比資料所允許的對象更廣的對象重複使用。使用 `use cache` 時，Next.js 會把可序列化的引數與捕獲的閉包（closure）值納入[產生的快取鍵](https://nextjs.org/docs/app/api-reference/directives/use-cache#cache-keys)。當已驗證的使用者、租戶或其他對象維度會改變快取的值或已快取的授權決策時，請把它納入。如果內容在所有已授權的呼叫者之間都相同，且授權在回傳之前已另外強制執行，就不要只因身分不同而重複快取。

- 在回傳受保護的快取資料之前，建立並驗證所需的授權情境。視設計而定，這可能是使用者身分、服務身分或已驗證的能力（capability）。
- 只納入會改變快取值或已快取授權決策的已驗證維度，例如使用者 ID、租戶 ID、權限版本或語系。不要把原始 cookie 或 bearer 權杖當作快取鍵。
- 不要把特定使用者的資料放進沒有使用者專屬輸入的 `use cache` 函式中。
- 能在逐請求的應用程式授權之前就提供回應的快取，例如增量靜態再生（Incremental Static Regeneration，ISR）、`getStaticProps` 或共用的 CDN 快取，只能用於整個快取對象都可讀取的資料。Next.js 指出 [`getStaticProps` 的資料必須可公開快取](https://nextjs.org/docs/pages/building-your-application/data-fetching/get-static-props#when-should-i-use-getstaticprops)。
- 當每條回傳路徑都會授權存取，且快取鍵區分了每個內容變體時，伺服器端的資料或 `fetch` 快取可以保存由已授權的呼叫者共用的受保護內容。
- 不要對個人化的 `getServerSideProps` 回應加上共用的 `Cache-Control` 指令。
- 在授權或租戶變更之後，透過使失效受影響的鍵或標籤、在鍵中推進權限版本，或使用其他有界的到期策略，防止在過期的權限下被重複使用。

把快取失效視為一種變更能力。[`revalidatePath`](https://nextjs.org/docs/app/api-reference/functions/revalidatePath) 與 [`revalidateTag`](https://nextjs.org/docs/app/api-reference/functions/revalidateTag) 可以從伺服器進入點呼叫，而 [`updateTag`](https://nextjs.org/docs/app/api-reference/functions/updateTag) 僅限於 Server Action。要驗證並授權呼叫者，從已授權的物件推導失效的目標，或對照受限的、由應用程式擁有的路徑與標籤模式進行驗證，並對可從外部到達的失效 handler 套用濫用控制。刻意的全域清除，應該要求相對應的特權操作。

`use cache: private` 可以讀取請求時的值，但其結果會快取在瀏覽器的記憶體中，且仍會送到該瀏覽器。[該指令的文件](https://nextjs.org/docs/app/api-reference/directives/use-cache-private)並不會讓過於寬泛的資料變得可以安全回傳。

對於使用者、租戶或權限範圍的快取，請用具有不同權益的代表性身分進行測試：以身分 A 填滿快取，然後以身分 B 請求相同的路由與物件識別碼。在變更角色或租戶成員資格之後重複測試。這能抓到正向路徑的快取測試所抓不到的、缺少對象鍵的問題。

## 把 Next.js 設定視為資安程式碼

請以對待應用程式 handler 相同的謹慎程度，審查 `next.config.*`、Proxy matcher 與路由設定。Next.js 的 [rewrites 的作用像 URL 代理](https://nextjs.org/docs/app/api-reference/config/next-config-js/rewrites)，而且 matcher 的值可能流入目的地。

- 從固定的允許清單或由伺服器控制的登錄表解析外部 rewrite 的主機。不要讓不受信任的標頭、主機、cookie 或查詢擷取值來選擇上游的 scheme、authority 或連接埠。
- 對於受保護的目的地，確保直接請求無法繞過等效的驗證與授權。強制執行可以放在目的地，或放在其網路政策會阻擋直接存取的受信任閘道。Rewrite 只是遮蔽目的地 URL；它不會建立授權邊界。
- 不要讓不受信任的擷取值選擇外部重新導向的 scheme 或 authority。請使用 [Unvalidated Redirects and Forwards Cheat Sheet](Unvalidated_Redirects_and_Forwards_Cheat_Sheet.md) 驗證任何被插入的路徑或查詢元件。
- 定義應用程式能強制執行的每一項 `images.remotePatterns` 限制。Next.js 警告[省略的欄位意味著寬泛的萬用字元](https://nextjs.org/docs/app/api-reference/components/image#remotepatterns)；只有在使用情境需要，且信任模型已考量到更廣的匹配時，才允許連接埠、路徑名稱或查詢的變化。
- 除非經過審查的私有網路使用情境有需要，否則請保持 `images.dangerouslyAllowLocalIP` 為停用。Next.js 警告，啟用它可能讓使用者[存取內部網路上的內容](https://nextjs.org/docs/app/api-reference/components/image#dangerouslyallowlocalip)。請對任何伺服器端取用的目的地套用 [SSRF Prevention Cheat Sheet](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)。
- 讓 `serverActions.allowedOrigins` 限制在受信任的應用程式與代理來源。
- 除非營運上的需求足以證明有理由公開提供原始的瀏覽器 source map，否則請保持 [`productionBrowserSourceMaps`](https://nextjs.org/docs/app/api-reference/config/next-config-js/productionBrowserSourceMaps) 為停用。啟用它會讓 Next.js 產生並自動提供這些檔案。
- 使用適當的正式環境伺服器或轉接器（adapter），部署最佳化的正式建置。不要把 [`next dev`](https://nextjs.org/docs/app/api-reference/cli/next#next-dev-options)（它會啟用開發模式的熱重載與錯誤回報）當作正式服務對外暴露。

由環境變數組合而成的、與資安相關的設定，仍然是程式碼。請在啟動時對照允許清單驗證主機與來源，並在缺少必要值或值無效時採取失敗即封閉（fail closed）。使用適當的綱要、型別或範圍限制來驗證其他設定。

### 選擇與渲染模型相容的 CSP

請使用符合應用程式的腳本、樣式與第三方資源需求的 Content Security Policy（CSP）；一般的政策設計請參閱 [Content Security Policy Cheat Sheet](Content_Security_Policy_Cheat_Sheet.md)。Next.js 可以[在 Proxy 中產生全新的 nonce，並在算繪期間套用](https://nextjs.org/docs/app/guides/content-security-policy#nonces)。Nonce 必須不可預測，且每個回應都是唯一的；不要以會把它重複用於另一個回應的方式快取 HTML。

以 nonce 為基礎的 CSP 有架構上的代價：Next.js 要求動態算繪，會對那些頁面停用靜態最佳化與 ISR，且不支援搭配特定請求 nonce 的部分預先算繪（Partial Prerendering，PPR）。保留靜態算繪的應用程式，在其資源政策允許時，可以使用不含 nonce 的 CSP。不要只為了讓開發伺服器能運作，就用僅限開發用的指令（例如 `'unsafe-eval'`）削弱正式環境的政策。

## 驗證邊界

框架的控制措施需要直接的負向路徑測試。[Next.js 正式環境檢查清單](https://nextjs.org/docs/app/guides/production-checklist#security)建議在受保護的 Server Action 內部檢查授權，而不是依賴 Proxy、layout 或頁面。

- 盤點應用程式定義的 Server Action、Route Handler、Pages API Route、Draft Mode 進入點、伺服器端資料載入器、Proxy matcher、快取函式、快取失效的呼叫位置、rewrite、重新導向、CSP 設定、source map 設定與遠端圖片模式。為每一項分類其適用的對象與影響。
- 不先載入其頁面，直接呼叫 action 與 handler。對於受保護的操作，驗證適用的未驗證、未授權、錯誤擁有者與錯誤租戶的請求都會失敗。對於公開的操作，驗證預期的公開行為與濫用控制。
- 對於使用 Proxy 進行早期過濾的受保護路由族群，演練一條未被匹配或繞過 Proxy 的路徑，並證明 handler 或資料邊界仍會拒絕未授權的存取。
- 檢查適用的已算繪 HTML、React Server Component payload、Pages Router 資料回應與 Server Action 回應，找出應該只留在伺服器端的欄位。
- 對對象範圍的快取執行跨使用者與跨租戶測試，包括在權限變更與重新驗證之後。
- 直接呼叫 Draft Mode 與快取失效的 handler，並證明未授權的呼叫者無法啟用預覽狀態或使內容失效。
- 讓 Next.js 保持在受支援且已修補的版本。[CVE-2024-46982](https://github.com/vercel/next.js/security/advisories/GHSA-gp8f-8m3g-qvj9) 就是一個例子：受影響的 Pages Router 回應，即使應用程式的本意並非如此，仍可能被快取。

當新增應用程式進入點或快取卻沒有明確分類時，資安測試應該要失敗。手動維護的固定清單，可能因為與當初遺漏控制措施相同的原因而漏掉新檔案，因此在可行時，應從路由與原始碼樹推導出盤點清單。

## 參考資料

- [Next.js Authentication Guide](https://nextjs.org/docs/app/guides/authentication)
- [Next.js Data Security Guide](https://nextjs.org/docs/app/guides/data-security)
- [Next.js Proxy Reference](https://nextjs.org/docs/app/api-reference/file-conventions/proxy)
