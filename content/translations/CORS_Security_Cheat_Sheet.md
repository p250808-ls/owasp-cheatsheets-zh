# CORS 安全 Cheat Sheet

## 簡介

除非另一個來源（origin）同意，否則瀏覽器會阻止頁面讀取該來源的回應。跨來源資源共用（Cross-Origin Resource Sharing，CORS）就是伺服器表示同意的方式：它會送出像 `Access-Control-Allow-Origin` 與 `Access-Control-Allow-Credentials` 這樣的標頭，告訴瀏覽器哪些其他來源可以讀取它的回應（[Fetch Standard: CORS protocol](https://fetch.spec.whatwg.org/#http-cors-protocol)）。

CORS 只是放寬同源政策（same-origin policy）。伺服器允許的每個來源，都能讀取該伺服器回傳給使用者瀏覽器的內容，因此 CORS 設定其實就是一份你信任可接觸使用者資料的來源清單。本 cheat sheet 說明如何設定 CORS，才不會暴露超出預期的內容。測試方面請參考 [WSTG-CLNT-07 Testing Cross Origin Resource Sharing](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/11-Client-side_Testing/07-Testing_Cross_Origin_Resource_Sharing/)。

## CORS 能保護與不能保護的事

- **CORS 不是存取控制。** 它由瀏覽器強制執行，而且只對在瀏覽器中執行的指令碼有效。指令碼無法更改 `Origin` 標頭（[MDN: Forbidden request header](https://developer.mozilla.org/en-US/docs/Glossary/Forbidden_request_header)），但任何其他用戶端都可以送出任意的 `Origin`。請在伺服器上對每個請求進行驗證與授權，就當作 CORS 不存在一樣。
- **CORS 無法防止 CSRF。** 有些跨來源請求（例如表單的 `POST`）不會經過預檢（preflight）就送出，所以即使回應無法被讀取，伺服器仍會處理它們（[MDN: Simple requests](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS#simple_requests)、[PortSwigger: CORS](https://portswigger.net/web-security/cors)）。請使用 [Cross-Site Request Forgery Prevention Cheat Sheet](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md) 中的防禦措施。
- **不送出 CORS 標頭才是安全的預設。** 只在另一個來源確實需要讀取的端點上才加上它們。

## 允許來源

將 `Origin` 請求標頭與一份固定的完整來源（協定、主機與連接埠）允許清單比對，只有完全相符時，才在 `Access-Control-Allow-Origin` 中回傳該值。大多數 CORS 漏洞都來自這個檢查做錯了（[PortSwigger: Errors parsing Origin headers](https://portswigger.net/web-security/cors#errors-parsing-origin-headers)）：

- **不要未經檢查就反射 `Origin` 標頭。** 搭配 `Access-Control-Allow-Credentials: true` 時，這會讓任何網站都能讀取已驗證的回應。
- **不要比對前綴、後綴或寬鬆的正規表達式。** 用後綴檢查 `example.com` 也會放行 `attackerexample.com`，而用前綴檢查則會放行 `example.com.attacker.net`。在正規表達式中，請跳脫點號並錨定頭尾。
- **不要允許 `null`。** 沙箱化（sandboxed）文件以及 `data:` 或 `file:` URL 會送出 `Origin: null`，而且任何網站都可以建立這類文件（[MDN: Access-Control-Allow-Origin](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Access-Control-Allow-Origin)）。
- **只允許 HTTPS 來源。** 允許 `http://` 來源，會讓能對該來源注入內容的網路攻擊者讀取回應（[PortSwigger: Breaking TLS with poorly configured CORS](https://portswigger.net/web-security/cors#breaking-tls-with-poorly-configured-cors)）。
- **避免信任所有子網域。** 被允許的來源是完全受信任的，因此任何一個被允許的子網域上只要有跨站指令碼（XSS）漏洞，攻擊者就能讀取你的回應（[PortSwigger: Exploiting XSS via CORS trust relationships](https://portswigger.net/web-security/cors#exploiting-xss-via-cors-trust-relationships)）。請列出確實需要存取的特定來源。

以下是 Express 中的最小檢查範例，假設允許清單由應用程式維護，而不是由輸入建立：

```javascript
const allowedOrigins = new Set(['https://app.example.com', 'https://admin.example.com']);

const origin = req.headers.origin;
if (origin && allowedOrigins.has(origin)) {
  res.setHeader('Access-Control-Allow-Origin', origin);
}
res.append('Vary', 'Origin');
```

建議使用框架本身的 CORS 支援，而不是手動寫入標頭，並確認其選項實際上做了什麼：

- Express `cors`：`origin: true` 會反射任何請求來源。請改為傳入精確來源的陣列（[Express cors middleware](https://expressjs.com/en/resources/middleware/cors.html#configuration-options)）。
- Spring：用 `allowedOrigins` 列出精確的來源。啟用憑證時，`allowedOriginPatterns` 可接受模式，因此請讓模式像 `allowedOrigins` 一樣狹窄（[Spring CORS: Credentialed Requests](https://docs.spring.io/spring-framework/reference/web/webmvc-cors.html#mvc-cors-credentialed-requests)）。
- ASP.NET Core：使用 `WithOrigins`。Microsoft 將 `AllowAnyOrigin` 或 `SetIsOriginAllowed(_ => true)` 搭配 `AllowCredentials` 稱為不安全的設定（[ASP.NET Core: Enable CORS](https://learn.microsoft.com/en-us/aspnet/core/security/cors#set-the-allowed-origins)）。
- 使用 `django-cors-headers` 的 Django：優先使用 `CORS_ALLOWED_ORIGINS`，而不是 `CORS_ALLOWED_ORIGIN_REGEXES` 與 `CORS_ALLOW_ALL_ORIGINS`（[django-cors-headers](https://github.com/adamchainz/django-cors-headers#configuration)）。

## 憑證

`Access-Control-Allow-Credentials: true` 讓跨來源的指令碼可以讀取包含憑證（cookie、TLS 用戶端憑證或 HTTP 驗證）的請求之回應（不包含由指令碼自己設定在 `Authorization` 標頭中的權杖）。它並不決定是否送出 cookie：那取決於請求的憑證模式與 cookie 的 `SameSite` 屬性，所以伺服器仍會處理該請求，瀏覽器只是不讓指令碼取得回應。Fetch Standard 將共用這類回應稱為「相當不安全」（rather unsafe），並警告其中的混淆代理人（confused deputy）問題（[Fetch Standard: CORS protocol and credentials](https://fetch.spec.whatwg.org/#cors-protocol-and-credentials)）。

- 只對需要的端點與來源啟用憑證，並將公開、免驗證的端點分開。
- 對於帶憑證的請求，瀏覽器會拒絕 `Access-Control-Allow-Origin: *`，所以想使用憑證的伺服器必須指明來源（[MDN: Credentialed requests and wildcards](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS#credentialed_requests_and_wildcards)）。不要用反射請求來源的方式來繞過這一點。
- 不帶憑證的 `Access-Control-Allow-Origin: *` 適用於真正公開的資料，例如公開 API 或靜態資源。不要把它用在取決於使用者網路位置或其他環境性（ambient）存取權的回應上，請見[內部網路服務](#internal-network-services)。

## 預檢與快取

- **只要 `Access-Control-Allow-Origin` 取決於請求的 `Origin`，就要送出 `Vary: Origin`。** 否則，快取可能會把帶有某個來源之 CORS 標頭的回應提供給另一個來源（[Fetch Standard: CORS protocol and HTTP caches](https://fetch.spec.whatwg.org/#cors-protocol-and-http-caches)）。
- **不要把預檢當作授權。** 回應預檢時不要要求工作階段或用戶端憑證，絕不要在預檢上執行任何動作，並對實際的請求進行授權。依據 Fetch Standard，預檢的 `OPTIONS` 請求不得包含憑證（[Fetch Standard: CORS protocol and credentials](https://fetch.spec.whatwg.org/#cors-protocol-and-credentials)），但有些瀏覽器在 TLS 用戶端憑證上偏離了這項要求：
    - 以 Chromium 為基礎的瀏覽器會在 CORS 預檢請求中送出 TLS 用戶端憑證（[Chromium issue 40089326](https://issues.chromium.org/issues/40089326)）。
    - 當啟用 `network.cors_preflight.allow_client_cert` 偏好設定時，Firefox 允許這種行為（[Firefox bug #1511151](https://bugzil.la/1511151)）。
- **將 `Access-Control-Allow-Methods` 與 `Access-Control-Allow-Headers` 限制在用戶端所需的範圍**，並讓 `Access-Control-Max-Age` 夠短，使策略的變更能在合理時間內生效。瀏覽器本身也會設上限：Chromium 為 2 小時、Firefox 為 24 小時，缺少該標頭時則使用 5 秒（[MDN: Preflighted requests](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS#preflighted_requests)、[MDN: Access-Control-Max-Age](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Access-Control-Max-Age)）。
- **將用戶端需要的回應標頭列在 `Access-Control-Expose-Headers` 中。** 預設情況下指令碼只能讀取 CORS 安全清單（CORS-safelisted）內的回應標頭，因此像 `X-Total-Count` 這樣的標頭即使對被允許的來源也是隱藏的。只公開本來就要給用戶端使用的標頭（[MDN: Access-Control-Expose-Headers](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Access-Control-Expose-Headers)）。

## 內部網路服務

公開網站可以讓使用者的瀏覽器向 `localhost` 或內部網路上的服務送出請求，而這些服務是攻擊者無法直接連到的。如果這類服務以 `Access-Control-Allow-Origin: *` 回應，攻擊網站即使沒有憑證也能讀取其回應（[PortSwigger: Intranets and CORS without credentials](https://portswigger.net/web-security/cors#intranets-and-cors-without-credentials)）。

- 不要從內部服務或本機開發伺服器送出寬鬆的 CORS 標頭。
- 要求內部與本機服務進行驗證，而不是仰賴它們無法被連到。
- 提案中的 [Local Network Access](https://wicg.github.io/local-network-access/) 規範為這類請求加入了使用者權限，但不要依賴瀏覽器一定會強制執行它。

## 參考資料

- [Fetch Standard: CORS protocol](https://fetch.spec.whatwg.org/#http-cors-protocol)
- [MDN: Cross-Origin Resource Sharing (CORS)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS)
- [MDN: Access-Control-Expose-Headers](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Access-Control-Expose-Headers)
- [MDN: Access-Control-Max-Age](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Access-Control-Max-Age)
- [OWASP WSTG-CLNT-07 Testing Cross Origin Resource Sharing](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/11-Client-side_Testing/07-Testing_Cross_Origin_Resource_Sharing/)
