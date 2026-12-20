# 伺服器端請求偽造防範 Cheat Sheet

## 簡介

本 Cheat Sheet 的目標，是提供防護[伺服器端請求偽造（Server Side Request Forgery）](https://www.acunetix.com/blog/articles/server-side-request-forgery-vulnerability/)（SSRF）攻擊的建議。

本 Cheat Sheet 將著重於防禦的角度，不會說明如何執行這種攻擊。安全研究人員 [Orange Tsai](https://twitter.com/orange_8361) 的這場[演講](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_Orange_Tsai_Talk.pdf)，以及這份[文件](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_SSRF_Bible.pdf)，提供了如何執行這類攻擊的技術。

## 背景

SSRF 是一種攻擊途徑，它濫用應用程式，使其與內部／外部網路或機器本身互動。促成這種途徑的因素之一，是對 URL 的處理不當，如下列範例所示：

- 位於外部伺服器上的圖片（*例如*使用者輸入自己頭像的圖片 URL，讓應用程式下載並使用）。
- 對受使用者影響的內容進行伺服器端轉譯，例如 HTML 轉 PDF，或圖片與影片轉換，此時引擎會擷取文件中找到的 URL（請參閱[伺服器端文件與媒體轉譯 Cheat Sheet](Server_Side_Document_and_Media_Rendering_Cheat_Sheet.md)）。
- 自訂 [WebHook](https://en.wikipedia.org/wiki/Webhook)（使用者必須指定 Webhook 處理常式或回呼 URL）。
- 為了提供特定功能而與另一個服務互動的內部請求。多半情況下，使用者資料會一併送出以供處理，如果處理不當，就可能遭受特定的注入攻擊。

## SSRF 常見流程概覽

![SSRF Common Flow](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_SSRF_Common_Flow.png)

*附註：*

- SSRF 不限於 HTTP 協定。一般而言，第一個請求是 HTTP，但在應用程式本身執行第二個請求的情況下，它可能使用不同的協定（*例如* FTP、SMB、SMTP 等）與協定方案（scheme）（*例如* `file://`、`phar://`、`gopher://`、`data://`、`dict://` 等）。
- 如果應用程式有 [XML 外部實體（XML eXternal Entity，XXE）注入](https://portswigger.net/web-security/xxe)漏洞，就可能被利用來執行 [SSRF 攻擊](https://portswigger.net/web-security/xxe#exploiting-xxe-to-perform-ssrf-attacks)，請參閱 [XXE cheat sheet](XML_External_Entity_Prevention_Cheat_Sheet.md) 以了解如何防止暴露於 XXE。

## 情況

依據應用程式的功能與需求，SSRF 可能發生的基本情況有兩種：

- 應用程式只能向**已識別且受信任的應用程式**發送請求：這是可以採用[允許清單（allowlist）](https://en.wikipedia.org/wiki/Whitelisting)做法的情況。
- 應用程式可以向**任何外部 IP 位址或網域名稱**發送請求：這是無法採用[允許清單](https://en.wikipedia.org/wiki/Whitelisting)做法的情況。

因為這兩種情況差異很大，本 Cheat Sheet 將分別說明對它們的防禦。

### 情況 1：應用程式只能向已識別且受信任的應用程式發送請求

有時，應用程式需要向另一個應用程式（通常位於另一個網路）發出請求，以執行特定任務。依據業務情境，這項功能的運作需要使用者輸入。

#### 範例

 > 以一個網頁應用程式為例，它接收並使用來自使用者的個人資訊，例如名字、姓氏、出生日期等，以在內部人資系統中建立個人檔案。依設計，該網頁應用程式必須使用人資系統能理解的協定與其通訊，以處理那些資料。
 > 基本上，使用者無法直接連到人資系統，但如果負責接收使用者資訊的網頁應用程式有 SSRF 漏洞，使用者就可以利用它來存取人資系統。
 > 使用者把網頁應用程式當作通往人資系統的代理。

允許清單做法是可行的選項，因為由 *VulnerableApplication* 呼叫的內部應用程式，在技術／業務流程中是明確識別的。可以說，所需的呼叫只會指向那些已識別且受信任的應用程式。

#### 可用的防護

在**應用程式**層與**網路**層都可以採取多項防護措施。為了套用**縱深防禦**原則，這兩層都會針對這類攻擊進行強化。

##### 應用程式層

首先想到的防護是[輸入驗證](Input_Validation_Cheat_Sheet.md)。

基於這一點，接著想到的問題是：*如何執行這項輸入驗證？*

如 [Orange Tsai](https://twitter.com/orange_8361) 在其[演講](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_Orange_Tsai_Talk.pdf)中所示，依據所使用的程式語言，解析器可能被濫用。一種可能的對策，是在使用輸入驗證時套用[允許清單做法](Input_Validation_Cheat_Sheet.md#allowlist-vs-denylist)，因為多半情況下，預期從使用者取得的資訊格式整體上是已知的。

傳送給內部應用程式的請求將依據下列資訊：

- 包含業務資料的字串。
- IP 位址（V4 或 V6）。
- 網域名稱。
- URL。

**注意：** 請在你的網頁用戶端中停用跟隨[重新導向](https://developer.mozilla.org/en-US/docs/Web/HTTP/Redirections)的支援，以防止繞過輸入驗證，詳見這份[文件](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_SSRF_Bible.pdf)中的 `Exploitation tricks > Bypassing restrictions > Input validation > Unsafe redirect` 一節。

###### 字串

在 SSRF 的情境下，可以加入驗證，以確保輸入字串符合預期的業務／技術格式。

如果輸入資料的格式簡單（*例如*權杖、郵遞區號等），可以使用[正規表示式（regex）](https://www.regular-expressions.info/)來確保接收到的資料在安全上是有效的。否則，應使用 `string` 物件可用的函式庫來進行驗證，因為複雜格式的正規表示式難以維護，且極易出錯。

假設使用者輸入與網路無關，且由使用者的個人資訊組成。

範例：

```java
//Regex validation for a data having a simple format
if(Pattern.matches("[a-zA-Z0-9\\s\\-]{1,50}", userInput)){
    //Continue the processing because the input data is valid
}else{
    //Stop the processing and reject the request
}
```

###### IP 位址

在 SSRF 的情境下，有 2 種可能要執行的驗證：

1. 確保所提供的資料是有效的 IP V4 或 V6 位址。
2. 確保所提供的 IP 位址屬於已識別且受信任的應用程式的 IP 位址之一。

第一層驗證可以使用依所用技術而定、能確保 IP 位址格式安全的函式庫來套用（這裡建議使用函式庫選項，以便將 IP 位址格式的管理交給它，並善用經過實戰考驗的驗證函式）：

> 已針對所建議的函式庫，驗證它們是否暴露於這篇[文章](https://medium.com/@vickieli/bypassing-ssrf-protection-e111ae70727b)所述的繞過方式（十六進位、八進位、Dword、URL 與混合編碼）。

- **JAVA：** [Apache Commons Validator](http://commons.apache.org/proper/commons-validator/) 函式庫中的方法 [InetAddressValidator.isValid](http://commons.apache.org/proper/commons-validator/apidocs/org/apache/commons/validator/routines/InetAddressValidator.html#isValid(java.lang.String))。
    - **它不會**暴露於使用十六進位、八進位、Dword、URL 與混合編碼的繞過。
- **.NET**：SDK 中的方法 [IPAddress.TryParse](https://docs.microsoft.com/en-us/dotnet/api/system.net.ipaddress.tryparse?view=netframework-4.8)。
    - **它會**暴露於使用十六進位、八進位、Dword 與混合編碼的繞過，但**不會**暴露於 URL 編碼。
    - 由於這裡使用允許清單，任何繞過的嘗試都會在與允許的 IP 位址清單比對時被阻擋。
- **JavaScript**：函式庫 [ip-address](https://www.npmjs.com/package/ip-address)。
    - **它不會**暴露於使用十六進位、八進位、Dword、URL 與混合編碼的繞過。
- **Ruby**：SDK 中的類別 [IPAddr](https://ruby-doc.org/stdlib-2.0.0/libdoc/ipaddr/rdoc/IPAddr.html)。
    - **它不會**暴露於使用十六進位、八進位、Dword、URL 與混合編碼的繞過。

> **請使用該方法／函式庫的輸出值，作為要與允許清單比對的 IP 位址。**

在確保傳入的 IP 位址有效之後，套用第二層驗證。在確定所有已識別且受信任應用程式的 IP 位址（為避免繞過，包含 v4 與 v6）之後，建立允許清單。將有效的 IP 與該清單交叉比對，以確保它與內部應用程式的通訊（字串嚴格比對，區分大小寫）。

###### 網域名稱

在嘗試驗證網域名稱時，很自然會想到進行 DNS 解析來驗證網域是否存在。一般而言，這不是壞主意，但依據用於網域名稱解析的 DNS 伺服器的設定，這會讓應用程式暴露於攻擊：

- 它可能對外部 DNS 解析器洩漏資訊。
- 攻擊者可以利用它，將合法的網域名稱綁定到內部 IP 位址。請參閱這份[文件](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_SSRF_Bible.pdf)中的 `Exploitation tricks > Bypassing restrictions > Input validation > DNS pinning` 一節。
- 攻擊者可以利用它，將惡意酬載傳送給內部 DNS 解析器，以及應用程式用來處理 DNS 通訊的 API（SDK 或第三方），進而可能觸發其中某個元件的漏洞。

在 SSRF 的情境下，有兩種要執行的驗證：

1. 確保所提供的資料是有效的網域名稱。
2. 確保所提供的網域名稱屬於已識別且受信任應用程式的網域名稱之一（此處就是允許清單發揮作用的地方）。

與 IP 位址驗證類似，第一層驗證可以使用依所用技術而定、能確保網域名稱格式安全的函式庫來套用（這裡建議使用函式庫選項，以便將網域名稱格式的管理交給它，並善用經過實戰考驗的驗證函式）：

> 已針對所建議的函式庫進行驗證，以確保所建議的函式不會執行任何 DNS 解析查詢。

- **JAVA：** [Apache Commons Validator](http://commons.apache.org/proper/commons-validator/) 函式庫中的方法 [DomainValidator.isValid](https://commons.apache.org/proper/commons-validator/apidocs/org/apache/commons/validator/routines/DomainValidator.html#isValid(java.lang.String))。
- **.NET**：SDK 中的方法 [Uri.CheckHostName](https://docs.microsoft.com/en-us/dotnet/api/system.uri.checkhostname?view=netframework-4.8)。
- **JavaScript**：函式庫 [is-valid-domain](https://www.npmjs.com/package/is-valid-domain)。
- **Python**：模組 [validators.domain](https://validators.readthedocs.io/en/latest/#module-validators.domain)。
- **Ruby**：找不到有效的專用 gem。
    - 已測試 [domainator](https://github.com/mhuggins/domainator)、[public_suffix](https://github.com/weppos/publicsuffix-ruby) 與 [addressable](https://github.com/sporkmonger/addressable)，但遺憾的是，它們都將 `<script>alert(1)</script>.owasp.org` 視為有效的網域名稱。
    - 可以使用取自[這裡](https://stackoverflow.com/a/26987741)的這個正規表示式：`^(((?!-))(xn--|_{1,1})?[a-z0-9-]{0,61}[a-z0-9]{1,1}\.)*(xn--)?([a-z0-9][a-z0-9\-]{0,60}|[a-z0-9-]{1,30}\.[a-z]{2,})$`

所建議的 Ruby 正規表示式的執行範例：

```ruby
domain_names = ["owasp.org","owasp-test.org","doc-test.owasp.org","doc.owasp.org",
                "<script>alert(1)</script>","<script>alert(1)</script>.owasp.org"]
domain_names.each { |domain_name|
    if ( domain_name =~ /^(((?!-))(xn--|_{1,1})?[a-z0-9-]{0,61}[a-z0-9]{1,1}\.)*(xn--)?([a-z0-9][a-z0-9\-]{0,60}|[a-z0-9-]{1,30}\.[a-z]{2,})$/ )
        puts "[i] #{domain_name} is VALID"
    else
        puts "[!] #{domain_name} is INVALID"
    end
}
```

```bash
$ ruby test.rb
[i] owasp.org is VALID
[i] owasp-test.org is VALID
[i] doc-test.owasp.org is VALID
[i] doc.owasp.org is VALID
[!] <script>alert(1)</script> is INVALID
[!] <script>alert(1)</script>.owasp.org is INVALID
```

在確保傳入的網域名稱有效之後，套用第二層驗證：

1. 以每個已識別且受信任應用程式的所有網域名稱建立允許清單。
2. 使用與地區設定無關的運算，將收到的網域名稱與每個允許清單項目都正規化為小寫 ASCII 字母，因為 [DNS 的不分大小寫適用於 ASCII](https://www.rfc-editor.org/rfc/rfc4343.html#section-3)，然後比較它們是否完全相等；不要使用可能讓攻擊者控制的網域符合已核准網域的子字串或後綴比對。

單靠網域允許清單無法防止 DNS 重新綁定（DNS rebinding）。請對照應用程式允許的網路來驗證解析出的目的地 IP 位址，然後確保 HTTP 用戶端只連到已驗證的位址。在驗證與連線之間再做一次未經檢查的 DNS 查詢，就可能繞過這些檢查；請參閱 [GitLab 的 URL blocker 指引](https://docs.gitlab.com/development/secure_coding_guidelines/ruby/#url-blocker--validation-libraries)。

請使用能連到已驗證 IP、同時為 HTTP `Host` 標頭、TLS 伺服器名稱指示（Server Name Indication，SNI）與憑證驗證保留原始主機名稱的 HTTP 用戶端機制，如 [curl 的自訂位址解析](https://everything.curl.dev/usingcurl/connections/name.html#provide-a-custom-ip-address-for-a-name)所示。也要將目的地政策套用到重試與備援連線。作為連線時強制執行與 IP 釘選（pinning）的補充（而非替代），請依下列方式設定 DNS 解析與定期的允許清單監控：

- **解析器設定與 `A`/`AAAA` 查詢：** 確保組織擁有的網域在解析器鏈中先透過你的內部 DNS 伺服器解析，並使用與應用程式相同的 DNS 解析器與設定，定期為每個允許清單網域解析 `A` 與 `AAAA` 記錄。
- **特殊用途與多播位址警示：** 當任何允許清單網域解析為迴路（loopback）、連結本機（link-local）、非全域或其他特殊用途位址（[IPv4](https://www.iana.org/assignments/iana-ipv4-special-registry)、[IPv6](https://www.iana.org/assignments/iana-ipv6-special-registry)）時發出警示，並明確標記多播位址（[IPv4 多播](https://www.iana.org/assignments/multicast-addresses)、[IPv6 多播](https://www.iana.org/assignments/ipv6-multicast-addresses)），因為有些 IP 分類輔助工具會將多播視為全域位址。
- **內部與私有範圍：** 標記針對組織外部網域所回傳的私有或內部 IP 位址，同時對組織擁有的網域只允許明確預期的內部範圍。
- **DNS 回應處理：** 將解析器失敗（例如逾時與 `SERVFAIL`（[RFC 9520](https://www.rfc-editor.org/rfc/rfc9520.html)））、`NXDOMAIN`（[RFC 9499 §3](https://www.rfc-editor.org/rfc/rfc9499.html#section-3)），或兩種記錄家族都沒有回傳可用位址的情況，視為需要調查的發現。僅 `A` 或僅 `AAAA` 的有效 `NODATA` 回應（[RFC 9499 §3](https://www.rfc-editor.org/rfc/rfc9499.html#section-3)），在另一種記錄家族解析為允許的位址時，並不自動視為錯誤。

###### URL

不要接受使用者提供的完整 URL，因為 URL 難以驗證，而且依據所用技術，解析器可能被濫用，如 [Orange Tsai](https://twitter.com/orange_8361) 的這場[演講](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_Orange_Tsai_Talk.pdf)所示。

如果真的需要網路相關資訊，則只接受有效的 IP 位址或網域名稱。

**將主機與允許清單比對，並自行建構請求。** 這裡的輸入是 IP 位址或網域名稱，而不是整個 URL，所以請將該值與明確的允許目的地[允許清單](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html#allowlist-vs-denylist)比對，然後以相符的項目，加上由應用程式自行固定的協定方案、連接埠與路徑來建構請求。如果該主機是從使用者提供的 URL 中擷取的，也不要把該 URL 的其他組成部分複製過來：沿用它的路徑或查詢，而不是重新建構它們，會把下一個元件必須再次解析的東西交給它。

**將解析器之間的不一致視為拒絕的理由。** 當 URL 以字串形式跨越服務邊界，並在另一端再次被解析時，兩個實作可能會從相同的位元組讀出不同的主機。`http://example.com\@evil.com` 就是這樣的字串：遵循 [WHATWG URL Standard](https://url.spec.whatwg.org/#url-parsing) 的解析器，在特殊協定方案下將反斜線視為路徑分隔符號，並將主機讀成 `example.com`，而 [RFC 3986](https://www.rfc-editor.org/rfc/rfc3986#section-3.2.1) 的 `userinfo` 文法根本不允許反斜線，所以該字串並不是該 RFC 所定義的 URI。不強制執行該文法的實作仍然會回傳主機，因為它把最後一個 `@` 之前的所有內容都視為 userinfo：CPython 的 [`urllib.parse`](https://docs.python.org/3/library/urllib.parse.html#urllib.parse.urlsplit) 以 [`netloc.rpartition('@')`](https://github.com/python/cpython/blob/v3.11.15/Lib/urllib/parse.py#L208) 取得主機，所以 `urlsplit("http://example.com\@evil.com").hostname` 會回傳 `evil.com`。對於主機並非被所有相關解析器以相同方式讀取的 URL，請予以拒絕，而不是試圖調和這些解讀。

##### 網路層

網路層安全的目標，是防止 *VulnerableApplication* 對任意應用程式發出呼叫。只有被允許的*路由*能提供給該應用程式使用，以便將其網路存取限制在它應該通訊的對象。

此處會使用防火牆元件（無論是特定設備，或是作業系統內建的防火牆）來定義合法的流量。

在下方的示意圖中，利用防火牆元件來限制應用程式的存取，進而限制有 SSRF 漏洞之應用程式的影響：

![Case 1 for Network layer protection about flows that we want to prevent](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_Case1_NetworkLayer_PreventFlow.png)

也可以運用網路隔離（請參閱這組[實作建議](https://www.cyber.gov.au/acsc/view-all-content/publications/implementing-network-segmentation-and-segregation)），並且**強烈建議這麼做，以便直接在網路層本身阻擋非法的呼叫**。

### 情況 2：應用程式可以向任何外部 IP 位址或網域名稱發送請求

當使用者可以控制指向**外部**資源的 URL，且應用程式對該 URL 發出請求時（例如 [WebHooks](https://en.wikipedia.org/wiki/Webhook) 的情況），就會發生這種情況。這裡無法使用允許清單，因為 IP／網域的清單通常事先未知，且不斷動態變化。

在此情境中，*外部*指的是任何不屬於內部網路、且應透過公共網際網路到達的 IP。

因此，來自 *Vulnerable Application* 的呼叫：

- **不是**指向位於公司全球網路*內部*的任一 IP／網域。
- 使用 *VulnerableApplication* 與預期的 IP／網域之間定義的約定，來*證明*該呼叫是合法發起的。

#### 在應用程式層阻擋 URL 的挑戰

依據上述應用程式的業務需求，允許清單做法並不是有效的解決方案。儘管知道封鎖清單（block-list）做法並非牢不可破的牆，但在這個情境下它是最佳解決方案。它是告知應用程式它**不該**做什麼。

以下說明為什麼在應用程式層過濾 URL 很困難：

- 這意味著應用程式必須能夠在程式碼層級偵測出，所提供的 IP（V4 + V6）不屬於官方[私有網路範圍](https://en.wikipedia.org/wiki/Private_network)，也包括 *localhost* 與 *IPv4/v6 Link-Local* 位址。並非每個 SDK 都內建這類驗證功能，而是留給開發人員自行了解其所有陷阱與可能的值，這使它成為一項吃重的任務。
- 網域名稱也有同樣的問題：公司必須維護所有內部網域名稱的清單，並提供集中式服務，讓應用程式能驗證所提供的網域名稱是否為內部網域。為了這項驗證，應用程式可以查詢內部 DNS 解析器，但這個內部 DNS 解析器不得解析外部網域名稱。

#### 可用的防護

在以下各節中，採用與下列[範例](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#example)相同的假設。

##### 應用程式層

與情況 [n°1](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#case-1-application-can-send-request-only-to-identified-and-trusted-applications) 相同，假設建立要傳送給 *TargetApplication* 的請求時，需要 `IP Address` 或 `domain name`。

情況 [n°1](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#application-layer) 中針對 3 種資料類型對輸入資料所做的第一項驗證，在這個情況下是相同的，**但第二項驗證會不同**。確實，在這裡我們必須使用封鎖清單做法。

> **關於請求合法性的證明**：將接收請求的 *TargetedApplication* 必須產生一個隨機權杖（例如：20 個字元的英數字），預期由呼叫者傳遞（在請求本文中透過一個參數，該參數的名稱也是由應用程式自行定義，且只允許字元集 `[a-z]{1,10}`），以執行有效的請求。接收端點只能接受 HTTP POST 請求。

**驗證流程（如果其中一個驗證步驟失敗，則請求會被拒絕）：**

1. 應用程式會接收 *TargetedApplication* 的 IP 位址或網域名稱，並使用這個[章節](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#application-layer)中提到的函式庫／正規表示式，對輸入資料套用第一項驗證。
2. 使用下列封鎖清單做法，對 *TargetedApplication* 的 IP 位址或網域名稱套用第二項驗證：
   - 針對 IP 位址：
     - 應用程式會驗證它是公開位址，並拒絕迴路、連結本機、私有、多播與其他特殊用途位址（[IANA IPv4](https://www.iana.org/assignments/iana-ipv4-special-registry)、[IANA IPv6](https://www.iana.org/assignments/iana-ipv6-special-registry)）。
   - 針對網域名稱：
        1. 應用程式會嘗試向只解析內部網域名稱的 DNS 解析器解析該網域名稱，以驗證它是公開網域。在這裡，它必須回傳表示不認識所提供之網域的回應，因為預期收到的值必須是公開網域。
        2. 取得該網域名稱背後的所有 IP 位址（記錄 *A* + *AAAA*，分別對應 IPv4 + IPv6），並套用上述相同的公開位址驗證。如[網域名稱驗證](#domain-name)所述，將連線綁定到已驗證的位址；單獨檢查 DNS 回應無法防止 DNS 重新綁定。
3. 應用程式會透過專用的輸入參數接收請求要使用的協定，並對照允許的協定清單（`HTTP` 或 `HTTPS`）驗證其值。
4. 應用程式會透過專用的輸入參數接收要傳遞給 *TargetedApplication* 的權杖參數名稱，該參數只允許字元集 `[a-z]{1,10}`。
5. 應用程式會透過專用的輸入參數接收權杖本身，該參數只允許字元集 `[a-zA-Z0-9]{20}`。
6. 應用程式會接收並（從安全角度）驗證執行有效呼叫所需的任何業務資料。
7. 應用程式會**只使用已驗證的資訊**建構 HTTP POST 請求，並且只連到步驟 2 中已驗證的 IP 位址（*別忘了在所使用的網頁用戶端中停用[重新導向](https://developer.mozilla.org/en-US/docs/Web/HTTP/Redirections)的支援*）。

##### 網路層

與下列[章節](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#network-layer)類似。

## AWS 中的 IMDSv2

在雲端環境中，SSRF 常被用來存取並竊取中繼資料服務（例如 AWS Instance Metadata Service、Azure Instance Metadata Service、GCP metadata server）中的憑證與存取權杖。

[IMDSv2](https://aws.amazon.com/blogs/security/defense-in-depth-open-firewalls-reverse-proxies-ssrf-vulnerabilities-ec2-instance-metadata-service/)是 AWS 的額外縱深防禦機制，可緩解部分 SSRF 的情況。

要利用這項防護，請遷移到 IMDSv2 並停用舊的 IMDSv1。更多細節請參閱 [AWS 文件](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instancedata-data-retrieval.html)。

## 拒絕清單（最後手段）

**拒絕清單（deny-list）容易被繞過。請優先使用允許清單。**

**在無法避免時，至少封鎖這些範圍：**

| 服務 | 要封鎖的 IP／網域 |
|---------|-------------------|
| **AWS IMDS** | `169.254.169.254`、`fd00:ec2::254`（[IPv6 端點](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instancedata-data-retrieval.html#instancedata-inside-access)） |
| **GCP Metadata** | `metadata.google.internal`、`169.254.169.254` |
| **Azure IMDS** | `169.254.169.254` |
| **Localhost** | `127.0.0.0/8`、`0.0.0.0/8`、`::1/128` |
| **RFC1918 私有網路** | `10.0.0.0/8`、`172.16.0.0/12`、`192.168.0.0/16` |
| **IPv4 連結本機** | `169.254.0.0/16`（[RFC 3927](https://datatracker.ietf.org/doc/html/rfc3927#section-1)），這也涵蓋了 [ECS 任務](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html#task-iam-role-considerations)（`169.254.170.2`）與 [EKS Pod Identity](https://docs.aws.amazon.com/eks/latest/userguide/pod-id-how-it-works.html#pod-id-agent-pod)（`169.254.170.23`）的 AWS 憑證端點 |
| **IPv6 唯一本機** | `fc00::/7`（[RFC 4193](https://datatracker.ietf.org/doc/html/rfc4193#section-3.1)） |
| **IPv6 連結本機** | `fe80::/10`（[RFC 4291](https://datatracker.ietf.org/doc/html/rfc4291#section-2.5.6)） |
| **多播** | `224.0.0.0/4`、`ff00::/8` |
| **IPv4 映射的 IPv6** | `::ffff:0:0/96`（[IANA](https://www.iana.org/assignments/iana-ipv6-special-registry/iana-ipv6-special-registry.xhtml)） |
| **NAT64** | `64:ff9b::/96`、`64:ff9b:1::/48`（[IANA](https://www.iana.org/assignments/iana-ipv6-special-registry/iana-ipv6-special-registry.xhtml)） |

**先正規化再比較。** 在對照這些範圍檢查位址之前，先將位址解除映射（unmap）或正規化為其原生的 IPv4 形式。IPv4 映射位址（`::ffff:169.254.169.254`）與其 IPv4 形式會抵達同一部主機。在運行 NAT64 閘道的網路上，NAT64 位址（`64:ff9b::a9fe:a9fe`）也是如此。兩者都能躲過只比對 IPv4 形狀字串或只與 IPv4 CIDR 比較的檢查，因此像雲端中繼資料 IP 這種被封鎖的位址仍然可以被連到。

**完整的正式環境範例：** [ComputerCraft SSRF deny-list](https://github.com/cc-tweaked/CC-Tweaked/blob/b9ed66983d714bcb5c6bf15b428e01a035106dbf/projects/core/src/main/java/dan200/computercraft/core/apis/http/options/AddressPredicate.java#L112-L157)

**來源：**

- [IANA IPv4 Special Registry](https://www.iana.org/assignments/iana-ipv4-special-registry/iana-ipv4-special-registry.xhtml)
- [IANA IPv6 Special Registry](https://www.iana.org/assignments/iana-ipv6-special-registry/iana-ipv6-special-registry.xhtml)

## Semgrep 規則

[Semgrep](https://semgrep.dev/) 是用於離線靜態分析的命令列工具。使用預先建置或自訂的規則，在你的程式碼庫中強制執行程式碼與安全標準。
請參閱針對 SSRF 的 [Semgrep 規則](https://semgrep.dev/r?q=ssrf)，以有效地找出並調查潛在的 SSRF 漏洞。

## 用於製作示意圖的工具與程式碼

- [Mermaid Online Editor](https://mermaidjs.github.io/mermaid-live-editor)與 [Mermaid 文件](https://mermaidjs.github.io/)。
- [Draw.io Online Editor](https://www.draw.io/)。

SSRF 常見流程的 Mermaid 程式碼（使用螢幕截圖來擷取插入本 Cheat Sheet 的 PNG 圖片）：

```text
sequenceDiagram
    participant Attacker
    participant VulnerableApplication
    participant TargetedApplication
    Attacker->>VulnerableApplication: Crafted HTTP request
    VulnerableApplication->>TargetedApplication: Request (HTTP, FTP...)
    Note left of TargetedApplication: Use payload included<br>into the request to<br>VulnerableApplication
    TargetedApplication->>VulnerableApplication: Response
    VulnerableApplication->>Attacker: Response
    Note left of VulnerableApplication: Include response<br>from the<br>TargetedApplication
```

「[網路層防護中我們想防止的流量之情況 1](../assets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet_Case1_NetworkLayer_PreventFlow.xml)」示意圖的 Draw.io 結構描述 XML 程式碼（使用螢幕截圖來擷取插入本 Cheat Sheet 的 PNG 圖片）。

## 參考資料

- [CWE-918: Server-Side Request Forgery (SSRF)](https://cwe.mitre.org/data/definitions/918)
- [WHATWG URL Standard: URL Parsing](https://url.spec.whatwg.org/#url-parsing)
- [Amazon EC2: Access Instance Metadata](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instancedata-data-retrieval.html)
