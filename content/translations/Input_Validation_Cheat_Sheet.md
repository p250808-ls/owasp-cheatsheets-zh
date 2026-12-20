# Input Validation Cheat Sheet

## 簡介

輸入驗證（input validation）會在應用程式使用資料之前，檢查資料是否符合應用程式的要求。它能降低格式錯誤的資料、無效的業務操作以及過度資源消耗的風險。[OWASP 的 Proactive Control C3](https://top10proactive.owasp.org/archive/2024/the-top-10/c3-validate-input-and-handle-exceptions/) 區分了驗證，以及使用該資料時所需要的額外防禦：

- 對 SQL 使用[參數化查詢](SQL_Injection_Prevention_Cheat_Sheet.md)，並使用[情境感知的輸出編碼](Cross_Site_Scripting_Prevention_Cheat_Sheet.md#output-encoding)來防止跨站腳本攻擊（XSS）。
- 另外檢查[授權](Authorization_Cheat_Sheet.md)：有效的帳號識別碼並不代表呼叫者可以存取該帳號。

## 輸入驗證策略

要同時驗證**語法**（預期的型別與格式）與**語意**（該值對這項操作是否合理）。例如，訂位需要有效的日期，且結束日期要晚於開始日期。[CWE-20](https://cwe.mitre.org/data/definitions/20.html) 描述了這些檢查，包括相關欄位之間的一致性。

為每個欄位定義規則：

| 輸入 | 要強制執行的規則 |
| --- | --- |
| 固定選項 | 必須完全屬於允許的集合，包括從下拉選單送出的值 |
| 數字與日期 | 預期的型別、接受的格式，以及最小值與最大值 |
| 字串 | 長度限制，以及該欄位所要求的字元或結構 |
| 物件 | 允許的欄位、必要的欄位，以及缺漏值或 null 值的規則 |
| 陣列 | 項目數量的最小值與最大值，以及對每個項目（包括巢狀物件）的驗證 |

### 允許清單與拒絕清單

定義應用程式接受什麼，並拒絕不在這些規則內的值。不要試圖辨識每一個惡意字串。例如，封鎖撇號（apostrophe）會拒絕合法的姓名，卻無法讓資料庫查詢變得安全。對於自由格式的留言，允許清單可以容許廣泛的 Unicode 文字、同時限制其長度；不必把使用者限制在字母與數字。

## 實作輸入驗證

### 先安全地解析，再驗證

在緩衝或解析輸入之前，先套用請求大小限制，並設定解析器的限制，例如最大巢狀深度。JSON 明確支援[對大小、深度與數字的實作限制](https://www.rfc-editor.org/info/rfc8259/#section-9)。解析之後才做的結構描述（schema）檢查，無法保護已經耗盡資源的解析器。

針對預期的格式使用持續維護的解析器，處理解析失敗，並在進行業務處理或儲存之前驗證解析出來的值。請將解析器設定為適用於不受信任的輸入；參閱 [XML External Entity Prevention](XML_External_Entity_Prevention_Cheat_Sheet.md#general-guidance) 與 [Deserialization](Deserialization_Cheat_Sheet.md)。把文字轉換為整數只確立了型別：它並不能確立可接受的數量。

在檢查欄位規則之前，先依協定解碼。驗證實際將被使用的表示形式，並避免在下游再次解碼；[CWE-20](https://cwe.mitre.org/data/definitions/20.html) 說明了不一致的解碼如何使先前的檢查失效。

### 驗證結構化資料

使用你的框架提供的驗證器或結構描述驗證器，來強制執行欄位規則。對於 JSON，請明確設定[必要屬性與額外屬性](https://json-schema.org/understanding-json-schema/reference/object)；僅僅列出屬性，既不會使其成為必要，也不會拒絕未知的欄位。對巢狀物件套用結構描述，並使用[項目結構描述與陣列長度限制](https://json-schema.org/understanding-json-schema/reference/array)。將業務檢查（例如日期先後順序）與這些結構檢查放在一起。

以清楚的錯誤拒絕無效的請求；不要用只驗證到一半的資料繼續進行。只將預期的輸入欄位繫結到應用程式物件；參閱 [Mass Assignment](Mass_Assignment_Cheat_Sheet.md)。

### 驗證自由格式的 Unicode 文字

在各元件之間約定字元編碼，並拒絕格式錯誤的輸入。保留姓名與留言中合法的標點符號與文字系統。若欄位需要 Unicode 正規化以進行一致的比較，請在驗證、儲存與比較之前定義並套用相同的政策。[Unicode Standard Annex #15](https://www.unicode.org/reports/tr15/) 定義了正規化形式，並警告相容性正規化可能抹除有意義的差異。正規化不是清理（sanitization），也不能取代輸出編碼。

### 正規表示式（Regex）

將正規表示式用於簡單、結構化的欄位。要求整個值都符合，並在可用時使用像 [Python 的 `fullmatch`](https://docs.python.org/3/library/re.html#re.fullmatch) 這樣的 API。請檢查所用引擎的字元類別與換行行為，而不要假設模式在各語言中的表現完全相同。

在比對之前先限制輸入長度、避免會造成過度回溯（backtracking）的模式，並在支援時使用非回溯引擎或比對逾時機制。測試有效、無效與接近符合的值；[Microsoft 的正規表示式指引](https://learn.microsoft.com/en-us/dotnet/standard/base-types/best-practices-regex)說明了為何接近符合的值可能造成阻斷服務。將逾時視為驗證失敗。

### 驗證豐富的使用者內容

接受使用者撰寫的 HTML 時，請使用持續維護的 [HTML 清理函式庫](Cross_Site_Scripting_Prevention_Cheat_Sheet.md#html-sanitization)。輸入驗證與正規表示式無法取代這項控制措施。

### 檔案上傳驗證

將送出的檔名與內容類型視為不受信任的中繼資料。在協定解碼之後再驗證檔名；單靠允許的副檔名並不能確立內容是安全的。關於內容檢查、大小限制、儲存與安全提供檔案，請遵循 [File Upload Cheat Sheet](File_Upload_Cheat_Sheet.md)。如果檔名或任何其他輸入成為檔案系統路徑的一部分，請遵循 [Path Traversal Prevention Cheat Sheet](Path_Traversal_Prevention_Cheat_Sheet.md)。

### 電子郵件地址驗證

使用持續維護、且與你的郵件系統所支援之地址相容的電子郵件驗證函式庫。格式驗證無法證明對信箱的存取權。關於比對政策、擁有權驗證與電子郵件變更流程，請遵循 [Email Validation and Verification](Email_Validation_and_Verification_Cheat_Sheet.md)。

### Host 與轉送標頭

`Host` 標頭（HTTP/2 與 HTTP/3 中為 `:authority`）是由用戶端選擇的，`Forwarded` 與 `X-Forwarded-*` 標頭也一樣，除非是由你控制的代理設定的（[RFC 9110: Host and :authority](https://www.rfc-editor.org/rfc/rfc9110.html#section-7.2)、[RFC 7239](https://www.rfc-editor.org/rfc/rfc7239.html#section-8.1)）。如果應用程式用它們來建立連結、挑選租戶或路由請求，攻擊者就可能讓應用程式寄出的密碼重設連結帶有攻擊者的網域、使快取被投毒，或觸及內部的虛擬主機（[PortSwigger: HTTP Host header attacks](https://portswigger.net/web-security/host-header)、[WSTG: Testing for Host Header Injection](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/07-Input_Validation_Testing/17-Testing_for_Host_Header_Injection/)）。

- 以設定檔而非請求來建立絕對 URL，例如密碼重設與電子郵件連結（[Forgot Password Cheat Sheet](Forgot_Password_Cheat_Sheet.md)）。
- 只接受應用程式所服務的主機名稱，並拒絕其他請求。大多數框架都有相關設定，例如 Django 的 [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/stable/ref/settings/#allowed-hosts)、ASP.NET Core 的 [`AllowedHosts`](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/servers/kestrel/host-filtering) 以及 Rails 的 [`config.hosts`](https://guides.rubyonrails.org/configuring.html#actiondispatch-hostauthorization)。請明確設定它，因為在設定 `config.hosts` 之前，Rails 在開發環境之外不做任何 `Host` 檢查，而 ASP.NET Core 的主機篩選預設是停用的。不要使用萬用的 `*`，它會允許任何主機。
- 只有當 `Forwarded` 與 `X-Forwarded-*` 的值來自你自己的代理時才使用它們，並讓位於邊緣的代理移除任何由用戶端送來的此類標頭（[Spring: Forwarded headers security considerations](https://docs.spring.io/spring-framework/reference/web/webmvc/filters.html#filters-forwarded-headers-security)）。
- 為反向代理或負載平衡器設定一個不服務應用程式的預設虛擬主機。它只會收到 `Host` 不符合任何網站的請求，因此點名內部網站的請求仍然能到達內部網站（[nginx: How nginx processes a request](https://nginx.org/en/docs/http/request_processing.html)）。

```python
# Django settings.py
ALLOWED_HOSTS = ["www.example.com"]
```

關於快取鍵中的主機處理，請參閱 [Web Cache Security Cheat Sheet](Web_Cache_Security_Cheat_Sheet.md)。

### 回應標頭值中的 CRLF

應用程式從請求複製到回應標頭的值，例如 `Location` 中重新導向的目標，或 `Set-Cookie` 中的 cookie 值，不得包含歸位字元（CR）或換行字元（LF）。若包含，攻擊者就能結束該標頭行並加入自己的標頭，或開啟第二個回應，進而使快取被投毒，或將腳本傳送給其他使用者（[CWE-113](https://cwe.mitre.org/data/definitions/113.html)、[WSTG: Testing for HTTP Splitting/Smuggling](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/07-Input_Validation_Testing/15-Testing_for_HTTP_Splitting_Smuggling/)）。[RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#section-5.5) 將含有 CR、LF 或 NUL 的欄位值稱為「無效且危險」，並要求 HTTP 接收方要不拒絕該訊息，要不在進一步處理或轉送之前，將這些字元各自替換為空格。該規則適用於 HTTP 實作；應用程式則應如下所述直接拒絕這類值。

- 拒絕含有 CR、LF 或 NUL 的值，而不是把這些字元剝除，並且只允許標頭預期的格式，例如重新導向時使用允許清單中的路徑（[Unvalidated Redirects and Forwards Cheat Sheet](Unvalidated_Redirects_and_Forwards_Cheat_Sheet.md)）。
- 只解碼一次，然後再驗證。對編碼後的形式做檢查會漏掉 `%0d%0a`，而在檢查之後再次解碼會讓這些字元重新出現（[CWE-113](https://cwe.mitre.org/data/definitions/113.html)）。
- 透過框架的標頭 API 設定標頭，而不是寫出原始的標頭行。確認你的框架版本會拒絕標頭值中的 CR 與 LF，而且在它不會拒絕的情況下不要依賴它。
- 對每一個最終會出現在回應標頭中的參數，以編碼後的 CRLF 進行測試。

關於日誌項目中的 CR 與 LF，請參閱 [Logging Cheat Sheet](Logging_Cheat_Sheet.md)。

## 常見陷阱

- **僅在用戶端檢查：** 即使瀏覽器檢查了相同的欄位，也要在伺服器端驗證。[用戶端驗證是可以被繞過的](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Forms/Form_validation)；請用它來提供即時回饋。
- **信任內部來源：** 當資料跨越信任邊界時，要驗證來自內部 API、合作夥伴資料來源、佇列與已儲存記錄的資料。內部傳輸並不能保證某個值符合接收元件的規則（[CWE-20](https://cwe.mitre.org/data/definitions/20.html)）。
- **使用拒絕清單或「清除」輸入：** 套用針對各欄位的接受規則。移除可疑字元可能改變語意，而且仍然不能提供查詢參數化或輸出編碼。
- **只做到解析或外層欄位為止：** 要測試被拒絕的範圍、缺漏的欄位、無效的巢狀項目與過大的陣列，而不只是格式錯誤的語法。
- **假設正規表示式或 Unicode 正規化就能讓資料安全：** 檢查整個值的比對與資源限制；讓正規化與欄位的意義保持一致。
- **信任上傳的中繼資料：** 使用上述的檔案上傳控制措施；檢查檔名並不等於檢查檔案內容。
- **逐字記錄被拒絕的輸入：** 記錄失敗與相關的中繼資料，但不要包含密碼或完整的請求本文。對保留下來的任何不受信任的值，依日誌格式進行跳脫，以防止日誌注入；參閱 [Logging: Event collection](Logging_Cheat_Sheet.md#event-collection) 與 [Data to exclude](Logging_Cheat_Sheet.md#data-to-exclude)。

## 參考資料

- [OWASP Top 10 Proactive Controls 2024: C3 — Validate all Input & Handle Exceptions](https://top10proactive.owasp.org/archive/2024/the-top-10/c3-validate-input-and-handle-exceptions/)
- [CWE-20: Improper Input Validation](https://cwe.mitre.org/data/definitions/20.html)
- [Unicode Standard Annex #15: Unicode Normalization Forms](https://www.unicode.org/reports/tr15/)
