# 跨站請求偽造（CSRF）防範 Cheat Sheet

## 簡介

[跨站請求偽造（Cross-Site Request Forgery，CSRF）](https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/06-Session_Management_Testing/05-Testing_for_Cross_Site_Request_Forgery)攻擊發生在惡意網站、電子郵件、部落格、即時訊息或程式，誘騙已通過驗證的使用者的網頁瀏覽器，在受信任的網站上執行非預期的動作。如果目標使用者已在該網站通過驗證，沒有防護的目標網站就無法區分合法授權的請求與偽造的已驗證請求。

由於瀏覽器的請求會自動包含所有 cookie（包括工作階段 cookie），除非使用適當的授權，否則這種攻擊就會成功；也就是說，目標網站的挑戰與回應機制並未驗證請求者的身分與權限。實際上，CSRF 攻擊會讓目標系統透過受害者的瀏覽器執行攻擊者指定的功能，而受害者並不知情（通常要等到未經授權的動作已經完成之後才會察覺）。

然而，成功的 CSRF 攻擊只能利用有弱點的應用程式所暴露的功能，以及使用者的權限。視使用者的憑證而定，攻擊者可以轉帳、變更密碼、進行未經授權的購買、提升目標帳號的權限，或執行該使用者被允許執行的任何動作。

簡而言之，應遵循下列原則來防禦 CSRF：

**重要：請記住，跨站指令碼（XSS）可以擊敗所有 CSRF 緩解技術！** 雖然跨站指令碼（XSS）弱點可以繞過 CSRF 保護，但對於依賴 cookie 進行驗證的網頁應用程式而言，CSRF 權杖仍然不可或缺。請考量用戶端與驗證方式，以決定在你的應用程式中最適合的 CSRF 保護方法。

- **關於如何防止 XSS 缺陷的詳細指引，請參閱 OWASP [XSS Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)。**
- **首先，檢查你的框架是否有[內建的 CSRF 保護](#built-in-or-existing-csrf-implementations)，如果有就使用它**
- **如果框架沒有內建的 CSRF 保護，請對所有會改變狀態的請求（在網站上造成動作的請求）加入 [CSRF 權杖](#token-based-mitigation)，並在後端驗證。**
- **如果你的軟體只針對現代瀏覽器，你可以依賴 [Fetch Metadata 標頭](#fetch-metadata-headers)，並搭配下述的後備選項，來封鎖跨站且會改變狀態的請求。**
- **有狀態（stateful）的軟體應使用[同步器權杖模式](#synchronizer-token-pattern)**
- **無狀態（stateless）的軟體應使用[雙重提交 cookie](#alternative-using-a-double-submit-cookie-pattern)**
- **如果以 API 為主的網站無法使用 `<form>` 標籤，可考慮[使用自訂請求標頭](#employing-custom-request-headers-for-ajaxapi)**
- **至少實作[縱深防禦緩解措施](#defense-in-depth-techniques)一節中的一項緩解措施**
- **[SameSite Cookie 屬性](#samesite-cookie-attribute)可用於工作階段 cookie**，但請小心不要為特定網域設定 cookie。這樣做會引入安全弱點，因為該網域的所有子網域都會共用該 cookie，如果某個子網域有 CNAME 指向不受你控制的網域，這特別會是個問題。
- **對於高度敏感的操作，可考慮實作[以使用者互動為基礎的保護](#user-interaction-based-csrf-defense)**
- **可考慮[使用標準標頭驗證來源](#using-standard-headers-to-verify-origin)**
- **不要將 GET 請求用於會改變狀態的操作。**
- **如果基於任何原因你必須這樣做，請保護那些資源免於 CSRF**

### 內建或既有的 CSRF 實作

在自行建構權杖或 Fetch-Metadata 實作之前，請先檢查你的框架或平台是否已提供可用的 CSRF 保護。內建的防禦通常比較理想，因為它們由框架作者維護，並降低了細微實作錯誤的風險。例如：

- .NET 可以使用[內建的保護](https://docs.microsoft.com/en-us/aspnet/core/security/anti-request-forgery?view=aspnetcore-2.1)，把權杖加到易受 CSRF 攻擊的資源上。如果你選擇使用這項保護，.NET 會讓你負責適當的設定（例如金鑰管理與權杖管理）。
- 從 [1.25](https://pkg.go.dev/net/http@go1.25) 起，Go 開發者可以依賴內建的 [CrossOriginProtection](https://pkg.go.dev/net/http@go1.25#CrossOriginProtection) 型別。它直接在標準函式庫中實作了基於 Fetch-Metadata 的 CSRF 防禦（包括驗證 Sec-Fetch-Site 與相關標頭）。

## 基於權杖的緩解措施

[同步器權杖模式](#synchronizer-token-pattern)是最受歡迎、也最被推薦的 CSRF 緩解方法之一。

### 同步器權杖模式

CSRF 權杖應在伺服器端產生，並且應該在每個使用者工作階段只產生一次，或每個請求產生一次。因為對於每個請求一個權杖的做法，攻擊者利用被竊取權杖的時間範圍極小，所以它們比每個工作階段一個權杖更安全。然而，使用每個請求一個權杖可能造成可用性方面的問題。

例如，瀏覽器的「上一頁」按鈕功能可能受到每個請求一個權杖的阻礙，因為上一頁可能包含已不再有效的權杖。在這種情況下，與上一頁的互動會在伺服器端造成 CSRF 誤判（false positive）的安全事件。如果採用每個工作階段一個權杖的實作，權杖在首次產生後，其值會儲存在工作階段中，並用於之後的每個請求，直到工作階段過期。

當用戶端發出請求時，伺服器端元件必須驗證該請求中權杖的存在與有效性，並將其與使用者工作階段中的權杖比對。如果請求中沒有找到該權杖，或所提供的值與使用者工作階段中的值不相符，就應該拒絕該請求。也應考慮採取其他動作，例如把該事件記錄為可能正在進行的 CSRF 攻擊。

CSRF 權杖應該：

- 每個使用者工作階段都是唯一的。
- 保密
- 不可預測（由[安全的方法](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html#secure-random-number-generation)產生的大型隨機值）。

CSRF 權杖能防止 CSRF，因為沒有 CSRF 權杖，攻擊者就無法對後端伺服器建立有效的請求。

#### 在同步模式中傳送 CSRF 權杖

CSRF 權杖可以作為回應內容（例如 HTML 或 JSON 回應）的一部分傳送給用戶端，然後再以表單提交時的隱藏欄位，或透過 AJAX 請求以自訂標頭值或 JSON 內容的一部分傳回伺服器。在同步模式中，不應將 CSRF 權杖放在 cookie 中傳送。CSRF 權杖絕不能洩漏在伺服器記錄或 URL 中。GET 請求可能在數個位置洩漏 CSRF 權杖，例如瀏覽器歷史記錄、記錄檔、會記錄 HTTP 請求第一行的網路工具，以及當受保護的網站連結到外部網站時的 Referer 標頭。

例如：

```html
<form action="/transfer.do" method="post">
<input type="hidden" name="CSRFToken" value="OWY4NmQwODE4ODRjN2Q2NTlhMmZlYWEwYzU1YWQwMTVhM2JmNGYxYjJiMGI4MjJjZDE1ZDZMGYwMGEwOA==">
[...]
</form>
```

由於帶有自訂標頭的請求會自動受同源政策（same-origin policy）的約束，透過 JavaScript 把 CSRF 權杖插入自訂的 HTTP 請求標頭，比在隱藏欄位的表單參數中加入 CSRF 權杖更安全。

### 替代方案：使用雙重提交 Cookie 模式

如果在伺服器上維護 CSRF 權杖的狀態有問題，你可以使用一種稱為雙重提交 Cookie（Double Submit Cookie）模式的替代技術。這項技術容易實作，而且是無狀態的。這項技術有不同的實作方式，其中_天真版（naive）_模式是最常使用的變體。

#### 簽章式雙重提交 Cookie（建議）

雙重提交 Cookie 模式最安全的實作是_簽章式雙重提交 Cookie（Signed Double-Submit Cookie）_，它明確地把權杖綁定到使用者已驗證的工作階段（例如工作階段 ID）。僅僅對權杖簽章而沒有綁定工作階段，只能提供最低限度的保護，仍然容易遭受 cookie 注入攻擊。務必將 CSRF 權杖明確地綁定到特定於該工作階段的資料。

如果權杖包含敏感資訊（例如工作階段 ID 或宣告），請務必搭配伺服器端的秘密金鑰使用雜湊式訊息驗證碼（Hash-based Message Authentication，HMAC）。這可以防止權杖偽造，同時確保完整性。在所有情況下，HMAC 都優於單純的雜湊，因為它能防範各種密碼學攻擊。如果情境需要權杖內容的機密性，則請改用經驗證的加密（authenticated encryption）。

##### 使用 HMAC CSRF 權杖

要產生 HMAC CSRF 權杖（搭配與工作階段相關的使用者值），系統必須具備：

- **一個隨每次登入工作階段而改變、與工作階段相關的值**。這個值應該只在使用者整個已驗證的工作階段期間有效。避免使用像使用者的電子郵件或 ID 這類靜態值，因為它們並不安全（[1](https://stackoverflow.com/a/8656417) | [2](https://stackoverflow.com/a/30539335) | [3](https://security.stackexchange.com/a/22936)）。值得注意的是，過於頻繁地更新 CSRF 權杖（例如每個請求都更新），是一種誤解，它以為這樣能增加相當多的安全性，實際上卻損害了使用者體驗（[1](https://security.stackexchange.com/a/22936)）。例如，你可以選擇下列與工作階段相關的值之一，或其組合：
    - 伺服器端的工作階段 ID（例如 [PHP](https://www.php.net/manual/en/function.session-start.php) 或 [ASP.NET](<https://learn.microsoft.com/en-us/previous-versions/aspnet/ms178581(v=vs.100)>)）。這個值絕不應離開伺服器，也不應以明文出現在 CSRF 權杖中。
    - JWT 內的隨機值（例如 UUID），每次建立 JWT 時都會改變。
- **一把秘密的密碼學金鑰** 不要與天真版實作中的隨機值混淆。這個值用來產生 HMAC 雜湊。理想上，請依 [Cryptographic Storage 頁面](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html#key-storage)所討論的方式儲存這把金鑰。
- **一個用於防碰撞的隨機值**。產生一個隨機值（最好是密碼學上的隨機），以確保在同一秒內連續的呼叫不會產生相同的雜湊（[1](https://github.com/data-govt-nz/ckanext-security/issues/23#issuecomment-479752531)）。

**是否應在 CSRF 權杖中加入時間戳記以設定過期？**

加入時間戳記作為值以指定 CSRF 權杖的過期時間，是常見的誤解。CSRF 權杖不是存取權杖（access token）。它們是用來在整個工作階段中，使用工作階段資訊驗證請求的真實性。新的工作階段應該產生新的權杖（[1](https://stackoverflow.com/a/30539335)）。

##### HMAC CSRF 權杖的產生與驗證

對上述與工作階段相關的值與隨機值的明確編碼（例如帶長度前綴的欄位）計算 HMAC-SHA-256。把 HMAC 與隨機值包含在權杖中，並為權杖 cookie 設定 Secure 屬性。

對於每個受保護的請求，請從提交的標頭或表單欄位讀取權杖，絕不要只從 cookie 讀取。拒絕缺少權杖，或權杖的元件數量、編碼或長度無效的請求。使用相同的編碼、目前與工作階段相關的值，以及提交的權杖中的隨機值，重新計算 HMAC。以相同的表示形式，使用[恆定時間比較函式](https://docs.python.org/3/library/hmac.html#hmac.compare_digest)比較提交的與預期的 HMAC，並拒絕不相符者。

### 天真版雙重提交 Cookie 模式（不建議）

> [!WARNING]
> 天真版雙重提交 Cookie 模式可被能夠在目標網域上寫入 cookie 的攻擊者繞過（例如透過有弱點的同層級子網域、DNS 接管，或對非 `__Host-` cookie 的明文 HTTP cookie 注入）。對於新的程式碼，請使用上述的[簽章式雙重提交 Cookie](#signed-double-submit-cookie-recommended) 模式。保留天真版模式只是供參考。

_天真版雙重提交 Cookie（Naive Double-Submit Cookie）_方法是一種可擴充且易於實作的技術，它使用密碼學上強健的隨機值，同時作為 cookie 與請求參數（甚至在使用者驗證之前就使用）。然後伺服器驗證 cookie 值與請求值是否相符。

網站必須要求使用者的每個交易請求都**只以自訂請求標頭或表單參數**的形式包含這個隨機值。**以 cookie 驗證是不安全的**。

**為什麼？** 瀏覽器會在跨站請求中自動傳送 cookie。攻擊者可以自動觸發這一點。安全性需要的是證明使用者意圖的_明確_用戶端提交（標頭／參數）。

如果伺服器端的值相符，伺服器就接受它為合法請求；如果不相符，就拒絕該請求。

由於攻擊者在跨站請求期間無法存取 cookie 的值，他們就無法在隱藏的表單值或作為請求參數／標頭中包含相符的值。

雖然天真版雙重提交 Cookie 方法簡單且可擴充，但它仍然容易遭受 cookie 注入攻擊，特別是當攻擊者控制子網域或網路環境，使他們能夠植入或覆寫 cookie 時。例如，攻擊者控制的子網域（例如透過 DNS 接管）可以注入一個相符的 cookie，進而偽造有效的請求權杖。[這份資料](https://owasp.org/www-chapter-london/assets/slides/David_Johansson-Double_Defeat_of_Double-Submit_Cookie.pdf)詳細說明了這些弱點。因此，請務必優先採用搭配與工作階段綁定之 HMAC 權杖的_簽章式雙重提交 Cookie_ 模式，以緩解這些威脅。

## Fetch Metadata 標頭

Fetch Metadata 請求標頭提供關於發出 HTTP 請求之情境的額外資訊。伺服器可以使用這些標頭（最重要的是 `Sec-Fetch-Site`），作為封鎖明顯跨站請求的輕量且可靠的方法。詳細資訊請參閱 [Fetch Metadata 規格](https://www.w3.org/TR/fetch-metadata/)。

由於一些舊版瀏覽器不會傳送 `Sec-Fetch-*` 標頭，對於任何 Fetch Metadata 實作而言，**必須**具備回退到[標準來源驗證](#using-standard-headers-to-verify-origin)標頭的後備機制。自 2023 年 3 月起，所有主要瀏覽器都[支援](https://caniuse.com/mdn-http_headers_sec-fetch-site) `Sec-Fetch-*`。

Fetch Metadata 請求標頭包括：

- Sec-Fetch-Site — CSRF 保護的主要訊號。它表明請求發起者的來源與其目標來源之間的關係：`same-origin`、`same-site`、`cross-site` 或 `none`。
- Sec-Fetch-Mode、Sec-Fetch-Dest、Sec-Fetch-User — 提供關於請求之額外情境的標頭（例如請求模式、目的地類型，或是否由使用者的導覽觸發）。更多細節請見 [MDN 文件](https://developer.mozilla.org/en-US/docs/Glossary/Fetch_metadata_request_header)。

如果上述任何標頭包含規格中未列出的值，為了支援向前相容，伺服器應該忽略那些標頭。

### 易用性

與需要額外用戶端／伺服器協調、而且難以正確實作的[同步器權杖](#synchronizer-token-pattern)或[雙重提交模式](#alternative-using-a-double-submit-cookie-pattern)不同，Fetch Metadata 檢查要簡單得多。它們通常只需要少量的伺服器端邏輯（檢查 Sec-Fetch-Site，視需要再以 Sec-Fetch-Mode/Sec-Fetch-Dest 細化），而且不需要用戶端變更。這種簡單性降低了複雜度，使這個方法對許多應用程式都很有吸引力。

### 瀏覽器相容性

桌面與行動裝置上所有的現代瀏覽器（Chrome、Edge、Firefox、Safari 16.4+，甚至 iOS 與 Android 的 webview）都支援 Fetch Metadata 請求標頭，[全球涵蓋率超過 98%](https://caniuse.com/mdn-http_headers_sec-fetch-site)。相容性細節請參閱[瀏覽器支援表](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Sec-Fetch-Site#browser_compatibility)。

對於少數缺乏 `Sec-Fetch-*` 支援的過時或內嵌瀏覽器，回退到[標準來源驗證](#using-standard-headers-to-verify-origin)應能提供所需的涵蓋範圍。如果這對你的專案可以接受，可考慮提示使用者更新瀏覽器，因為他們正在使用過時且可能不安全的版本。

### 如何在伺服器端處理 Fetch Metadata 標頭

`Sec-Fetch-Site` 是對於封鎖類似 CSRF 的跨來源請求最有用的 Fetch Metadata 標頭，應作為基於 Fetch-Metadata 之政策的主要訊號。可以使用其他 Fetch Metadata 標頭（`Sec-Fetch-Mode`、`Sec-Fetch-Dest`、`Sec-Fetch-User`）進一步細化或依你的應用程式需求調整政策（例如允許頂層導覽請求，或對資源端點允許特定的 Dest 值）。
**政策（高層次）**

1. 如果存在 `Sec-Fetch-Site`

   1.1. 對於會改變狀態的動作，將 cross-site 視為不受信任。預設情況下，當 `Sec-Fetch-Site: cross-site` 時，拒絕非安全的方法（POST / PUT / PATCH / DELETE）。

   ```JavaScript
   const SAFE_METHODS = new Set(['GET','HEAD','OPTIONS']);
   const site = req.get('Sec-Fetch-Site'); // e.g. 'cross-site','same-site','same-origin','none'

   if (site === 'cross-site' && !SAFE_METHODS.has(req.method)) {
     return false; // forbid this request
   }
   ```

   1.2 如果你的應用程式依賴[安全的 HTTP 方法](https://developer.mozilla.org/en-US/docs/Glossary/Safe/HTTP)（GET、HEAD 或 OPTIONS）來進行會改變狀態的動作，你應該在政策中明確反映這一點，例如要求對那些端點的請求進行 Fetch‑Metadata 標頭審查。這可以用如下的政策規則來強制執行：

   ```JavaScript
   const SAFE_METHODS = new Set(['GET','HEAD','OPTIONS']);
   const SENSITIVE_ENDPOINTS = new Set([
     '/user/profile',
     '/account/details',
   ]);

   const site = req.get('Sec-Fetch-Site');
   const path = req.path;

   // Block if cross-site + unsafe method OR cross-site + sensitive endpoint
   if (site === 'cross-site' && (!SAFE_METHODS.has(req.method) || SENSITIVE_ENDPOINTS.has(path))) {
     return false; // forbid this request
   }
   ```

   1.3. 允許 `same-origin`。只有在你的威脅模型信任同層級子網域時，才將 `same-site` 視為允許；否則請保守地處理 `same-site`（例如要求額外的驗證）。

   ```JavaScript
   const trustSameSite = false; // set true only if you trust sibling subdomains

   if (site === 'same-origin') {
     return true;
   } else if (site === 'same-site') {
     // handle same-site separately so the subcondition is clearly scoped to same-site
     if (!trustSameSite && !SAFE_METHODS.has(req.method)) {
       return false; // treat same-site as untrusted for state-changing methods
     }
     return true;
   }
   ```

   1.4. 在適當時，對使用者驅動的頂層導覽（書籤、輸入的 URL、明確的表單提交）允許 none。

2. 如果缺少 `Sec-Fetch-*` 標頭：請依風險與相容性需求選擇後備方式：
    2.1. 失敗即安全（Fail-safe，建議用於敏感端點）：將缺少視為未知並封鎖該請求。
    2.2. 失敗即放行（Fail-open，相容性優先）：回退到（[標準來源驗證](#using-standard-headers-to-verify-origin)、CSRF 權杖，和／或要求額外的驗證）。

3. 其他選項

   3.1 為確保你的網站仍然可以被其他網站連結，你必須允許簡單的（HTTP GET）頂層導覽。

   ```JavaScript
   if (req.get('Sec-Fetch-Mode') === 'navigate' &&
       req.method === 'GET' &&
       req.get('Sec-Fetch-Dest') !== 'object' &&
       req.get('Sec-Fetch-Dest') !== 'embed') {
     return true; // Allow this request
   }
   ```

   3.2 將明確的跨來源流程加入允許清單。如果某些端點刻意接受跨來源請求（CORS JSON API、第三方整合、webhook），請明確地讓這些端點免於全域的 Sec-Fetch 拒絕政策，並以適當的 CORS 設定、驗證與記錄來保護它們。

### 需求

- 你的應用程式必須透過可信任的 URL 提供服務。Fetch Metadata 請求標頭只會傳送給[可能可信任的 URL](https://www.w3.org/TR/secure-contexts/#is-url-trustworthy)。實務上，這包括 `https`、`wss`、`file` 與 `localhost`（包括 `127.0.0.0/8` 與 `::1/128`）。完整細節請參閱 [W3C Secure Contexts 規格](https://www.w3.org/TR/secure-contexts/#is-origin-trustworthy)。
- 必須在整個應用程式中強制使用 HTTPS。這可確保一致地包含 Fetch Metadata 標頭。啟用 [HTTP Strict Transport Security（HSTS）](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security)，藉由自動將所有 HTTP 請求升級為 HTTPS，有助於達成這一點。
- 不應將[安全的 HTTP 方法](https://developer.mozilla.org/en-US/docs/Glossary/Safe/HTTP)用於會改變狀態的請求。

### 疑慮

- 預先渲染（prerender）／預先擷取（prefetch）與其他[推測式導覽](https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/Speculative_loading)，可能送出與最終導覽不相符的 `Sec-Fetch-*` 值，而瀏覽器發起的流程（例如 [PaymentRequest](https://developer.mozilla.org/en-US/docs/Web/API/Payment_Request_API)）可能產生沒有可預測之 fetch-metadata 標頭的請求。這些行為仍在改進中，因此標頭的傳遞在所有導覽類型中尚未完全穩定。
- 中介者（代理伺服器、閘道器、負載平衡器）可能移除或修改 `Origin` 與 `Sec-*` 標頭，無論是因為隱私過濾器、網路最佳化，或單純的設定錯誤，這可能破壞基於 fetch-metadata 的保護。這種標頭被剝除的情況雖然有問題，但很常見。

### 部署與測試建議

- 包含適當的 `Vary` 標頭，以確保快取能適當地處理回應。例如 `Vary: Sec-Fetch-Site, Origin`。更多資訊請見 [Fetch Metadata 規格](https://w3c.github.io/webappsec-fetch-metadata/#vary)。
    - 請注意，`Vary` 標頭完全不會影響 CSRF 防禦。它是回應標頭，因此是在伺服器已依據 CSRF 保護做出允許／拒絕決定之後才套用。它的目的是營運上的，而非防禦上的。
    - 如果伺服器依 HTTP 標頭（例如 `Sec-Fetch-Site`、`Origin`）而有不同的回應，快取就必須依那些標頭而變化（vary）。否則，CDN 或代理伺服器可能重複使用為不同情境所產生的回應，造成行為異常，或助長快取污染（cache-poisoning）的情境。加入適當的 `Vary` 標頭可確保快取把這些回應分開保存。
- 先從「僅記錄（log only）」模式開始。記錄那些會被封鎖的請求，並在強制執行之前檢視是否有誤判。這是找出需要加入允許清單的合法流程最安全的方式。
- 監控 UA 涵蓋率。追蹤哪些使用者代理程式包含 `Sec-Fetch-*`、哪些不包含；確保你的後備邏輯涵蓋缺少標頭的情況。使用指標來決定何時強制執行更嚴格的政策。
- 記錄例外。維護一份明確的、已加入允許清單可進行跨來源存取的端點清單。

## 禁止簡單請求

當使用 `<form>` 標籤提交資料時，它會送出瀏覽器不會指定為「需要預檢（preflight）」的[「簡單」請求](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS#simple_requests)。這些「簡單」請求帶來 CSRF 風險，因為瀏覽器允許把它們送到任何來源。如果你的應用程式在用戶端的任何位置使用 `<form>` 標籤提交資料，你仍需要以本文件所述的其他方法（例如權杖）來保護它們。

> **注意事項：**
如果瀏覽器的 bug 允許自訂 HTTP 標頭，或未對非簡單的內容型別強制執行預檢，就可能危及你的安全。雖然不太可能，但在你的威脅模型中考慮這一點是明智的。實作 CSRF 權杖增加了額外一層防禦，並讓開發者對應用程式的安全有更多的控制。

### 禁止簡單的內容型別

要被視為簡單請求，它必須具有下列其中一種內容型別：`application/x-www-form-urlencoded`、`multipart/form-data` 或 `text/plain`。許多現代網頁應用程式使用 JSON API，因此自然需要 CORS，但它們可能接受 `text/plain`，而這會容易遭受 CSRF。因此，一個簡單的緩解措施，是讓伺服器或 API 禁止這些簡單的內容型別。

### 對 AJAX/API 使用自訂請求標頭

同步器權杖與雙重提交 cookie 都是用來防止表單資料被偽造，但它們可能很難實作，且會降低可用性。許多現代網頁應用程式不使用 `<form>` 標籤提交資料。一種對使用者友善、特別適合 AJAX 或 API 端點的防禦，是使用**自訂請求標頭**。這種做法不需要權杖。

在這個模式中，用戶端對需要 CSRF 保護的請求附加一個自訂標頭。這個標頭可以是任意的鍵值對，只要不與既有標頭衝突即可。

```
X-CSRF-Token: RANDOM-TOKEN-VALUE
```

許多熱門的框架使用標準化的標頭名稱來進行 CSRF 保護：

- `X-CSRF-Token` - Ruby on Rails、Laravel、Django
- `X-XSRF-Token` - AngularJS
- `CSRF-Token` - Express.js（csurf 中介軟體）
- `X-CSRFToken` - Django

雖然任何任意的標頭名稱都能運作，但使用這些標準名稱之一，可以改善與既有工具及開發者預期的相容性。

處理請求時，API 會檢查這個標頭是否存在。如果標頭不存在，後端就把該請求當作可能的偽造而拒絕。這種做法有幾個優點：

- 不需要變更 UI
- 不會引入追蹤權杖的伺服器狀態

這項防禦依賴 CORS 預檢機制，它會送出 `OPTIONS` 請求，向目的地伺服器驗證 CORS 的合規性。所有現代瀏覽器都會把帶有自訂標頭的請求指定為「需要預檢」。當 API 驗證了該自訂標頭存在時，你就知道，如果該請求來自瀏覽器，它一定經過了預檢。

#### 自訂標頭與 CORS

預設情況下，跨來源請求（CORS）不會設定 cookie。要在 API 上啟用 cookie，你要設定 `Access-Control-Allow-Credentials=true`。如果允許憑證，瀏覽器會拒絕任何包含 `Access-Control-Allow-Origin=*` 的回應。為了允許 CORS 請求但仍防範 CSRF，你需要確保伺服器只透過 `Access-Control-Allow-Origin` 標頭，允許少數你確實能控制的選定來源。來自允許網域的任何跨來源請求都將能夠設定自訂標頭。

舉例來說，你可能會設定你的後端允許來自 `http://www.yoursite.com` 與 `http://mobile.yoursite.com` 且帶有 cookie 的 CORS，使得唯一可能的預檢回應是：

```
Access-Control-Allow-Origin=http://mobile.yoursite.com
Access-Control-Allow-Credentials=true
```

或

```
Access-Control-Allow-Origin=http://www.yoursite.com
Access-Control-Allow-Credentials=true
```

較不安全的設定，是使用正規表示式，設定你的後端伺服器允許來自你網站所有子網域的 CORS。如果攻擊者能夠[接管子網域](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/02-Configuration_and_Deployment_Management_Testing/10-Test_for_Subdomain_Takeover)（在雲端服務中並不罕見），你的 CORS 設定就會讓他們繞過同源政策，並以你的自訂標頭偽造請求。

## 因應用戶端 CSRF 攻擊（重要）

[用戶端 CSRF（Client-side CSRF）](https://soheilkhodayari.github.io/same-site-wiki/docs/attacks/csrf.html#client-side-csrf)是 CSRF 攻擊的新變體，攻擊者透過操縱程式的輸入參數，誘騙用戶端 JavaScript 程式碼，向有弱點的目標網站送出偽造的 HTTP 請求。當 JavaScript 程式使用攻擊者可控制的輸入（例如 URL）來產生非同步 HTTP 請求時，就會產生用戶端 CSRF。

**注意：** 這類 CSRF 變體特別重要，因為它們可以繞過一些常見的反 CSRF 對策，例如[基於權杖的緩解措施](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html#token-based-mitigation)與 [SameSite cookie](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html#samesite-cookie-attribute)。例如，當使用[同步器權杖](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html#synchronizer-token-pattern)或[自訂 HTTP 請求標頭](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html#employing-custom-request-headers-for-ajaxapi)時，JavaScript 程式會把它們包含在非同步請求中。此外，網頁瀏覽器會在由 JavaScript 程式發起的同站（same-site）請求情境中包含 cookie，從而規避 [SameSite cookie 政策](https://soheilkhodayari.github.io/same-site-wiki/docs/policies/overview.html)。

**用戶端與傳統 CSRF 的比較：** 在傳統的 CSRF 模型中，伺服器端程式是最脆弱的元件，因為它無法區分傳入的已驗證請求是否為**有意**執行，這也稱為混淆代理人問題（confused deputy problem）。在用戶端 CSRF 模型中，最脆弱的元件是用戶端 JavaScript 程式，因為攻擊者可以透過操縱請求端點和／或其參數，利用它產生任意的非同步請求。用戶端 CSRF 源於輸入驗證問題，並且重新引入了混淆代理人缺陷，也就是說，伺服器端同樣無法區分該請求是否為有意執行。

關於用戶端 CSRF 弱點的更多資訊，請參閱這篇[論文](https://www.usenix.org/system/files/sec21-khodayari.pdf)的第 2 與第 5 節、[SameSite wiki](https://soheilkhodayari.github.io/same-site-wiki) 的 [CSRF 章節](https://soheilkhodayari.github.io/same-site-wiki/docs/attacks/csrf.html)，以及 [Meta Bug Bounty Program](https://www.facebook.com/whitehat) 的[這篇文章](https://www.facebook.com/notes/facebook-bug-bounty/client-side-csrf/2056804174333798/)。

### 用戶端 CSRF 範例

下列程式碼片段示範一個用戶端 CSRF 弱點的簡單範例。

```html
<script type="text/javascript">
    const csrf_token = document.querySelector("meta[name='csrf-token']").getAttribute("content");

    const ajaxLoad = () => {
        // process the URL hash fragment
        const hashFragment = window.location.hash.slice(1);

        // hash fragment should be of the format: /^(get|post);(.*)$/
        // e.g., https://site.com/index/#post;/profile
        if (hashFragment.length > 0 && hashFragment.includes(';')) {
            const params = hashFragment.match(/^(get|post);(.*)$/);

            if (params && params.length) {
                const requestMethod = params[1];
                const requestEndpoint = params[2];

                fetch(requestEndpoint, {
                    method: requestMethod,
                    headers: {
                        'X-CSRF-Token': csrf_token,
                        // [...]
                    },
                    // [...]
                })
                .then(response => { /* [...] */ })
                .catch(error => console.error('Request failed:', error));
            }
        }
    };

    // trigger the async request on page load - better practice is to use event listeners
    window.addEventListener('DOMContentLoaded', ajaxLoad);
</script>
```

**弱點：** 在這段程式碼中，程式在頁面載入時呼叫函式 `ajaxLoad()`，它負責載入各種網頁元素。該函式讀取 [URL hash 片段](https://developer.mozilla.org/en-US/docs/Web/API/Location/hash)的值（第 4 行），並從中擷取兩項資訊（即請求方法與端點）來產生非同步 HTTP 請求（第 11-13 行）。弱點出現在第 15-22 行，當 JavaScript 程式使用 URL 片段來取得非同步 HTTP 請求的伺服器端端點（第 15 行）與請求方法時。然而，這兩個輸入都可由網頁攻擊者控制，他們可以選擇自己想要的值，並製作包含攻擊內容的惡意 URL。

**攻擊：** 通常，攻擊者會（透過魚叉式釣魚郵件等方式）與受害者分享惡意 URL，由於該惡意 URL 看起來來自誠實、信譽良好（但有弱點）的網站，使用者經常會點擊它。或者，攻擊者可以建立攻擊頁面來濫用瀏覽器 API（例如 [`window.open()`](https://developer.mozilla.org/en-US/docs/Web/API/Window/open) API），並誘騙目標頁面中有弱點的 JavaScript 送出 HTTP 請求，這與傳統 CSRF 攻擊的攻擊模型十分相似。

更多用戶端 CSRF 的範例，請參閱 [Meta Bug Bounty Program](https://www.facebook.com/whitehat) 的[這篇文章](https://www.facebook.com/notes/facebook-bug-bounty/client-side-csrf/2056804174333798/)，以及這篇 USENIX Security [論文](https://www.usenix.org/system/files/sec21-khodayari.pdf)。

### 用戶端 CSRF 緩解技術

**獨立的請求：** 當非同步請求無法透過攻擊者可控制的輸入產生時，就可以防止用戶端 CSRF，這些輸入例如 [URL](https://developer.mozilla.org/en-US/docs/Web/API/Window/location)、[視窗名稱](https://developer.mozilla.org/en-US/docs/Web/API/Window/name)、[文件參照來源](https://developer.mozilla.org/en-US/docs/Web/API/Document/referrer)，以及 [postMessage](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage)，這裡只列舉幾個例子。

**輸入驗證：** 視情境與功能而定，要在輸入與請求參數之間達成完全隔離並非總是可能。在這些情況下，必須實作輸入驗證檢查。這些檢查應嚴格評估請求參數值的格式與選擇，並決定它們是否只能用於不會改變狀態的操作（例如只允許 GET 請求，以及以預先定義前綴開頭的端點）。

**預先定義的請求資料：** 另一種緩解技術，是在 JavaScript 程式碼中儲存一份預先定義的、安全的請求資料清單（例如可以安全重放的端點、請求方法與其他參數的組合）。程式隨後可以使用 URL 片段中的切換參數，來決定每個 JavaScript 函式應使用清單中的哪一項。

## 縱深防禦技術

### SameSite（Cookie 屬性）

`SameSite` 是一個 cookie 屬性，控制瀏覽器是否隨跨站請求傳送 cookie。它定義於 [RFC6265bis](https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis-22#section-4.1.2.7)，並接受三個值之一：

- `Strict` 防止 cookie 隨跨站請求（包括來自外部連結的頂層導覽）一起送出。這可能干擾合法導向應用程式的導覽。
- `Lax` 在使用安全 HTTP 方法的跨站頂層導覽（例如點擊連結）時傳送 cookie，並在其他跨站請求中不送出。這在安全與可用性之間取得平衡。
- `None` 允許 cookie 在跨站情境中使用，並要求具備 `Secure` 屬性。

範例：

```text
Set-Cookie: JSESSIONID=xxxxx; SameSite=Strict; Secure
Set-Cookie: JSESSIONID=xxxxx; SameSite=Lax; Secure
```

#### SameSite 的限制

`SameSite` 是有用的縱深防禦控制措施，但在大多數部署中，它並不能取代適當的 CSRF 防禦。在推斷它實際提供多少保護時，請把下列各項視為已知的缺口：

- **`Lax` 只會封鎖不安全的方法。** 預設的 `Lax` 行為仍然允許 cookie 隨使用[安全方法](https://www.rfc-editor.org/rfc/rfc9110#section-9.2.1)（`GET`、`HEAD`、`OPTIONS`、`TRACE`）的頂層導覽一起送出。如果應用程式中任何會改變狀態的操作可透過 `GET` 請求觸及，`SameSite=Lax` 就無法阻止它。這是實務上基於 `SameSite` 的防禦最常失敗的單一原因。請檢視每個 `GET` 端點，並確保它們都不會變更伺服器端的狀態。
- **`SameSite` 的範圍是可註冊網域（registrable domain），而不是來源（origin）。** 在 `app.example.com` 上設定、帶有任何 `SameSite` 值的 cookie，當請求來自 `anything.example.com` 時，仍被視為「同站」。如果你的應用程式與你無法完全控制的內容共用可註冊網域（共用上層網域的多租戶 SaaS、託管在子網域的使用者內容、舊有的子網域、在同一個上層網域上運行的被收購產品、子網域上的第三方服務），那麼任何那些同層級主機上的弱點或惡意行為者，都可以發出瀏覽器視為同站的請求。這也放大了[子網域接管](Subdomain_Takeover_Prevention_Cheat_Sheet.md)的影響：認領了懸空（dangling）子網域的攻擊者，可以發出會附帶受你 `SameSite` 保護之 cookie 的請求。
- **頂層導覽與開啟視窗的手法。** 能夠讓受害者執行頂層導覽或開啟以你的網站為目標之新視窗的攻擊者（包括透過預先渲染提示、`window.open` 或點擊精心製作的連結），可以產生瀏覽器視為同站的請求。`SameSite=Strict` 可封鎖其中大部分，代價是會破壞合法的跨站連結進入應用程式。
- **瀏覽器預設值與支援各不相同。** 基於 Chromium 的瀏覽器會把沒有 `SameSite` 屬性的 cookie 視為 `Lax`，但 Firefox 與 Safari 並不會，而且較舊或內嵌的用戶端可能完全忽略該屬性。預設為 `Lax` 的瀏覽器，也可能在 cookie 被設定後的[約兩分鐘內](https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis-22#section-5.6.7.2)，隨跨站的頂層 `POST` 請求送出這些 cookie。請務必明確設定 `SameSite`，並且不要假設每位使用者都能獲得它的保護。
- **不影響用戶端 CSRF。** `SameSite` 作用於跨站請求。它無法防範用戶端 CSRF（請參閱前面的_因應用戶端 CSRF 攻擊_一節），在這種攻擊中，惡意輸入會導致你自己應用程式中的同源 JavaScript 發出會改變狀態的請求。

##### SameSite 何時可能足以單獨使用

在範圍狹窄的部署中，只要下列每一項都成立，單靠 `SameSite` 就可以提供合理的 CSRF 防禦：

- 應用程式不與任何你無法完全控制的主機、子網域或服務共用可註冊網域。
- 應用程式中沒有任何 `GET`（或其他安全方法）端點會執行改變狀態的動作。所有狀態變更都需要 `POST`、`PUT`、`PATCH` 或 `DELETE`。
- 工作階段 cookie 設定為 `SameSite=Strict`，或是 `SameSite=Lax` 搭配 `__Host-` 前綴，並嚴格稽核每個 `GET` 處理函式。
- 已對會改變狀態的端點實施來源（Origin）或 Referer 驗證（見下文），作為縱深防禦。
- 你可以接受排除瀏覽器不強制執行 `SameSite` 的使用者，或者你接受這些使用者所面臨的剩餘風險。

對於不符合上述所有條件的任何應用程式，應把 `SameSite` 視為縱深防禦的一層，並結合 CSRF 權杖或雙重提交模式，而不是單獨依賴它。

### 使用標準標頭驗證來源

這個緩解方法有兩個步驟，兩者都檢查 HTTP 請求標頭的值：

1. 判定請求來自哪個來源（來源 origin）。可以透過 Origin 或 Referer 標頭完成。
2. 判定請求要前往的來源（目標 origin）。

在伺服器端，我們驗證兩者是否相符。如果相符，我們就接受該請求為合法（意即它是同源請求）；如果不相符，我們就丟棄該請求（意即該請求源自跨網域）。這些標頭之所以可靠，是因為它們無法以程式方式更改，它們屬於[禁止標頭（forbidden headers）](https://developer.mozilla.org/en-US/docs/Glossary/Forbidden_header_name)清單，意即只有瀏覽器可以設定它們。

#### 識別來源 Origin（透過 Origin/Referer 標頭）

##### 檢查 Origin 標頭

如果存在 Origin 標頭，請驗證其值與目標來源相符。單靠 HTTPS 並不保證該標頭存在；[Fetch Standard 是依請求情境與方法決定是否包含它](https://fetch.spec.whatwg.org/#append-a-request-origin-header)。

##### 若沒有 Origin 標頭，則檢查 Referer 標頭

如果沒有 Origin 標頭，請驗證 Referer 標頭中的主機名稱與目標來源相符。這種 CSRF 緩解方法也常用於未通過驗證的請求，例如在建立工作階段狀態之前所發出的請求（需要工作階段狀態才能追蹤同步權杖）。

在這兩種情況下，都要確保目標來源的檢查夠強健。例如，如果你的網站是 `example.org`，請確保 `example.org.attacker.com` 無法通過你的來源檢查（也就是說，要比對到來源後面的結尾 /，以確保你比對的是整個來源）。

如果這兩個標頭都無法確立受信任的來源，除非另一個已設定的 CSRF 防禦（例如有效的 CSRF 權杖）成功，否則請拒絕受保護且會改變狀態的請求。缺少標頭與 `Origin: null` 都不是同源請求的證據。

#### 識別目標來源

一般而言，判定目標來源並不總是容易。你不一定能簡單地從請求中的 URL 取得目標來源（即其主機名稱與連接埠 `#`），因為應用程式伺服器經常位於一個或多個代理伺服器後方。這意味著原始 URL 可能與應用程式伺服器實際收到的 URL 不同。然而，如果你的應用程式伺服器是由使用者直接存取，那麼使用 URL 中的來源就沒問題，一切就緒。

如果你位於代理伺服器之後，有數種選項可考慮。

- **設定你的應用程式，讓它直接知道自己的目標來源：** 因為這是你的應用程式，你可以找出其目標來源，並把該值設定在某個伺服器設定項目中。這會是最安全的做法，因為它是在伺服器端定義的，所以是受信任的值。然而，如果你的應用程式部署在許多地方，例如開發、測試、QA、正式環境，以及可能有多個正式環境執行個體，這可能難以維護。為這些情況各自設定正確的值可能很困難，但如果你能透過某個集中式設定做到這一點，並讓你的執行個體有能力從中取得該值，那就太好了！（**注意：** 請確保集中式設定儲存庫受到安全的維護，因為你的 CSRF 防禦有很大一部分依賴它。）
- **使用 Host 標頭的值：** 如果你希望應用程式自行找出自己的目標，而不必為每個部署的執行個體設定，我們建議使用 Host 系列標頭。Host 標頭的用意是包含請求的目標來源。但是，如果你的應用程式伺服器位於代理伺服器之後，代理伺服器很可能把 Host 標頭的值改為代理後方 URL 的目標來源，這與原始 URL 不同。這個被修改過的 Host 標頭來源，不會與原始 Origin 或 Referer 標頭中的來源相符。
- **只對來自受信任代理伺服器的 X-Forwarded-Host 標頭值使用：** 反向代理可以在這個標頭中保留原始主機。請設定應用程式只信任已知的代理連線，並確保受信任的代理伺服器會移除或覆寫用戶端所提供的轉送（forwarded）標頭，如 [Express 代理指引](https://expressjs.com/en/guide/behind-proxies/)所述。不要僅因為標頭存在就信任它。請在每一條入口路徑上驗證這項設定，包括任何對應用程式伺服器的直接存取。

只有在滿足這些代理要求時，從代理標頭推導出的目標來源才值得信任；來源的驗證仍需要 Origin 或 Referer 標頭。雖然**大多數**時候都會包含這些標頭，但有少數使用情境不會包含它們（其中大多數是出於保護使用者隱私／配合瀏覽器生態系統的正當理由）。

**無法取得來源資訊的情況：**

- [跨來源重新導向可能產生 `Origin: null`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Origin#description)。
- 不透明來源（opaque origin），包括沒有 `allow-same-origin` 的沙箱 iframe，也可能產生 `Origin: null`。攻擊者可以建立這樣的情境，因此不要把字面上的 `null` 值加入允許清單。
- 標頭的包含取決於請求的情境與方法。例如，`no-cors` 模式下的跨來源 `GET` 或 `HEAD` 請求可以省略 `Origin`。請讓安全方法不改變狀態。
- Referer 標頭也不例外。有多種使用情境會省略 referrer 標頭（[1](https://stackoverflow.com/questions/6880659/in-what-cases-will-http-referer-be-empty)、[2](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Referer)、[3](https://en.wikipedia.org/wiki/HTTP_referer#Referer_hiding)、[4](https://seclab.stanford.edu/websec/csrf/csrf.pdf) 與 [5](https://www.google.com/search?q=referrer+header+sent+null+value+site:stackoverflow.com)）。負載平衡器、代理伺服器與嵌入式網路設備，也因為記錄 referrer 的隱私考量而以會剝除 referrer 標頭著稱。

請檢視缺乏可用來源資訊的合法請求，並提供明確的後備機制，例如[伺服器驗證的 CSRF 權杖](#token-based-mitigation)。不要僅為了保持與缺少或 `null` 來源的相容性，就略過 CSRF 驗證。

#### 使用帶有主機前綴的 Cookie 識別來源

雖然前面提到的 `SameSite` 與 `Secure` 屬性限制了已設定 cookie 的傳送，
而 `HttpOnly` 限制了已設定 cookie 的讀取，
但攻擊者仍可能嘗試注入或覆寫原本受保護的 cookie
（參見[工作階段固定攻擊（session fixation attacks）](http://www.acrossecurity.com/papers/session_fixation.pdf)）。
對帶有 CSRF 權杖的 cookie 使用 `Cookie 前綴（Cookie Prefixes）`，也能擴展對這類攻擊的安全保護。
如果 cookie 帶有 `__Host-` 前綴，例如 `Set-Cookie: __Host-token=RANDOM; path=/; Secure`，那麼每個 cookie：

- 無法從另一個子網域被（覆）寫，而且
- 不能帶有 `Domain` 屬性。
- 路徑必須為 `/`。
- 必須標記為 Secure（即不能透過未加密的 HTTP 傳送）。

除了 `__Host-` 前綴之外，瀏覽器廠商也支援較弱的 `__Secure-` 前綴。
它放寬了對網域覆寫的限制，也就是說，它們

- 可以帶有 `Domain` 屬性，而且
- 可以被子網域覆寫。
- 可以有 `/` 以外的 `Path`。

如果已驗證的使用者需要造訪不同的（子）網域，這個放寬的變體可以作為「鎖定網域」的 `__Host-` 前綴的替代方案。
在所有其他情況下，建議除了 `SameSite` 屬性之外，也使用 `__Host-` 前綴。

Cookie 前綴[受到所有主要瀏覽器支援](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#Browser_compatibility)。

關於 cookie 前綴的更多資訊，請參閱 [Mozilla Developer Network](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#Directives) 與 [IETF Draft](https://tools.ietf.org/html/draft-west-cookie-prefixes-05)。

### 以使用者互動為基礎的 CSRF 防禦

雖然這裡提到的所有技術都不需要任何使用者互動，但有時讓使用者參與交易，以防止未經授權的操作（無論是透過 CSRF 偽造或其他方式），會更容易或更適當。以下是一些在正確實作時可作為強力 CSRF 防禦的技術範例。

- 重新驗證機制
- 一次性權杖

請不要使用 CAPTCHA，因為它是專門設計來防範機器人的。在某些 CAPTCHA 實作中，仍然有可能從不同的使用者工作階段取得人類互動／存在的證明。雖然這會使 CSRF 攻擊更複雜，但並不能防範它。

雖然這些是非常強的 CSRF 防禦，但它們可能對使用者體驗造成顯著影響。因此，它們通常只會用於安全關鍵的操作（例如變更密碼、轉帳等），並搭配本 Cheat Sheet 所討論的其他防禦。

## 登入表單中可能的 CSRF 弱點

大多數開發者傾向忽略登入表單上的 CSRF 弱點，因為他們假設 CSRF 不適用於登入表單，原因是此時使用者尚未通過驗證，然而這個假設並不總是成立。在使用者未通過驗證的登入表單上，仍然可能發生 CSRF 弱點，只是其影響與風險有所不同。

例如，如果攻擊者利用 CSRF，使用攻擊者的帳號，在購物網站上取得目標受害者的已驗證身分，而受害者隨後輸入了他們的信用卡資訊，攻擊者就可能能夠使用受害者儲存的信用卡詳細資料購買商品。關於登入 CSRF 與其他風險的更多資訊，請參閱[這篇](https://seclab.stanford.edu/websec/csrf/csrf.pdf)論文的第 3 節。

登入 CSRF 可以透過建立預先工作階段（pre-session，使用者通過驗證之前的工作階段），並在登入表單中包含權杖來緩解。你可以使用上述任何技術來產生權杖。請記住，預先工作階段在使用者通過驗證之後，不能轉換為真正的工作階段，應銷毀該工作階段並建立新的，以避免[工作階段固定攻擊](http://www.acrossecurity.com/papers/session_fixation.pdf)。這項技術在 [Robust Defenses for Cross-Site Request Forgery 第 4.1 節](https://seclab.stanford.edu/websec/csrf/csrf.pdf)中有說明。登入 CSRF 也可以透過在 AJAX 請求中加入自訂請求標頭來緩解，如[上文](#employing-custom-request-headers-for-ajaxapi)所述。

## JavaScript：自動將 CSRF 權杖作為 AJAX 請求標頭包含進去

JavaScript 用戶端可以在受保護且會改變狀態的請求中，以自訂請求標頭傳送 CSRF 權杖。在可用時，優先使用有維護的框架或 HTTP 用戶端整合。不要透過全域標頭預設值，或透過全域覆寫 `XMLHttpRequest.prototype.open` 來加入 CSRF 權杖，因為無關的請求也可能收到該權杖。

用戶端的 CSRF 處理並不能取代伺服器端的權杖驗證。請讓 `GET`、`HEAD` 與 `OPTIONS` 不改變狀態，並對每個受保護且會改變狀態的請求驗證權杖。

對於[同步器權杖模式](#synchronizer-token-pattern)，伺服器可以把權杖包含在頁面中，例如放在 `<meta>` 元素內，供用戶端在建構受保護請求時讀取。渲染該值時，請使用你的範本的屬性編碼器。不要把權杖放在 URL 或記錄中。

對於 cookie 轉標頭的整合，請設定伺服器依據[簽章式雙重提交 Cookie 模式](#signed-double-submit-cookie-recommended)發出並驗證權杖。權杖 cookie 必須可被用戶端讀取，而驗證 cookie 則應保持為 `HttpOnly`。

請將權杖的附加限制在明確受信任的應用程式端點。驗證解析後的請求 URL，而不只是 HTTP 方法或預設的 `baseURL`。跨來源的 API 整合需要明確的受信任目的地清單，以及相符的伺服器端 CSRF 政策。[CORS 預檢並不能讓手動附加的權杖，對允許該請求的目的地保持祕密](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS#preflighted_requests)。

關於特定用戶端的行為與設定，請使用官方文件：

- [Angular `HttpClient` XSRF 保護](https://angular.dev/best-practices/security#httpclient-xsrf-csrf-security)
- [Axios 請求設定](https://axios.rest/pages/advanced/request-config#withxsrftoken)

其他 JavaScript 用戶端，包括 `fetch`、`XMLHttpRequest` 與 jQuery，應遵循相同的受信任目的地限制與伺服器端驗證要求。

## 參考資料

- [W3C: Fetch Metadata Request Headers](https://www.w3.org/TR/fetch-metadata/)
- [Barth, Jackson, and Mitchell: Robust Defenses for Cross-Site Request Forgery](https://seclab.stanford.edu/websec/csrf/csrf.pdf)
- [OWASP WSTG: Testing for Cross-Site Request Forgery](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/06-Session_Management_Testing/05-Testing_for_Cross_Site_Request_Forgery/)
