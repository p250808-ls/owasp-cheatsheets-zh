# HTTP 安全回應標頭 Cheat Sheet

## 簡介

HTTP 標頭（HTTP Headers）是提升網站安全的絕佳助力，而且實作簡單。適當的 HTTP 回應標頭可以協助防範跨站指令碼攻擊（Cross-Site Scripting）、點擊劫持（Clickjacking）、資訊洩漏等安全弱點。

在本 Cheat Sheet 中，我們將檢視所有與安全相關的 HTTP 標頭與建議的設定，並針對較複雜的標頭參考其他資料來源。

## 安全標頭

### X-Frame-Options

`X-Frame-Options` HTTP 回應標頭可用來表明瀏覽器是否應被允許在 `<frame>`、`<iframe>`、`<embed>` 或 `<object>` 中渲染某個頁面。網站可以藉此確保其內容不會被嵌入其他網站，進而避免[點擊劫持](https://owasp.org/www-community/attacks/Clickjacking)攻擊。

對於支援的瀏覽器而言，Content Security Policy（CSP）的 frame-ancestors 指令已取代 X-Frame-Options（[來源](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Frame-Options)）。

X-Frame-Options 標頭只有在包含它的 HTTP 回應中有可供互動的內容（例如連結、按鈕）時才有用。如果 HTTP 回應是重新導向，或是回傳 JSON 資料的 API，X-Frame-Options 並不提供任何安全保護。

#### 建議

如果可能，請使用 Content Security Policy（CSP）的 frame-ancestors 指令。

不要允許該頁面顯示在框架中。
> `X-Frame-Options: DENY`

### X-XSS-Protection

HTTP `X-XSS-Protection` 回應標頭是 Internet Explorer、Chrome 與 Safari 的一項功能，當偵測到反射型跨站指令碼（XSS）攻擊時，會停止頁面載入。

警告：雖然這個標頭可以保護尚未支援 CSP 的舊版網頁瀏覽器的使用者，但在某些情況下，這個標頭可能在原本安全的網站中造成 XSS 弱點[來源](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-XSS-Protection)。

#### 建議

使用會停用內嵌 JavaScript 的 Content Security Policy（CSP）。

不要設定這個標頭，或明確將其關閉。
> `X-XSS-Protection: 0`

詳細資訊請參閱 [Mozilla X-XSS-Protection](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-XSS-Protection)。

### X-Content-Type-Options

`X-Content-Type-Options` HTTP 回應標頭由伺服器使用，向瀏覽器表明應該遵循 Content-Type 標頭中所宣告的 MIME 型別，而不是自行猜測。

這個標頭用來阻擋瀏覽器的 [MIME 型別嗅探（MIME type sniffing）](https://developer.mozilla.org/en-US/docs/Web/HTTP/Basics_of_HTTP/MIME_types#mime_sniffing)，這種嗅探可能把不可執行的 MIME 型別轉變成可執行的 MIME 型別（[MIME 混淆攻擊](https://blog.mozilla.org/security/2016/08/26/mitigating-mime-confusion-attacks-in-firefox/)）。

#### 建議

在整個網站中正確設定 Content-Type 標頭。

> `X-Content-Type-Options: nosniff`

### Referrer-Policy

`Referrer-Policy` HTTP 標頭控制請求中應包含多少參照來源（referrer）資訊（透過 Referer 標頭送出）。

#### 建議

現代瀏覽器預設為 [`strict-origin-when-cross-origin`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy#strict-origin-when-cross-origin)：同源（same-origin）請求會在 `Referer` 標頭中包含來源、路徑與查詢字串；跨源請求只包含來源，但 HTTPS 到 HTTP 的請求則會省略該標頭。請明確設定該標頭，而不要依賴瀏覽器預設值。

> `Referrer-Policy: strict-origin-when-cross-origin`

- *注意：* 關於設定此標頭的更多資訊，請參閱 [Mozilla Referrer-Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Referrer-Policy)。

### Content-Type

[`Content-Type`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Type) 表示（representation）標頭，用來表明資源的原始媒體型別（在為傳送而套用任何內容編碼之前）。如果設定不正確，資源（例如圖片）可能被解讀為 HTML，從而使 XSS 弱點成為可能。

雖然建議總是正確設定 `Content-Type` 標頭，但只有在內容預期由用戶端渲染，而且資源不受信任（由使用者提供或修改）時，才會構成弱點。

#### 建議

> `Content-Type: text/html; charset=UTF-8`

- *注意：* `charset` 屬性對於防止 **HTML** 頁面中的 XSS 是必要的
- *注意*：`Content-Type` 可以是任何可能的 [MIME 型別](https://developer.mozilla.org/en-US/docs/Web/HTTP/Basics_of_HTTP/MIME_types)

### Cache-Control

`Cache-Control` 標頭定義瀏覽器與中介快取（intermediate cache）如何快取回應。

#### 建議

- 對敏感的回應使用 [`no-store`](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5)，以禁止符合規範的 HTTP 快取儲存它。
- 使用 `private`，只允許在非共用（使用者專屬）的快取中快取，並防止儲存在共用快取中（請注意，私有快取仍可能將回應持久化）。
- 避免對敏感或受保護的內容依賴預設的快取行為。
- 請注意 `no-cache` 並不會阻止快取；它允許快取儲存回應，但要求在重複使用之前，先向來源伺服器重新驗證。

`no-store` 並不控制每一種儲存機制：[Cache API 並不遵守 HTTP 快取標頭](https://developer.mozilla.org/en-US/docs/Web/API/Cache)。請明確將敏感回應排除在應用程式管理的快取之外，並移除既有的敏感項目；請參閱[離線應用程式](HTML5_Security_Cheat_Sheet.md#offline-applications)。

#### 參考資料

- [MDN - Cache-Control](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cache-Control)

### Set-Cookie

[`Set-Cookie`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie) HTTP 回應標頭用來從伺服器向使用者代理程式（user agent）傳送 cookie，讓使用者代理程式之後可以將它送回伺服器。若要傳送多個 cookie，應在同一個回應中傳送多個 Set-Cookie 標頭。

它本身並不是安全標頭，但其安全屬性至關重要。

#### 建議

- 關於 cookie 設定選項的詳細說明，請閱讀 [Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#cookies)。

### Strict-Transport-Security（HSTS）

HTTP [`Strict-Transport-Security`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security) 回應標頭（常縮寫為 HSTS）指示瀏覽器只能使用 HTTPS 存取該網站，即使使用者嘗試透過 HTTP 連線也一樣。

#### 建議

> `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`

- *注意*：使用此標頭之前，請仔細閱讀它的運作方式。如果 HSTS 標頭設定錯誤，或所使用的 SSL/TLS 憑證有問題，合法使用者可能無法存取該網站。例如，如果 HSTS 標頭被設定為非常長的期間，而 SSL/TLS 憑證過期或被撤銷，合法使用者可能無法存取該網站，直到 HSTS 標頭的期間屆滿為止。

在申請納入 preload 之前，請參閱 [HSTS preload 要求](https://hstspreload.org/)。

更多資訊請查看 [HTTP Strict Transport Security Cheat Sheet](HTTP_Strict_Transport_Security_Cheat_Sheet.md)。

### Expect-CT ❌

`Expect-CT` 標頭讓網站可以選擇加入憑證透明度（Certificate Transparency，CT）要求的回報。鑒於主流用戶端現在都要求通過 CT 認證，剩下的唯一價值，是把這類情況回報到標頭中指定的 report-uri 值。這個標頭現在較偏向偵測／回報，而非強制執行。

#### 建議

不要使用它。Mozilla [建議](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Expect-CT)避免使用它，並在可能的情況下將其從既有程式碼中移除。

### Content-Security-Policy（CSP）

Content Security Policy（CSP）是一項安全功能，用來指定允許在網站或網頁應用程式上載入的內容來源。它是額外的一層安全防護，有助於偵測並緩解某些類型的攻擊，包括跨站指令碼（XSS）與資料注入攻擊。這些攻擊的用途五花八門，從竊取資料、篡改網站，到散布惡意程式碼都有。

- *注意*：這個標頭適合套用在可以載入並解譯指令碼與程式碼的頁面上，但對於回傳不會被渲染之內容的 REST API 回應，可能沒有意義。

#### 建議

Content Security Policy 的設定與維護都很複雜。關於自訂選項的說明，請閱讀 [Content Security Policy Cheat Sheet](Content_Security_Policy_Cheat_Sheet.md)

### Access-Control-Allow-Origin

如果你不使用這個標頭，你的網站預設就受到同源政策（Same Origin Policy，SOP）的保護。這個標頭的作用，是在特定情況下放寬這項控制。

`Access-Control-Allow-Origin` 是一個 CORS（跨來源資源共用，cross-origin resource sharing）標頭。這個標頭表明與它相關的回應是否可以與來自指定來源的請求端程式碼共用。換句話說，如果 siteA 向 siteB 請求某個資源，siteB 應該在其 `Access-Control-Allow-Origin` 標頭中表明允許 siteA 擷取該資源；否則，該存取會因同源政策（SOP）而被封鎖。

#### 建議

如果你要使用它，請設定特定的[來源（origin）](https://developer.mozilla.org/en-US/docs/Glossary/Origin)，而不是 `*`。詳細資訊請查看 [Access-Control-Allow-Origin](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Access-Control-Allow-Origin)。
> `Access-Control-Allow-Origin: https://yoursite.com`

- *注意*：依你的需求而定，可能需要使用 '\*'。例如，對於應該可從任何來源存取的公開 API，可能需要允許 '\*'。

### Access-Control-Allow-Credentials

[`Access-Control-Allow-Credentials`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Access-Control-Allow-Credentials) HTTP 回應標頭表明，當請求的憑證模式（credentials mode）為 `include` 時，瀏覽器是否可以向前端 JavaScript 公開跨來源回應。它唯一有效的值是 `true`；當不需要憑證時，請省略該標頭。

#### 建議

- 只有在應用程式需要時，才啟用帶憑證的跨來源請求。
- 只能將 `Access-Control-Allow-Credentials: true` 與從受信任來源的精確比對允許清單中選出的 `Access-Control-Allow-Origin` 值一起送出。絕不要允許 `null` 來源。
- 對於帶憑證的 CORS 請求，絕不要對 `Access-Control-Allow-Origin` 使用萬用字元（`*`）。必須改為指定一個明確、列於允許清單中的來源。
- 只要 `Access-Control-Allow-Origin` 回應值取決於請求的 `Origin` 標頭，就送出 `Vary: Origin`。

關於安全的 cookie 設定，請參閱 [Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#cookies)。

**範例：**

> ```http
> Access-Control-Allow-Origin: https://trusted-site.com
> Access-Control-Allow-Credentials: true
> Vary: Origin
> ```

關於帶憑證的 CORS 及其安全影響的更多資訊，請參閱 [CORS Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/CORS_Security_Cheat_Sheet.html)。

### Cross-Origin-Opener-Policy（COOP）

HTTP `Cross-Origin-Opener-Policy`（COOP）回應標頭讓你能夠確保頂層文件不會與跨來源文件共用瀏覽情境群組（browsing context group）。

這個標頭與下方說明的 Cross-Origin-Embedder-Policy（COEP）及 Cross-Origin-Resource-Policy（CORP）搭配運作。

這個機制可防範像 Spectre 這類攻擊，這類攻擊可以跨越由同源政策（SOP）為同一瀏覽情境群組中的資源所建立的安全邊界。

由於這些標頭與瀏覽器密切相關，套用到 REST API 或非瀏覽器的用戶端上可能沒有意義。

#### 建議

將瀏覽情境完全隔離，只與同源文件共用。
> `Cross-Origin-Opener-Policy: same-origin`

### Cross-Origin-Embedder-Policy（COEP）

HTTP [`Cross-Origin-Embedder-Policy`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cross-Origin-Embedder-Policy)（COEP）回應標頭可防止文件載入任何未明確授予該文件權限（使用 [CORP](#cross-origin-resource-policy-corp) 或 CORS）的跨來源資源。

- *注意*：啟用它會封鎖未正確設定的跨來源資源載入。

#### 建議

文件只能載入來自同一來源的資源，或是明確標示為可由其他來源載入的資源。
> `Cross-Origin-Embedder-Policy: require-corp`

- *注意*：`crossorigin` 屬性會以 CORS 模式請求資源。資源伺服器必須[透過 CORS 允許該請求](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cross-Origin-Embedder-Policy#require-corp)；單憑該屬性並不會授予權限：
- `<img src="https://thirdparty.com/img.png" crossorigin>`

### Cross-Origin-Resource-Policy（CORP）

[`Cross-Origin-Resource-Policy`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cross-Origin-Resource-Policy)（CORP）標頭讓你能夠控制哪些來源被授權可以引入某個資源。它是對抗像 [Spectre](https://meltdownattack.com/) 這類攻擊的強力防禦，因為它讓瀏覽器能在特定回應進入攻擊者的程序之前就將其封鎖。

#### 建議

將目前資源的載入限制在僅限該網站及其子網域。
> `Cross-Origin-Resource-Policy: same-site`

### Permissions-Policy（前身為 Feature-Policy）

Permissions-Policy 讓你能控制哪些來源可以使用哪些瀏覽器功能，無論是在頂層頁面還是嵌入的框架中。對於每一個由 Feature Policy 控制的功能，只有在其來源與允許的來源清單相符時，該功能才會在目前的文件或框架中啟用。這表示你可以將網站設定為永遠不允許啟動相機或麥克風。這可以防止注入攻擊（例如 XSS）啟用相機、麥克風或其他瀏覽器功能。

更多資訊：[Permissions-Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Permissions-Policy)

#### 建議

請設定它，並停用你的網站不需要的所有功能，或只允許授權的網域使用：
> `Permissions-Policy: geolocation=(), camera=(), microphone=()`

- *注意*：這個範例對所有網域停用了地理位置、相機與麥克風。

### Server

[`Server`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Server) 標頭描述處理該請求的來源伺服器（也就是產生回應的伺服器）所使用的軟體。

它並不是安全標頭，但它的使用方式與安全有關。

#### 建議

移除這個標頭，或設定不具資訊性的值。
> `Server: webserver`

- *注意*：請記住，攻擊者還有其他方法可以辨識伺服器技術的指紋。

### X-Powered-By

`X-Powered-By` 標頭描述網頁伺服器所使用的技術。這項資訊會讓伺服器暴露給攻擊者。攻擊者可以利用這個標頭中的資訊，更容易找到弱點。

#### 建議

移除所有 `X-Powered-By` 標頭。

- *注意*：請記住，攻擊者還有其他方法可以辨識你的技術堆疊的指紋。

### X-AspNet-Version

提供關於 .NET 版本的資訊。

#### 建議

停用傳送這個標頭。在你的 `web.config` 的 `<system.web>` 區段中加入下面這行以移除它。

```xml
<httpRuntime enableVersionHeader="false" />
```

- *注意*：請記住，攻擊者還有其他方法可以辨識你的技術堆疊的指紋。

### X-AspNetMvc-Version

提供關於 .NET 版本的資訊。

#### 建議

停用傳送這個標頭。若要移除 `X-AspNetMvc-Version` 標頭，請在 `Global.asax` 檔案中加入下面這行。

```lang-none
MvcHandler.DisableMvcResponseHeader = true;
```

- *注意*：請記住，攻擊者還有其他方法可以辨識你的技術堆疊的指紋。

### X-Robots-Tag

HTTP `X-Robots-Tag` 回應標頭控制搜尋引擎與其他自動化爬蟲如何索引並顯示 PDF、圖片及其他非 HTML 內容等資源。
它的功能與 `<meta name="robots">` 標籤類似，但是透過 HTTP 回應標頭套用，因此更具彈性（例如適用於非 HTML 檔案或全伺服器規則）。

```none
X-Robots-Tag: noindex, nofollow
```

- **注意：** 只有遵守規範的爬蟲才會遵循這些指令，而且它們仍必須先送出 HTTP 請求讀取標頭，才能決定如何處理該內容。

#### 建議

使用 `X-Robots-Tag` 標頭來控制爬蟲的行為：

- 對於你不想被索引的**私人或敏感內容**：

  > `X-Robots-Tag: noindex, nofollow`
  > 這會防止遵守規範的搜尋引擎索引該資源，或追蹤其上的連結。

- 對於你希望被索引且容易被發現的**公開內容**（例如文件、資料集）：

  > `X-Robots-Tag: index, follow`
  > 這允許搜尋引擎索引該資源，並追蹤其連結。

你也可以依需求使用其他指令，例如 `noarchive`、`nosnippet` 或 `noimageindex`。
伺服器設定可以選擇性地套用這個標頭，例如只套用在特定的檔案類型（如 PDF 或圖片）。

### X-DNS-Prefetch-Control

`X-DNS-Prefetch-Control` HTTP 回應標頭控制 DNS 預先擷取（prefetching），這是一項瀏覽器會主動對使用者可能選擇追蹤的連結，以及文件所引用項目（包括圖片、CSS、JavaScript 等）的 URL 進行網域名稱解析的功能。

#### 建議

瀏覽器的預設行為是執行 DNS 快取，這對大多數網站都很好。
如果你無法控制網站上的連結，你可能會想將值設為 `off` 以停用 DNS 預先擷取，避免向那些網域洩漏資訊。

> `X-DNS-Prefetch-Control: off`

- *注意*：不要把這項功能依賴在任何正式環境中敏感的事項上：它並非標準，也沒有被完整支援，且各瀏覽器的實作可能不同。

### Public-Key-Pins（HPKP）❌

HTTP `Public-Key-Pins` 回應標頭過去用來把特定的密碼學公開金鑰與網頁伺服器建立關聯，以緩解使用偽造憑證的中間人攻擊（MITM）。它已於 2018 年從 Chromium 移除，所有現代瀏覽器均不支援。

#### 建議

不要使用。請從正式環境中移除任何 `Public-Key-Pins` 或 `Public-Key-Pins-Report-Only` 標頭。請依賴憑證透明度（CT）與 CAA DNS 記錄，它們能提供更優越的入侵偵測，且沒有固定（pinning）在營運上的脆弱性。

### 安全的檔案下載標頭

提供使用者上傳的檔案時，應使用適當的 HTTP 標頭，以防止在瀏覽器中被非預期地執行。

- 使用 `Content-Disposition: attachment` 強制下載，而不是以內嵌方式渲染。
- 對未知或二進位檔案使用 `Content-Type: application/octet-stream`。
- 確保設定 `X-Content-Type-Options: nosniff`，以防止 MIME 型別嗅探。

這些標頭有助於降低跨站指令碼（XSS）與非預期檔案執行等風險。

## 在不同技術中新增 HTTP 標頭

### PHP

下方的範例程式碼在 PHP 中設定 `X-Frame-Options` 標頭。

```php
header("X-Frame-Options: DENY");
```

### Apache

下面是在 Apache 中設定 `X-Frame-Options` 標頭的 `.htaccess` 範例設定。

如 [Apache 文件](https://httpd.apache.org/docs/2.4/mod/mod_headers.html#header)所述，`Header set`（預設為 `onsuccess`）與 `Header always set` 是對不同的內部標頭表進行操作。

在某些情況下，兩個標頭表可能都會被使用，如果在兩種情境中都設定了同一個標頭，就可能產生重複的標頭。

如果需要完全移除某個標頭，應該在兩種情境（`onsuccess` 與 `always`）中都將其取消設定（unset）。

為了避免重複，並確保該標頭在所有回應中都會送出，請先取消設定它，再使用 `always set`：

```lang-bsh
<IfModule mod_headers.c>
  Header unset X-Frame-Options
  Header always set X-Frame-Options "DENY"
</IfModule>
```

### IIS

將下列設定加入你在 IIS 中的 `Web.config`，以送出 `X-Frame-Options` 標頭。

```xml
<system.webServer>
...
 <httpProtocol>
   <customHeaders>
     <add name="X-Frame-Options" value="DENY" />
   </customHeaders>
 </httpProtocol>
...
</system.webServer>
```

### HAProxy

將下面這行加入你的 front-end、listen 或 backend 設定，以送出 `X-Frame-Options` 標頭。

```lang-none
http-response set-header X-Frame-Options DENY
```

### Nginx

下面是一個範例設定，它在 Nginx 中設定 `X-Frame-Options` 標頭。請注意，如果沒有 `always` 選項，該標頭只會在特定的狀態碼下送出，如 [nginx 文件](https://nginx.org/en/docs/http/ngx_http_headers_module.html#add_header)所述。

```lang-none
add_header "X-Frame-Options" "DENY" always;
```

另外請注意，只有在目前層級沒有定義任何 `add_header` 指令時，`add_header` 指令才會從上一個設定層級繼承，如 [nginx 文件](https://nginx.org/en/docs/http/ngx_http_headers_module.html#add_header)所述。例如，在 `location` 區塊內加入 `add_header Cache-Control "no-cache";`，會讓該 location 無聲地丟掉外層 `server` 區塊所設定的每一個安全標頭。請在每個這類區塊中重複設定安全標頭、把它們放在以 `include` 引入的共用檔案中，或者從 nginx 1.29.3 起，設定 [`add_header_inherit merge;`](https://nginx.org/en/docs/http/ngx_http_headers_module.html#add_header_inherit)，以保留上一層級的標頭。

當 Nginx 代理一個已經會送出安全標頭的應用程式時，`add_header` 並不會取代它們：回應會同時帶有兩份副本，其值可能互相衝突（例如應用程式送出 `X-Frame-Options: DENY`，而 Nginx 送出 `SAMEORIGIN`）。請只在其中一層設定每個標頭，或是在加入你自己的標頭之前，先用 [`proxy_hide_header`](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_hide_header) 丟掉上游的副本：

```lang-none
proxy_hide_header X-Frame-Options;
add_header "X-Frame-Options" "DENY" always;
```

### Express

你可以使用 [helmet](https://www.npmjs.com/package/helmet) 在 Express 中設定 HTTP 標頭。下面的程式碼是新增 `X-Frame-Options` 標頭的範例。

```javascript
const helmet = require('helmet');
const app = express();
// Sets "X-Frame-Options: SAMEORIGIN"
app.use(
 helmet.frameguard({
   action: "sameorigin",
 })
);
```

## 測試安全標頭是否正確實作

### Mozilla Observatory

[Mozilla Observatory](https://observatory.mozilla.org/) 是一個線上工具，可協助你檢查網站的標頭狀態。

### SmartScanner

[SmartScanner](https://www.thesmartscanner.com/) 有專門用來測試 HTTP 標頭安全性的[測試設定檔](https://www.thesmartscanner.com/docs/configuring-security-tests)。
線上工具通常只測試指定網址的首頁。但 SmartScanner 會掃描整個網站。因此，你可以確保你所有的網頁都有正確的 HTTP 標頭。

## 參考資料

- [MDN Web Docs: X-Content-Type-Options](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Content-Type-Options)
- [MDN Web Docs: Cross-Origin-Opener-Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cross-Origin-Opener-Policy)
- [OWASP Secure Headers Project: Response Headers](https://secure-headers-project.owasp.org/response-headers/)
