# Webhook 資安 Cheat Sheet

## 簡介

Webhook 是 HTTP 回呼（callback）：**發布者（publisher）**把事件通知推送到**訂閱者（subscriber）**所註冊的 URL，因此雙方都要執行 HTTP 伺服器（[Standard Webhooks specification](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#what-are-webhooks)）。因此，除非你自己加上驗證，否則 webhook 端點就是一個公開、未驗證的 `POST` 處理程式；而會把事件傳送到使用者所提供 URL 的發布者，則是一個對外請求引擎，攻擊者會嘗試把它指向你的內部網路。

本 Cheat Sheet 涵蓋雙方。它說明如何證明一次傳送是真實的、如何阻止重放與重複處理、如何保護簽章密鑰，以及如何防止發布者被當作代理使用。

## 威脅模型摘要

請使用 [Threat Modeling Cheat Sheet](Threat_Modeling_Cheat_Sheet.md) 來評估整合的信任邊界。

偽造的傳送是首要威脅：沒有驗證的話，攻擊者可以發送假事件，觸發訂單履行、帳號存取或紀錄變更，如 [Stripe 的 webhook 文件](https://docs.stripe.com/webhooks#verify-events)所警告的。簽章驗證是第一個要實作的控制措施；其他控制措施則是補上它留下的缺口。

| 威脅 | 主要控制措施 |
|---|---|
| 偽造的事件 | 使用 SHA-256 的雜湊式訊息鑑別碼（HMAC-SHA256），每次傳送都要驗證 |
| 重放已被擷取的傳送 | 在發布者的協定支援時，使用附帶容許時間窗的已驗證時間戳記，加上已驗證的事件 ID 去重 |
| 簽章密鑰外洩 | 機密管理工具、每個 webhook 一把密鑰、日誌遮蔽、立即撤銷並替換 |
| 透過訂閱者提供的回呼 URL 造成的伺服器端請求偽造（SSRF） | 僅允許 `https://` 的 scheme 允許清單，加上所有非公開位址範圍的拒絕清單，並在連線時對解析後的 IP 強制執行 |
| 阻斷服務 | 速率限制、payload 大小限制、非同步處理 |
| 重複處理 | 以事件 ID 為鍵的冪等（idempotent）處理程式 |
| 傳輸中被竊聽或竄改 | 搭配受信任憑證機構（CA）所簽發憑證的傳輸層安全性（TLS）1.2 或更高版本 |
| 惡意的 payload 內容 | 綱要驗證，然後在下游使用參數化查詢與輸出編碼 |

## 驗證推送請求

### 傳輸安全

- 要求每個 webhook 端點都使用 HTTPS，並拒絕純 HTTP。簽章能證明真實性，但不會加密 payload，因此網路路徑上的任何人都能讀取未加密的傳送內容（[Standard Webhooks: Enforcing HTTPS](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#enforcing-https)）。
- 強制使用 TLS 1.2 或更高版本，搭配受信任 CA 所簽發的憑證，並優先採用[搭配 `X25519MLKEM768` 的 TLS 1.3](Transport_Layer_Security_Cheat_Sheet.md#set-the-appropriate-diffie-hellman-groups)。大型發布者早已拒絕更弱的設定：[Stripe](https://docs.stripe.com/webhooks#receive-events-with-an-https-server) 會驗證訂閱者的憑證，且只協商 TLS 1.2 與 1.3。
- 身為發布者，每次傳送都要驗證訂閱者的憑證。GitHub 允許使用者關閉這項檢查，但它[建議保持啟用 SSL 驗證](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks#use-https-and-ssl-verification)。
- 協定版本與加密套件（cipher suite）的設定，請見 [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。

### 簽章驗證

簽章讓訂閱者能確認傳送來自合法的發布者，且內容在傳輸中沒有被修改。

發布者：

- 為每個已註冊的 webhook 產生一把密碼學隨機的簽章密鑰。32 位元組是穩妥的預設值；[Standard Webhooks 簽章機制](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#signature-scheme)規定為 24 至 64 位元組。
- 對於新協定，請使用有文件記載的簽章機制，它要一併驗證事件 ID、傳送時間戳記與原始請求本文，例如 [Standard Webhooks](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#signature-scheme)。現有的供應商使用不同的格式：[GitHub](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries#validating-webhook-deliveries) 只對原始本文簽章；[Stripe](https://docs.stripe.com/webhooks#verify-signature) 對時間戳記與本文簽章，事件 ID 包含在該本文中。
- 在計畫中的密鑰輪替期間，使用每一把有效的密鑰簽章，並為每把密鑰各送出一個簽章（請見下方的「Secret Rotation」）。

訂閱者：

- 有可用的話，請使用發布者維護的驗證函式庫，並遵循其確切的簽章格式。在框架剖析之前，提供原始的請求本文。重新序列化 JSON、重新排序欄位、變更空白或換行符號，或轉換字元編碼，都會使簽章失效（[Stripe](https://docs.stripe.com/webhooks#verify-signature)）。
- 重新計算 HMAC，並使用恆定時間（constant-time）函式（例如 `hmac.compare_digest`、`crypto.timingSafeEqual` 或 `MessageDigest.isEqual`）進行比較。絕不要使用 `==`：它會洩漏時序資訊，並可能讓端點變成簽章預言機（signing oracle）（[GitHub](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries#validating-webhook-deliveries)、[Standard Webhooks](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#verifying-signatures)）。
- 當標頭帶有多個簽章時，只要其中任何一個匹配，就接受該傳送。發布者在輪替期間會為每把有效的密鑰各送出一個簽章，而這條規則正是讓輪替無論以哪種順序都安全的原因（[Standard Webhooks: Webhook headers](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#webhook-headers-sending-metadata-to-consumers)）。
- 只接受你預期的簽章機制（例如 Stripe 的 `v1`），並忽略標頭中的任何其他機制，以防止降級攻擊（[Stripe](https://docs.stripe.com/webhooks#verify-signature)）。
- 簽章缺漏或不匹配時回傳 `401`，且不要說明原因。

### 機密管理

簽章密鑰一旦外洩，攻擊者在它被撤銷之前都能偽造傳送。請把 webhook 密鑰當作資料庫憑證來對待。

- 把簽章密鑰存放在機密管理工具中，絕不要把它們寫死在原始碼、設定檔或容器映像檔中（[GitHub: Securely storing the secret token](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries#securely-storing-the-secret-token)）。請參閱 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)。
- 為每個已註冊的 webhook 使用不同的密鑰，讓一次外洩只會暴露一個整合；例如 Stripe 就會[為每個端點產生唯一的密鑰](https://docs.stripe.com/webhooks#endpoint-secrets)。
- 從日誌與錯誤回應中遮蔽密鑰與簽章標頭的值。

#### 機密輪替

懷疑遭到外洩時，請立即撤銷舊密鑰並替換它，遵循 Secrets Management Cheat Sheet 的[事件應變指引](Secrets_Management_Cheat_Sheet.md#92-remediation)。在重疊期間仍接受已外洩的密鑰，依然會允許偽造的傳送。

對於計畫中的輪替，設定一段兩把密鑰都有效的重疊時間窗，可以避免傳送失敗。Stripe 支援立即過期，或[最長 24 小時](https://docs.stripe.com/webhooks#roll-endpoint-secrets)的重疊，期間使用每一把有效的密鑰簽章。輪替的步驟：

- 產生新密鑰。
- 設定發布者使用兩把密鑰簽章，並送出兩個簽章。
- 在訂閱者載入新密鑰。由於訂閱者已經接受任何匹配的簽章，雙方可以在時間窗內以任何順序切換。
- 一旦傳送已能用新密鑰驗證，就撤銷舊密鑰。
- 對於只用已撤銷密鑰簽章的傳送，回傳 `401`。

### 額外驗證（縱深防禦）

HMAC 簽章驗證的是 payload，而不是連線。當外洩的簽章密鑰不應足以到達端點時，請在上面再疊加以下其中一種：

| 方法 | 適用時機 |
|---|---|
| 雙向 TLS（mTLS） | 高保證的機器對機器管線；請參閱 [Client Certificates and Mutual TLS](Transport_Layer_Security_Cheat_Sheet.md#client-certificates-and-mutual-tls) |
| 靜態 bearer 權杖或 API 金鑰 | 簡單的整合；把它存放在機密管理工具中，並像簽章密鑰一樣輪替 |
| OAuth 2.0 client credentials | 當雙方都支援 OAuth 時，使用 [client credentials grant](https://www.rfc-editor.org/rfc/rfc6749.html#section-4.4) 取得存取權杖。使用授權伺服器所支援的機制驗證它，並要求具有傳送到此 webhook 的權限。對於採用 [RFC 9068 規範](https://www.rfc-editor.org/rfc/rfc9068.html#section-4)的 JSON Web Token（JWT）存取權杖，請套用其完整的驗證規則，包括權杖類型；請參閱 [OAuth2 Cheat Sheet](OAuth2_Cheat_Sheet.md) |
| IP 允許清單 | 僅作為額外的一層。[Stripe](https://docs.stripe.com/webhooks#verify-events) 與 [GitHub](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks#allow-githubs-ip-addresses) 等發布者會公布它們的傳送位址，但範圍會變動，而共用的出口 IP 並不是身分證明 |

## 重放、重複與濫用

### 重放攻擊防護

被擷取的傳送帶有有效的簽章，因此單靠簽章驗證無法阻止重複處理。對於具有已驗證的傳送時間戳記與事件 ID 的協定，例如 [Standard Webhooks](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#signature-scheme)：

- 發布者：在被簽章的內容中包含 Unix 時間戳記，把它與簽章一起送出，並對每次重試都產生新的時間戳記與簽章（[Stripe: Preventing replay attacks](https://docs.stripe.com/webhooks#replay-attacks)）。
- 訂閱者：拒絕已驗證的時間戳記與你的時鐘相差超過小幅容許值的傳送。Stripe 的函式庫預設為五分鐘；請用網路時間協定（NTP）讓你的時鐘保持同步，使這個時間窗有意義。
- 訂閱者：在簽章與新鮮度驗證之後，快取已驗證的事件 ID，以防止在時間窗內重複處理（[Standard Webhooks: Verifying signatures](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#verifying-signatures)）。每個 ID 至少保留容許值的兩倍時間，5 分鐘的時間窗就是 10 分鐘：時間戳記比你的時鐘早 5 分鐘的傳送現在會被接受，並且在接下來的 10 分鐘內仍然可被接受。這個短期的重放快取，並不能取代下文所述的持久化處理紀錄。

[GitHub 僅針對本文的簽章](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries#validating-webhook-deliveries)並不驗證傳送時間戳記或 `X-GitHub-Delivery` 標頭。該標頭有助於辨識一般的重新傳送，但無法提供上述經驗證的重放保證。請遵循供應商所記載的協定，並讓下游的效果具備冪等性。

### 冪等性與重複事件

發布者在失敗時會重試，Stripe 是[以指數退避重試最長三天](https://docs.stripe.com/webhooks#automatic-retries)，因此每個端點都會收到一些重複的事件。重複處理付款或重複發送通知會造成實際的傷害。

- 驗證傳送之後，把已處理的事件 ID 持久化，並跳過重複的事件（[Stripe: Handle duplicate events](https://docs.stripe.com/webhooks#handle-duplicate-events)）。請在發布者的重試期間內保留這份紀錄。GitHub 的 [`X-GitHub-Delivery`](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks#use-the-x-github-delivery-header) 能辨識一般的重新傳送，但不是經過簽章的事件 ID。
- 對於已經被持久化排入佇列或已處理完成的、經驗證的重複事件，回傳 `200`；不要重複它的副作用。
- 預設讓下游的副作用（資料庫寫入、電子郵件、付款）具備冪等性。
- 不要假設事件會依序送達。當事件可能已過時，請從發布者的 API 取得物件目前的狀態。只有在發布者記載了其排序保證時，才使用序號或版本欄位；單靠時間戳記可能無法確立順序（[Stripe: Event ordering](https://docs.stripe.com/webhooks#event-ordering)）。

### 速率限制

更廣泛的資源控制，請參閱 [Denial of Service Cheat Sheet](Denial_of_Service_Cheat_Sheet.md)。

沒有限制的話，設定錯誤的發布者或攻擊者都可能灌爆端點。雙方都需要保護。

- 發布者：套用針對每個訂閱者的傳送限制、帶有抖動（jitter）的指數退避，以及最大重試次數，並停用連續數天都失敗的端點（[Standard Webhooks: Deliverability and reliability](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#deliverability-and-reliability)）。
- 訂閱者：在 API 閘道或應用程式層進行速率限制，並以 `429 Too Many Requests` 與 `Retry-After` 標頭回應過量的流量（[RFC 6585 section 4](https://www.rfc-editor.org/rfc/rfc6585.html#section-4)）。
- 訂閱者：快速確認並透過非同步佇列處理。GitHub 期望在 [10 秒內](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks#respond-within-10-seconds)收到 `2xx`，而 Stripe 建議使用[非同步佇列](https://docs.stripe.com/webhooks#handle-events-asynchronously)來吸收傳送的尖峰。
- 只訂閱你會處理的事件類型；監聽所有事件會讓負載倍增，並讓你持有根本不需要保存的資料（[GitHub: Subscribe to the minimum number of events](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks#subscribe-to-the-minimum-number-of-events)）。

### SSRF 防護（發送方）

當訂閱者註冊自己的回呼 URL 時，攻擊者會註冊內部位址或雲端中繼資料（metadata）端點，並把你的傳送工作程序當作進入你網路的代理。Webhook 發送方[特別容易受到影響](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#server-side-request-forgery-ssrf)，因為接受任意 URL 本來就是這項功能。

- 以允許清單限制 scheme：只接受 `https://`。
- 封鎖每個非公開的目的地：解析主機名稱，並拒絕任何不是全域可到達的位址，至少要有 [Server-Side Request Forgery Prevention Cheat Sheet](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#deny-list-last-resort) 中的拒絕清單（包括 IPv6 的對應項目），再加上 `metadata.google.internal` 等內部主機名稱。IANA 的 [IPv4](https://www.iana.org/assignments/iana-ipv4-special-registry) 與 [IPv6](https://www.iana.org/assignments/iana-ipv6-special-registry) 特殊用途位址登錄表同時包含全域可到達與非全域可到達的範圍；請查閱每個項目的 Globally Reachable 欄位。
- 驗證你實際連線的位址。在請求前才重新解析名稱，並不能彌補 DNS rebinding 的缺口，因為 HTTP 用戶端在連線時會再次解析，可能得到不同的答案。要嘛解析一次、驗證 IP，並連線到那個確切的 IP，同時在 `Host` 標頭與伺服器名稱指示（SNI）中送出原始主機名稱；要嘛在用戶端的連線掛鉤（hook）內驗證，並對驗證與連線使用同一次查詢。[SSRF Cheat Sheet 中的 DNS pinning 指引](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#case-2-application-can-send-requests-to-any-external-ip-address-or-domain-name)涵蓋了這種情況。
- 停用重新導向，或對每個重新導向的目標套用相同的檢查。Stripe 則是直接[把重新導向的回應視為傳送失敗](https://docs.stripe.com/webhooks#fix-http-status-codes)。
- 如 [Standard Webhooks](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#server-side-request-forgery-ssrf) 所建議，把傳送工作程序或其出口代理隔離在無法到達內部服務的網路區段中。像 [Smokescreen](https://github.com/stripe/smokescreen) 這樣的出口代理可以強制執行目的地檢查。

## 端點強化

### 輸入驗證

驗證與下游解讀的控制措施，請參閱 [Input Validation Cheat Sheet](Input_Validation_Cheat_Sheet.md) 與 [Injection Prevention Cheat Sheet](Injection_Prevention_Cheat_Sheet.md)。

- 有效的簽章證明的是誰送出了 payload，而不是其內容是安全的。請遵循 REST Security Cheat Sheet 的 [Input validation](REST_Security_Cheat_Sheet.md#input-validation) 與 [Validate content types](REST_Security_Cheat_Sheet.md#validate-content-types) 章節，強制設定最大本文大小、拒絕非預期的 `Content-Type` 值，並在處理之前依據嚴格的綱要驗證。發布者應該讓 payload 保持精簡；Standard Webhooks 規範建議[小於 20 KB](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md#payload-size)。
- 在下游，對 SQL 使用參數化查詢（[Query Parameterization Cheat Sheet](Query_Parameterization_Cheat_Sheet.md)），並在 payload 欄位被算繪為 HTML 的任何地方使用符合情境的輸出編碼（[Cross Site Scripting Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)）。

### HTTP 方法限制

- 只接受 `POST`，並對其他每種方法回應 `405 Method Not Allowed`，如 REST Security Cheat Sheet 中的 [Restrict HTTP methods](REST_Security_Cheat_Sheet.md#restrict-http-methods) 所述。

### 跨站請求偽造（CSRF）的考量

- 只把 webhook 路由（且僅限該路由）排除在框架的 CSRF 權杖檢查之外：發布者是無法取得權杖的伺服器，所以這項檢查只會擋下合法的傳送（[Stripe: Exempt webhook route from CSRF protection](https://docs.stripe.com/webhooks#csrf-protection)）。
- 在給予豁免之前，先把簽章驗證就位；它是取而代之的控制措施。請參閱 [Cross-Site Request Forgery Prevention Cheat Sheet](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)。

### 安全地失敗

- 只有在事件已被持久化排入佇列或已處理之後才回傳 `200`，payload 格式錯誤回傳 `400`，簽章失敗回傳 `401`，並使用泛用的本文，不附堆疊追蹤或內部細節，如 REST Security Cheat Sheet 的 [Error handling](REST_Security_Cheat_Sheet.md#error-handling) 章節所述。
- 把反覆處理失敗的事件導向死信佇列（dead-letter queue）並針對它發出警示，而不是丟棄它們。

### 記錄與監控

日誌是你偵測探測行為與診斷整合失敗的方式，但完整的 payload 與密鑰必須排除在外。

- 記錄時間戳記、來源 IP、HTTP 方法、回應狀態、事件 ID、事件類型與處理延遲。
- 不要記錄完整的請求本文（它們通常含有個人資料）、簽章密鑰，或 `Authorization` 與簽章標頭的值；請參閱 Logging Cheat Sheet 中的 [Data to exclude](Logging_Cheat_Sheet.md#data-to-exclude)。
- 對簽章失敗的暴增（有人在探測端點）、持續的 `4xx` 或 `5xx` 回應（處理失敗或設定錯誤），以及來自非預期來源位址的傳送發出警示。

## 快速參考檢查清單

Stripe 與 GitHub 的最佳實務頁面（[Stripe](https://docs.stripe.com/webhooks#best-practices)、[GitHub](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks)）涵蓋了它們各自平台的訂閱者端；請用這張表來檢查任何整合的雙方。

| 控制措施 | 發布者 | 訂閱者 |
|---|---|---|
| 受信任 CA 的憑證，優先採用[搭配 `X25519MLKEM768` 的 TLS 1.3](Transport_Layer_Security_Cheat_Sheet.md#set-the-appropriate-diffie-hellman-groups)（最低為 TLS 1.2） | 是 | 是 |
| 每次傳送都有 HMAC-SHA256 簽章 | 簽章 | 以恆定時間比較進行驗證 |
| 每個 webhook 一把密鑰，存放在機密管理工具中 | 是 | 是 |
| 具重疊時間窗的計畫性輪替 | 以每把有效的密鑰簽章 | 接受任何匹配的簽章 |
| 密鑰遭外洩 | 立即撤銷並替換 | 停止接受已撤銷的密鑰 |
| 已驗證的時間戳記與事件 ID | 設計協定時納入 | 在供應商支援時強制執行新鮮度與去重 |
| 重放快取的保留期限 | 不適用 | 至少為時間戳記容許值的兩倍；另外在重試期間保留獨立的處理紀錄 |
| 冪等、與順序無關的處理 | 不適用 | 是 |
| 在連線時對回呼 URL 做 SSRF 檢查 | 是 | 不適用 |
| 速率限制 | 節流、退避、限制重試次數 | `429` 加上非同步佇列 |
| Payload 大小限制與綱要驗證 | 讓 payload 保持精簡 | 是 |
| 只接受 `POST`，其他方法回 `405` | 不適用 | 是 |
| 泛用錯誤：格式錯誤回 `400`，簽章錯誤回 `401` | 不適用 | 是 |
| 不含密鑰或完整本文的結構化日誌 | 是 | 是 |

## 資安測試

請在上線之前，以及在任何 webhook 處理程式碼變更之後，執行這些測試：

- 缺少或無效的簽章：端點回傳 `401`，而不是 `200`。
- 重放保護：對於具有已驗證時間戳記與事件 ID 的協定，驗證過時的傳送無法通過新鮮度檢查，且已被接受的事件不能觸發兩次副作用。已被持久化排入佇列或已處理的有效重複事件，會收到 `200`。
- 重複的事件 ID：把同一個事件傳送兩次，並確認它只被處理一次。GitHub 的重新傳送功能會重複使用原本的 [`X-GitHub-Delivery`](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks#use-the-x-github-delivery-header) 值，使它成為方便的重複測試。
- 過大的 payload：超過你的大小限制，預期收到 `400` 或 `413`。
- SSRF（發布者端）：註冊一個 `http://` URL、`https://169.254.169.254/`、`https://127.0.0.1/`、一個內部主機名稱，以及一個解析到私有位址的公開主機名稱；每一個都必須在註冊時被拒絕，或在傳送時被封鎖。[WSTG-INPV-19](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/07-Input_Validation_Testing/19-Testing_for_Server-Side_Request_Forgery/) 說明了測試案例，以及可以嘗試的過濾器繞過方式，例如替代的 IP 編碼。
- 密鑰輪替：在計畫的重疊期間兩把密鑰都被接受；已撤銷或已外洩的密鑰不再被接受。
- 有供應商自己的測試工具時就使用它，例如 [`stripe trigger`](https://docs.stripe.com/webhooks#trigger-test-events)，以真實簽章的傳送來演練處理程式。

## 參考資料

- [Standard Webhooks Specification](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md)
- [Stripe: Receive Stripe Events in Your Webhook Endpoint](https://docs.stripe.com/webhooks)
- [GitHub: Validating Webhook Deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries)
