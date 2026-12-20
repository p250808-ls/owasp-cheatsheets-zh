# .NET 資安 Cheat Sheet

## 簡介

本 Cheat Sheet 著重於現代 .NET 與 ASP.NET Core 的資安決策。針對既有 .NET Framework 應用程式的指引另外放在最後。

請讓執行階段（runtime）與套件保持在受支援且已修補的狀態。請追蹤 [.NET 資安公告](https://github.com/dotnet/announcements/issues?q=is%3Aopen+is%3Aissue+label%3ASecurity)，其中包含 ASP.NET Core 的安全公告。

## 驗證與授權

請使用 [ASP.NET Core Identity](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity?view=aspnetcore-10.0) 或受支援的身分提供者（identity provider）整合。不要從頭自行實作密碼復原或工作階段管理。

### 帳號保護

- 使用支援鎖定（lockout）的儲存區，並對受影響的使用者啟用它（`LockoutEnabled`）。設定 `IdentityOptions.Lockout`，並對 `PasswordSignInAsync` 傳入 `lockoutOnFailure: true`，讓失敗的密碼嘗試計入鎖定次數。請參閱 [Identity lockout configuration](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-configuration?view=aspnetcore-10.0#lockout)。
- 套用[登入節流（login throttling）](Authentication_Cheat_Sheet.md#login-throttling)與[多因素驗證](Multifactor_Authentication_Cheat_Sheet.md)。註冊與密碼復原也要保護；登入鎖定並不涵蓋那些流程。
- 回傳一致的[驗證回應](Authentication_Cheat_Sheet.md#authentication-responses)，包括相近的回應時間，讓登入、註冊與復原不會洩漏帳號是否存在。

### 密碼

- 使用 Identity 的 [`PasswordHasher<TUser>`](https://learn.microsoft.com/en-us/aspnet/core/security/data-protection/consumer-apis/password-hashing?view=aspnetcore-10.0)；不要直接呼叫 `KeyDerivation.Pbkdf2` 來儲存密碼。
- 針對你的 Identity 版本所使用的雜湊演算法，設定 [`PasswordHasherOptions.IterationCount`](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-configuration?view=aspnetcore-10.0#password-hasher-options)，以符合 [Password Storage Cheat Sheet 的 PBKDF2 指引](Password_Storage_Cheat_Sheet.md#pbkdf2)。請在部署用的硬體上對工作因子（work factor）進行基準測試；不要假設框架預設值就符合目前的指引。
- 依據[密碼強度指引](Authentication_Cheat_Sheet.md#implement-proper-password-strength-controls)設定 `IdentityOptions.Password.RequiredLength`。停用 `RequireDigit`、`RequireLowercase`、`RequireUppercase` 與 `RequireNonAlphanumeric` 這些組成規則。更新自動產生（scaffolded）的註冊與密碼重設驗證使其一致；請參閱 [Identity password configuration](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-configuration?view=aspnetcore-10.0#password)。同時也要篩檢常見密碼與已外洩的密碼；長度與組成設定並不提供這項檢查。

### 驗證 cookie

透過 [`ConfigureApplicationCookie`](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-configuration?view=aspnetcore-10.0) 設定 Identity 的應用程式 cookie：

- 設定 `Cookie.HttpOnly = true` 與 `Cookie.SecurePolicy = CookieSecurePolicy.Always`。請依驗證流程選擇適合的 `Cookie.SameSite`；在收緊之前，先測試聯合（federated）登入。`HttpOnly` 可防止腳本存取該 cookie，但無法阻止被注入的腳本發出已驗證的請求。
- 設定適當的 `ExpireTimeSpan`。當 `SlidingExpiration = true` 時，活動會更新驗證票證（ticket）；它並不是絕對的工作階段上限。請參閱 [cookie authentication options](https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.authentication.cookies.cookieauthenticationoptions) 與[工作階段到期](Session_Management_Cheat_Sheet.md#automatic-session-expiration)。
- 確保與資安相關的變更會更新使用者的安全戳記（security stamp），若該操作本身沒有這樣做，就呼叫 `UserManager.UpdateSecurityStampAsync(user)`。保持啟用 Identity 的[安全戳記驗證](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-configuration?view=aspnetcore-10.0#isecuritystampvalidator-and-signout-everywhere)。既有的 cookie 會在下一次戳記驗證時被拒絕，這取決於 `SecurityStampValidatorOptions.ValidationInterval`；撤銷不一定是立即的。

### 授權

建議使用[要求驗證的後備政策（fallback policy）](https://learn.microsoft.com/en-us/aspnet/core/security/authorization/policies?view=aspnetcore-10.0#require-global-user-authentication)，並以 `[AllowAnonymous]` 或 `AllowAnonymous()` 標記刻意公開的端點。它只涵蓋到達授權中介層（middleware）的請求；在此之前就提供的靜態檔案不受它保護。

光有驗證並不會授予權限。對特權操作套用角色或具名政策的要求，例如 `[Authorize(Policy = "...")]` 或 `RequireAuthorization("...")`。具名政策不會繼承後備政策；請包含驗證要求。

對於特定物件的權限，請在回傳或變更資源之前，使用 [`IAuthorizationService.AuthorizeAsync`](https://learn.microsoft.com/en-us/aspnet/core/security/authorization/resource-based?view=aspnetcore-10.0)，並傳入該資源與所請求的操作。後備政策與單獨的 `[Authorize]` 屬性都不會執行這種資源檢查。請參閱 [Authorization](Authorization_Cheat_Sheet.md) 與 [Insecure Direct Object Reference Prevention](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)。

### 重新導向

對於本機的返回 URL，在重新導向之前請使用 [`LocalRedirect` 或檢查 `Url.IsLocalUrl`](https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects?view=aspnetcore-10.0)。如果需要外部目的地，請從伺服器控制的允許清單中選取；請參閱 [Unvalidated Redirects and Forwards](Unvalidated_Redirects_and_Forwards_Cheat_Sheet.md#preventing-unvalidated-redirects-and-forwards)。

## 輸入處理

### SQL 注入

- 優先使用 Entity Framework 的 LINQ 查詢。需要 SQL 文字時，請使用[你的 EF Core 版本所支援的參數化 API](https://learn.microsoft.com/en-us/ef/core/querying/sql-queries#passing-parameters)，例如 `FromSql` 或 `FromSqlInterpolated`。絕不要把不受信任的值串接進傳給 `FromSqlRaw` 或其他指令 API 的 SQL 文字中。
- 參數代表的是值，而不是資料表或欄位名稱。請把任何動態識別碼對應到固定的允許清單。參數化不能取代授權，也不能取代使用最小權限的資料庫帳號。
- 範例與資料庫存取控制，請參閱 [Query Parameterization](Query_Parameterization_Cheat_Sheet.md) 與 [Database Security](Database_Security_Cheat_Sheet.md)。

### 作業系統指令注入

請參閱 [OS Command Injection Defense Cheat Sheet 中的 .NET 指引](OS_Command_Injection_Defense_Cheat_Sheet.md#net)。

### 跨站請求偽造（CSRF）

當瀏覽器自動傳送憑證時（包括 cookie 以及 Windows、Basic 或 Digest 驗證），請以 [ASP.NET Core antiforgery 驗證](https://learn.microsoft.com/en-us/aspnet/core/security/anti-request-forgery?view=aspnetcore-10.0)保護會變更狀態的操作。不要在 GET 請求中變更狀態。

- 在 MVC 應用程式中，針對不安全的 HTTP 方法，全域註冊 `AutoValidateAntiforgeryTokenAttribute`。Razor Pages 預設就提供 antiforgery 保護。這些 MVC 篩選器（filter）不能取代其他端點類型所需的 antiforgery 設定。
- 權杖的產生要搭配伺服器端驗證。對於自動產生權杖未涵蓋的表單，請明確使用 `@Html.AntiForgeryToken()`。JavaScript 請求必須在設定的標頭或表單欄位中傳送請求權杖，並附上 antiforgery cookie。
- 不要只是為了讓失敗的請求成功就加上 `IgnoreAntiforgeryToken`。在排除之前，請確認該端點如何驗證請求，以及為什麼不需要 CSRF 保護。

框架設定以外的威脅模型與控制措施，請參閱 [Cross-Site Request Forgery Prevention](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)。

### 跨站腳本（XSS）

Razor 會[在 HTML 情境中對一般的變數輸出進行編碼](https://learn.microsoft.com/en-us/aspnet/core/security/cross-site-scripting?view=aspnetcore-10.0)。不要對不受信任的內容使用 `Html.Raw` 或 `HtmlString` 繞過它。HTML 編碼無法讓值在 JavaScript、CSS 或 URL 中變得安全；請遵循 [Cross-Site Scripting Prevention](Cross_Site_Scripting_Prevention_Cheat_Sheet.md) 中針對各情境的指引。

輸入驗證不能取代輸出編碼。如果使用者必須提交 HTML，請使用持續維護的 HTML 清理器（sanitizer）來清理。把 [Content Security Policy](Content_Security_Policy_Cheat_Sheet.md) 當作額外的防禦。

### 序列化與 XML

- 不要使用 [`BinaryFormatter`](https://learn.microsoft.com/en-us/dotnet/standard/serialization/binaryformatter-security-guide)；它無法被做成安全的。優先使用純資料格式，例如搭配 `System.Text.Json` 的 JSON，並反序列化成應用程式定義的型別。使用前要驗證所得到的值。
- 請檢視 [.NET 反序列化指引](Deserialization_Cheat_Sheet.md#net-csharp)中各序列化器專屬的風險。換一個序列化器並不會消除驗證資料或限制自訂轉換器與型別選擇的必要。
- 對於 XML，停用不必要的外部資源解析，並依照[你的 .NET 剖析器的設定](XML_External_Entity_Prevention_Cheat_Sheet.md#net)。預設值會因 API 與框架版本而異。

## 資料保護

### 儲存時的加密

- 對於 Windows 本機的機密，[`ProtectedData` 使用 Windows Data Protection API（DPAPI）](https://learn.microsoft.com/en-us/dotnet/standard/security/how-to-use-data-protection)。請刻意選擇範圍：使用者範圍會把解密綁定到該帳號，而機器範圍則允許該電腦上的其他帳號解密。這無法防禦以解密帳號權限執行的程式碼。
- 除了保護資料本身，也要保護 ASP.NET Core 的 Data Protection 金鑰。在[覆寫金鑰持久化](https://learn.microsoft.com/en-us/aspnet/core/security/data-protection/implementation/key-storage-providers?view=aspnetcore-10.0)時，請明確設定靜態加密（encryption at rest），並限制對金鑰儲存庫的存取。
- 對於其他儲存的資料，請遵循 [Cryptographic Storage](Cryptographic_Storage_Cheat_Sheet.md)。如果直接使用 `AesGcm`，請使用[明確指定標籤大小的建構函式](https://learn.microsoft.com/en-us/dotnet/fundamentals/syslib-diagnostics/syslib0053)，並且[絕不要在同一把金鑰下重複使用 nonce](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.aesgcm.encrypt?view=net-10.0)。

### 傳輸時的加密

使用 TLS，而不是自訂的金鑰交換協定。對於瀏覽器應用程式，請設定 [`UseHttpsRedirection` 與 `UseHsts`](https://learn.microsoft.com/en-us/aspnet/core/security/enforcing-ssl)，或在反向代理處強制執行。API 應該拒絕不安全的 HTTP 請求；重新導向無法挽回原始請求中已發生的洩漏。請參閱 [Transport Layer Security](Transport_Layer_Security_Cheat_Sheet.md)。

## 設定與部署

- 不要把機密放進原始碼與已提交的設定檔中。[User Secrets](https://learn.microsoft.com/en-us/aspnet/core/security/app-secrets) 只用於開發；它不是加密儲存。正式環境的憑證請從受管理的機密儲存區取得。請遵循 [Secrets Management](Secrets_Management_Cheat_Sheet.md)。
- 讓正式環境的應用程式在 `Development` 環境之外執行。使用[例外處理中介層](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/error-handling?view=aspnetcore-10.0)並回傳一般性的錯誤；不要讓堆疊追蹤、憑證與請求細節出現在回應中。
- 在應用程式或反向代理中套用 [HTTP 安全標頭](HTTP_Headers_Cheat_Sheet.md)，且每個政策只由一個地方負責。避免未經測試應用程式需求就直接複製通用的標頭設定。
- 對不受信任的元件使用作業系統的權限與隔離。[Code Access Security 與部分信任（partial trust）並不是受支援的安全邊界](https://learn.microsoft.com/en-us/dotnet/standard/security/secure-coding-guidelines)。

## 舊版 .NET Framework

對於機密，.NET Framework 4.7.1 以上版本可以使用 [Configuration Builders](https://learn.microsoft.com/en-us/aspnet/config-builder) 從外部來源載入值，而不是把它們嵌入 `web.config`。

### ASP.NET MVC 與 Web Forms

- 在 MVC 中，使用 `@Html.AntiForgeryToken()` 產生權杖，並在會變更狀態的 action 上以 `[ValidateAntiForgeryToken]` 驗證。對於 AJAX，請遵循 [Microsoft 的 Framework antiforgery 指引](https://learn.microsoft.com/en-us/aspnet/web-api/overview/security/preventing-cross-site-request-forgery-csrf-attacks#anti-csrf-and-ajax)。
- 在 Web Forms 中，於 `Page_Init` 或 `OnInit` 期間，把 [`ViewStateUserKey`](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5368) 設為對該工作階段唯一且無法預測的值。這有助於保護 ViewState 回傳（postback）；不驗證 ViewState 的端點仍需要 CSRF 保護。
- 讓正式環境的偵錯與追蹤保持停用，並設定自訂錯誤回應。使用符合情境的輸出編碼；單靠請求驗證（request validation）無法防止 XSS。請參閱 [ASP.NET request validation](https://learn.microsoft.com/en-us/aspnet/whitepapers/request-validation)。

### 表單驗證（Forms authentication）

在 [Forms Authentication 設定](https://learn.microsoft.com/en-us/dotnet/api/system.web.configuration.formsauthenticationconfiguration?view=netframework-4.8.1)中，設定 `cookieless="UseCookies"`、`requireSSL="true"` 與適當的 `timeout`。這能讓驗證票證不出現在 URL 中，並把它們的 cookie 限制在 HTTPS。

### Windows Communication Foundation（WCF）

選擇能提供所需機密性與驗證的繫結（binding）與安全模式。[WCF bindings and security](https://learn.microsoft.com/en-us/dotnet/framework/wcf/feature-details/bindings-and-security) 記載了它們的差異：`BasicHttpBinding` 預設是不安全的，但在設定後可支援 HTTPS；`TransportWithMessageCredential` 則結合了傳輸保護與訊息憑證。不要假設單憑繫結名稱或 HTTP 方法就能保護服務。

## 參考資料

- [Microsoft: Secure coding guidelines for .NET](https://learn.microsoft.com/en-us/dotnet/standard/security/secure-coding-guidelines)
- [Microsoft: Configure ASP.NET Core Identity](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-configuration?view=aspnetcore-10.0)
- [Microsoft: Prevent cross-site request forgery in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/security/anti-request-forgery?view=aspnetcore-10.0)
