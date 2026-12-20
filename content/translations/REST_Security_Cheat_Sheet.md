# REST 安全 Cheat Sheet

## 簡介

[REST](https://en.wikipedia.org/wiki/REST)（或稱 **RE**presentational **S**tate **T**ransfer，表現層狀態轉移）是一種架構風格，最早在 [Roy Fielding](https://en.wikipedia.org/wiki/Roy_Fielding) 的博士論文 [Architectural Styles and the Design of Network-based Software Architectures](https://www.ics.uci.edu/~fielding/pubs/dissertation/top.htm) 中被提出。

它是隨著 Fielding 撰寫 HTTP/1.1 與 URI 規格而演進，並已被證明非常適合用來開發分散式超媒體（hypermedia）應用程式。雖然 REST 的適用範圍更廣，但最常見的是用於透過 HTTP 與服務通訊的情境。

REST 中資訊的關鍵抽象是資源（resource）。REST API 資源由 URI（通常是 HTTP URL）識別。REST 元件使用連接器（connector），透過以表示法（representation）擷取資源目前或預期的狀態並傳送該表示法，來對資源執行動作。

主要的連接器類型是用戶端與伺服器，次要的連接器包括快取（cache）、解析器（resolver）與通道（tunnel）。

REST API 是無狀態的（stateless）。有狀態的 API 不符合 REST 架構風格。REST 縮寫中的狀態（State）指的是 API 所存取之資源的狀態，而不是呼叫 API 時所處的工作階段狀態。雖然建構有狀態 API 可能有正當理由，但必須了解，管理工作階段很複雜，而且很難安全地做好。

有狀態的服務不在本 Cheat Sheet 的範圍內：*把狀態從用戶端傳遞到後端，雖然在技術上讓服務維持無狀態，卻是應該避免的反模式，因為它容易遭受重放與冒充攻擊。*

為了以 REST API 實作各種流程，資源通常會被建立、讀取、更新與刪除。例如，電子商務網站可能提供建立空購物車、將商品加入購物車，以及結帳的方法。這些 REST 呼叫各自都是無狀態的，且端點應檢查呼叫者是否有權限執行所請求的操作。

REST 應用程式的另一項關鍵特性，是使用標準的 HTTP 動詞與錯誤碼，以消除不同服務之間不必要的差異。

REST 應用程式的另一項關鍵特性，是使用 [HATEOAS，即超媒體作為應用程式狀態的引擎（Hypermedia As The Engine of Application State）](https://en.wikipedia.org/wiki/HATEOAS)。這讓 REST 應用程式具有自我說明的特性，使開發者在沒有事前知識的情況下也更容易與 REST 服務互動。

對於 FastAPI 應用程式，另請參閱 [FastAPI Security Cheat Sheet](FastAPI_Security_Cheat_Sheet.md)，了解基於相依性的存取控制、請求與回應模型，以及部署設定。

## HTTPS

安全的 REST 服務必須只提供 HTTPS 端點。這可保護傳輸中的驗證憑證，例如密碼、API 金鑰或 JSON Web Token。它也讓用戶端能夠驗證服務，並保證所傳輸資料的完整性。

更多資訊請參閱 [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。

對於高權限的 Web 服務，可考慮使用雙向驗證的用戶端憑證以提供額外保護。

## 存取控制

非公開的 REST 服務必須在每個 API 端點執行存取控制。單體式（monolithic）應用程式中的 Web 服務是透過使用者驗證、授權邏輯與工作階段管理來實作這一點。對於依循 RESTful 風格組合多個微服務的現代架構，這種做法有幾個缺點。

- 為了將延遲降到最低並降低服務之間的耦合，存取控制的決策應由 REST 端點在本地做出
- 使用者驗證應集中在身分提供者（Identity Provider，IdP），由它核發存取權杖

關於防止不安全的直接物件參考（IDOR）的指引，請參閱 [Insecure Direct Object Reference Prevention Cheat Sheet](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)。

## JWT

目前似乎有一股趨勢，是使用 [JSON Web Tokens](https://tools.ietf.org/html/rfc7519)（JWT）作為安全權杖的格式。JWT 是 JSON 資料結構，包含一組可用於存取控制決策的宣告（claim）。可以使用密碼學簽章或訊息驗證碼（MAC）來保護 JWT 的完整性。

- 確保 JWT 以簽章或 MAC 提供完整性保護。不要允許不受保護的 JWT：`{"alg":"none"}`。
    - 請參閱[這裡](https://tools.ietf.org/html/rfc7519#section-6.1)
- 一般而言，對 JWT 的完整性保護，應優先使用簽章而非 MAC。

如果使用 MAC 來做完整性保護，每個能夠驗證 JWT 的服務，也都能使用相同的金鑰建立新的 JWT。這表示所有使用相同金鑰的服務必須互相信任。這也導致另一個後果：任何一個服務遭入侵，也會使所有共用同一金鑰的其他服務遭到入侵。更多資訊請參閱[這裡](https://tools.ietf.org/html/rfc7515#section-10.5)。

依賴方（relying party）或權杖使用者，是透過驗證 JWT 的完整性與其中包含的宣告來驗證 JWT。

- 依賴方必須依據自己的設定或寫死（hard-coded）的邏輯來驗證 JWT 的完整性。不得依賴 JWT 標頭中的資訊來選擇驗證演算法。請參閱[這裡](https://www.chosenplaintext.ca/2015/03/31/jwt-algorithm-confusion.html)與[這裡](https://www.youtube.com/watch?v=bW5pS4e_MX8>)

對於用於 API 存取控制的 JWT，預設要求並驗證 `iss`、`aud` 與 `exp`；這些宣告對符合 [RFC 9068 第 2.2 節](https://www.rfc-editor.org/rfc/rfc9068.html#section-2.2)的權杖是必要的。也要求並驗證權杖規範所規定為必要的任何額外宣告。請檢查：

- `iss` 或簽發者——這是受信任的簽發者嗎？它是簽章金鑰預期的擁有者嗎？
- `aud` 或受眾——依賴方是這個 JWT 的目標受眾嗎？
- `exp` 或到期時間——目前時間是否在此權杖有效期間結束之前？
- `nbf` 或生效時間——若存在，目前時間是否等於或晚於權杖有效期間的開始？這個宣告在 [RFC 7519 第 4.1.5 節](https://www.rfc-editor.org/rfc/rfc7519.html#section-4.1.5)中是選用的；如果權杖規範要求，則應要求它。

由於 JWT 包含已驗證實體（使用者等）的詳細資料，JWT 與使用者工作階段的目前狀態之間可能出現脫節，例如，工作階段因明確登出或閒置逾時而比到期時間更早終止。當發生明確的工作階段終止事件時，應將伺服器核發的唯一識別碼（`jti` 宣告，可選擇性結合 `aud`）提交到 API 上的拒絕清單（denylist），這會使該 JWT 在權杖到期前對任何請求都失效。更多詳細資訊請參閱 [JSON_Web_Token_Cheat_Sheet](JSON_Web_Token_Cheat_Sheet.md#jwt-denylist)。

## API 金鑰

沒有存取控制的公開 REST 服務，有被濫用（farming）而導致頻寬或運算週期帳單暴增的風險。API 金鑰可用來降低這項風險。組織也常用它們將 API 商業化；與其封鎖高頻率的呼叫，不如依據所購買的存取方案授予用戶端存取權。

API 金鑰可降低阻斷服務攻擊的影響。然而，當它們被核發給第三方用戶端時，相對容易被入侵。

- 對受保護端點的每個請求都要求 API 金鑰。
- 如果請求進來得太快，回傳 `429 Too Many Requests` HTTP 回應碼。
- 如果用戶端違反使用協議，撤銷該 API 金鑰。
- 不要只依賴 API 金鑰來保護敏感、關鍵或高價值的資源。

## 限制 HTTP 方法

- 套用允許的 HTTP 方法允許清單（allowlist），例如 `GET`、`POST`、`PUT`。
- 以 HTTP 回應碼 `405 Method not allowed` 拒絕所有不符合允許清單的請求。
- 確保呼叫者獲授權，可對資源集合、動作與紀錄使用傳入的 HTTP 方法

特別是在 Java EE 中，這可能難以正確實作。關於這個常見錯誤設定的說明，請參閱 [Bypassing Web Authentication and Authorization with HTTP Verb Tampering](../assets/REST_Security_Cheat_Sheet_Bypassing_VBAAC_with_HTTP_Verb_Tampering.pdf)。

## 防止亂序 API 執行

現代 REST API 常透過一系列端點來實作業務工作流程（例如：建立 → 驗證 → 核准 → 完成）。如果後端沒有明確驗證工作流程的狀態轉換，攻擊者可能會亂序呼叫端點，以繞過預期的控制。

### 問題

當攻擊者有以下行為時，就會發生亂序 API 執行：

- 直接呼叫後期階段的端點，跳過必要的工作流程步驟
- 跨工作流程邊界重放或重複使用權杖
- 利用「前端會強制執行正確順序」的假設

由於每個端點可能各自都有經過驗證與授權，傳統的存取控制檢查往往無法偵測這些問題。

### 範例

結帳工作流程預期以下順序：

```http
POST /checkout/create
POST /checkout/pay
POST /checkout/confirm
```

如果後端沒有驗證工作流程的狀態轉換，攻擊者就可以直接呼叫：

```http
POST /checkout/confirm
```

而不必完成付款。

### 預防指引

- 對每個請求，都在伺服器端強制執行工作流程狀態驗證
- 使用有限狀態或狀態機明確地為工作流程建模
- 將權杖或識別碼繫結到特定的工作流程階段
- 避免依賴前端邏輯來強制順序
- 以清楚的錯誤回應拒絕無效或亂序的轉換

### 測試檢查清單

- 端點能否被亂序呼叫？
- 每個端點是否驗證目前的工作流程狀態？
- 權杖能否跨工作流程步驟重複使用？
- 無效的狀態轉換是否一致地被拒絕？

## 輸入驗證

- 不要信任輸入的參數／物件。
- 驗證輸入：長度／範圍／格式與型別。
- 在 API 參數中使用數字、布林值、日期、時間或固定資料範圍等強型別，以達成隱含的輸入驗證。
- 以正規表示式限制字串輸入。
- 拒絕非預期／不合法的內容。
- 使用您所用語言中的驗證／清理（sanitation）函式庫或框架。
- 定義適當的請求大小上限，並以 HTTP 回應狀態 413 Request Entity Too Large 拒絕超過上限的請求。
- 考慮記錄輸入驗證的失敗。可以假設，每秒執行數百次輸入驗證失敗的人，不懷好意。
- 請參閱輸入驗證 cheat sheet 以取得完整說明。
- 使用安全的剖析器（parser）來剖析傳入的訊息。如果您使用 XML，請確保使用不會受到 [XXE](https://owasp.org/www-community/vulnerabilities/XML_External_Entity_%28XXE%29_Processing) 與類似攻擊的剖析器。

## 驗證內容類型

REST 請求或回應本文應與標頭中預期的內容類型相符。否則，這可能導致使用者／產生者端誤解，進而造成程式碼注入／執行。

- 在您的 API 中記載所有支援的內容類型。

### 驗證請求內容類型

- 對於有本文的請求，依據端點合約要求支援的 `Content-Type`，並以 [`415 Unsupported Media Type`](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.16) 拒絕不支援的媒體類型。不要僅針對沒有本文的請求要求 `Content-Type`。`406 Not Acceptable` 留給回應內容協商使用。
- 對於 XML 內容類型，請確保適當強化 XML 剖析器，請參閱 [XXE cheat sheet](XML_External_Entity_Prevention_Cheat_Sheet.md)。
- 透過明確定義內容類型，避免意外暴露非預期的內容類型，例如 [Jersey](https://jersey.github.io/)（Java）`@consumes("application/json"); @produces("application/json")`。這可避免例如 [XXE 攻擊](https://owasp.org/www-community/vulnerabilities/XML_External_Entity_%28XXE%29_Processing)的攻擊途徑。

### 傳送安全的回應內容類型

REST 服務通常允許多種回應類型（例如 `application/xml` 或 `application/json`），而用戶端會透過請求中的 Accept 標頭指定回應類型的偏好順序。

- **不要**單純把 `Accept` 標頭複製到回應的 `Content-type` 標頭。
- 選擇符合用戶端 `Accept` 偏好（包括媒體範圍與品質值）的受支援回應類型。如果沒有可接受的類型，且不會提供預設回應，則回傳 [`406 Not Acceptable`](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.7)。

回應中包含腳本程式碼（例如 JavaScript）的服務，必須特別小心防範標頭注入攻擊。

- 確保在回應中傳送與本文內容相符的預期內容類型標頭，例如 `application/json` 而不是 `application/javascript`。

## 管理端點

- 避免透過網際網路公開管理端點。
- 如果管理端點必須能透過網際網路存取，請確保使用者必須使用強驗證機制，例如多因素驗證。
- 透過不同的 HTTP 連接埠或主機公開管理端點，最好位於不同的網路介面卡（NIC）與受限制的子網路上。
- 以防火牆規則或使用存取控制清單（ACL）限制對這些端點的存取。

## 錯誤處理

- 以通用的錯誤訊息回應——避免不必要地透露失敗的細節。
- 不要把技術細節（例如呼叫堆疊或其他內部提示）傳給用戶端。

## 稽核日誌

- 在與安全相關的事件之前與之後寫入稽核日誌。
- 考慮記錄權杖驗證錯誤，以偵測攻擊。
- 事先清理日誌資料，以防範日誌注入攻擊。

## 安全標頭

有許多[與安全相關的標頭](https://owasp.org/www-project-secure-headers/)可以在 HTTP 回應中回傳，以指示瀏覽器以特定方式運作。然而，其中某些標頭是為 HTML 回應而設計，因此對不回傳 HTML 的 API 可能幾乎或完全沒有安全上的好處。請注意，如果 API 僅供非瀏覽器用戶端使用（例如行動應用程式、伺服器對伺服器呼叫、命令列工具），這些標頭大多不會有任何作用，因為它們是給瀏覽器的指令。

以下標頭應包含在所有可能被瀏覽器用戶端使用的 API 回應中：

| 標頭 | 理由 |
|--------|-----------|
| `Cache-Control: no-store` | 指示符合規範的私有與共用 HTTP 快取不要儲存回應，也不要把它重複用於另一個請求（[RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5)）。這無法防止應用程式程式碼進行儲存：[Cache API](https://developer.mozilla.org/en-US/docs/Web/API/Cache) 並不遵循 HTTP 快取標頭。請讓敏感的回應遠離由應用程式管理的快取；請參閱[離線應用程式指引](HTML5_Security_Cheat_Sheet.md#offline-applications)。 |
| `Content-Security-Policy: frame-ancestors 'none'` | 用來指定回應是否能在 `<frame>`、`<iframe>`、`<embed>` 或 `<object>` 元素中被嵌入框架的標頭。對 API 回應而言，沒有需要被嵌入這些元素中的需求。提供 `frame-ancestors 'none'` 可防止任何網域將 API 呼叫所回傳的回應嵌入框架。這個標頭可防範[拖放](https://www.w3.org/Security/wiki/Clickjacking_Threats#Drag_and_drop_attacks)式的點擊劫持攻擊。 |
| `Content-Type` | 用來指定回應內容類型的標頭。必須依據 API 呼叫所回傳的內容類型來指定。如果未指定或指定不正確，瀏覽器可能會嘗試猜測回應的內容類型，這可能導致 MIME 嗅探（sniffing）攻擊。如果 API 回應是 JSON，一個常見的內容類型值是 `application/json`。 |
| `Strict-Transport-Security` | 對於受有效 HSTS 政策涵蓋的主機，指示瀏覽器使用 HTTPS，並[在發生 TLS 錯誤時終止連線](https://www.rfc-editor.org/rfc/rfc6797.html#section-8.4)。除非政策已預先為人所知（例如透過預載入），否則最初的 HTTP 存取仍然暴露在風險中。HSTS 無法防範用戶端所信任的攻擊者憑證；請參閱 [HSTS 威脅限制](https://www.rfc-editor.org/rfc/rfc6797.html#section-14.8)。 |
| `X-Content-Type-Options: nosniff` | 指示瀏覽器一律使用 `Content-Type` 標頭中宣告的 MIME 類型，而不是嘗試根據檔案內容判斷 MIME 類型的標頭。帶有 `nosniff` 值的這個標頭可防止瀏覽器執行 MIME 嗅探，以及不當地將回應解讀為 HTML。 |
| `X-Frame-Options: DENY` | 已被 `Content-Security-Policy: frame-ancestors 'none'`（見上文）取代的舊式標頭。為了相容於不支援 CSP Level 2 的舊版瀏覽器，仍建議使用。提供 `DENY` 可防止任何網域將回應嵌入框架。 |

以下標頭僅用來在回應被呈現為 HTML 時提供額外的安全性。因此，如果 API **絕不**會在回應中回傳 HTML，那麼這些標頭可能就不是必要的。然而，如果對這些標頭的功能，或 API 回傳（或未來可能回傳）的資訊類型有任何不確定，則建議將它們納入，作為縱深防禦做法的一部分。

| 標頭 | 範例 | 理由 |
|--------|-----------|-----------|
| Content-Security-Policy | `Content-Security-Policy: default-src 'none'` | 大部分的 CSP 功能只會影響呈現為 HTML 的頁面。 |
| Permissions-Policy | `Permissions-Policy: accelerometer=(), ambient-light-sensor=(), autoplay=(), battery=(), camera=(), cross-origin-isolated=(), display-capture=(), document-domain=(), encrypted-media=(), execution-while-not-rendered=(), execution-while-out-of-viewport=(), fullscreen=(), geolocation=(), gyroscope=(), keyboard-map=(), magnetometer=(), microphone=(), midi=(), navigation-override=(), payment=(), picture-in-picture=(), publickey-credentials-get=(), screen-wake-lock=(), sync-xhr=(), usb=(), web-share=(), xr-spatial-tracking=()` | 這個標頭過去名為 Feature-Policy。當瀏覽器遵循這個標頭時，會透過指令（directive）來控制瀏覽器功能。範例以空的允許清單停用了許多允許的[指令名稱](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Permissions-Policy#directives)所對應的功能。套用此標頭時，請確認指令是最新的並符合您的需求。關於如何控制瀏覽器功能的詳細說明，請參閱這篇[文章](https://developer.chrome.com/en/docs/privacy-sandbox/permissions-policy)。 |
| Referrer-Policy | `Referrer-Policy: no-referrer` | 非 HTML 的回應不應觸發額外的請求。 |

## CORS

跨來源資源共用（Cross-Origin Resource Sharing，CORS）是 W3C 標準，可靈活指定允許哪些跨網域請求。透過傳送適當的 CORS 標頭，您的 REST API 會向瀏覽器表示，允許哪些網域（亦即來源，origin）對該 REST 服務發出 JavaScript 呼叫。

- 如果不支援／不預期有跨網域呼叫，請停用 CORS 標頭。
- 設定跨網域呼叫的來源時，在必要的範圍內盡可能具體。

## HTTP 請求中的敏感資訊

RESTful Web 服務應小心防止憑證外洩。密碼、安全權杖與 API 金鑰不應出現在 URL 中，因為這可能被 Web 伺服器日誌擷取，這使它們具有內在價值。

- 在 `POST`/`PUT` 請求中，敏感資料應在請求本文或請求標頭中傳輸。
- 在 `GET` 請求中，敏感資料應在 HTTP 標頭中傳輸。

**可以：**

`https://example.com/resourceCollection/[ID]/action`

`https://twitter.com/vanderaj/lists`

**不可以：**

`https://example.com/controller/123/action?apiKey=a53f435643de32`，因為 apiKey 在 URL 中。

## HTTP 回傳碼

HTTP 定義了[狀態碼](https://en.wikipedia.org/wiki/List_of_HTTP_status_codes)。設計 REST API 時，不要只用 `200` 表示成功或用 `404` 表示錯誤。請務必針對回應使用語意上適當的狀態碼。

以下是與安全相關的 REST API **狀態碼**的非完整精選。請用它確保您回傳正確的狀態碼。

| 狀態碼 | 訊息                | 說明                                                                                                                                                                                                          |
|-------------|------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 200         | OK                     |  對成功的 REST API 動作的回應。HTTP 方法可以是 GET、POST、PUT、PATCH 或 DELETE。                                                                                                                  |
| 201         | Created                |  請求已被滿足，且資源已建立。所建立資源的 URI 會在 Location 標頭中回傳。                                                                                            |
| 202         | Accepted               | 請求已被接受處理，但處理尚未完成。                                                                                                                                     |
| 301         | Moved Permanently       | 永久重新導向。                                                                                                                                                                                                |
| 304         | Not Modified           | 與快取相關的回應，當用戶端擁有與伺服器相同的資源副本時回傳。                                                                                                                  |
| 307         | Temporary Redirect     | 資源的暫時重新導向。                                                                                                                                                                                   |
| 400         | Bad Request            | 請求格式錯誤，例如訊息本文格式錯誤。                                                                                                                                                          |
| 401         | Unauthorized           | 提供了錯誤或沒有提供驗證 ID／密碼。                                                                                                                                                                      |
| 403         | Forbidden              |  當驗證成功，但已驗證的使用者沒有所請求資源的權限時使用。                                                                                                |
| 404         | Not Found              | 請求不存在的資源時。                                                                                                                                                                            |
| 405         | Method Not Allowed     |  針對非預期 HTTP 方法的錯誤。例如，REST API 預期 HTTP GET，但使用了 HTTP PUT。                                                                                                    |
| 406         | Not Acceptable         | 沒有任何支援的回應表示法能滿足用戶端的內容協商偏好，且伺服器不會傳送預設的表示法。                                                                                                                    |
| 413         | Payload too large      | 用來表示請求大小超過給定的上限，例如與檔案上傳有關時。                                                                                                                          |
| 415         | Unsupported Media Type | 請求的內容格式是目標方法不支援的格式。                                                                                                                                                      |
| 429         | Too Many Requests      |  在可能偵測到 DOS 攻擊，或請求因速率限制而被拒絕時使用此錯誤。                                                                                                           |
| 500         | Internal Server Error  | 非預期的狀況使伺服器無法滿足請求。請注意，回應不應透露有助於攻擊者的內部資訊，例如詳細的錯誤訊息或堆疊追蹤。 |
| 501         | Not Implemented        | REST 服務尚未實作所請求的操作。                                                                                                                                                      |
| 503         | Service Unavailable    |  REST 服務暫時無法處理請求。用來通知用戶端應稍後再重試。                                                                                         |

缺少或無效 API 金鑰時，不要回傳帶有空本文的 `200`：用戶端無法區分「沒有資料」與「未經驗證」。對缺少或無效的金鑰回傳 `401`，對有效但缺乏該資源存取權的金鑰回傳 `403`。

關於 REST API 中 HTTP 回傳碼使用方式的更多資訊，可在[這裡](https://www.restapitutorial.com/httpstatuscodes.html)與[這裡](https://restfulapi.net/http-status-codes)找到。

## 參考資料

- [RFC 8725: JSON Web Token Best Current Practices](https://datatracker.ietf.org/doc/html/rfc8725)
- [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110#section-15.5.4)
