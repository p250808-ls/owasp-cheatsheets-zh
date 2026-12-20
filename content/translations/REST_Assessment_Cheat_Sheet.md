# REST 評估 Cheat Sheet

## 關於 RESTful Web 服務

Web 服務（Web Services）是用於機器對機器通訊的 Web 技術實作。因此它們被用於應用程式間的通訊、Web 2.0 與 Mashup，以及供桌面與行動應用程式呼叫伺服器。

RESTful Web 服務（通常簡稱 REST）是以 RESTful 設計模式為基礎的輕量級 Web 服務變體。實務上，RESTful Web 服務使用的 HTTP 請求與一般的 HTTP 呼叫相似，相較之下，SOAP 等其他 Web 服務技術則使用複雜的協定。

## RESTful Web 服務的重要相關特性

- 使用 HTTP 方法（`GET`、`POST`、`PUT` 與 `DELETE`）作為所請求操作的主要動詞。
- 非標準的參數規格：
    - 作為 URL 的一部分。
    - 位於標頭中。
- 在參數值、請求本文或回應本文中使用 JSON 或 XML 的結構化參數與回應。這些是傳遞機器可用資訊所必需的。
- 自訂的驗證與工作階段管理，通常使用自訂的安全權杖：這是必要的，因為機器對機器的通訊不允許有登入程序。
- 缺乏正式文件。Sun Microsystems 曾提交一份[描述 RESTful Web 服務的標準提案，稱為 WADL](http://www.w3.org/Submission/wadl/)，但從未被正式採用。

## 對 RESTful Web 服務進行安全測試的挑戰

- 檢查應用程式並不會揭露攻擊面，亦即 RESTful Web 服務所使用的 URL 與參數結構。原因如下：
    - 沒有任何應用程式會使用服務所公開的全部功能與參數
    - 實際被使用的功能，通常是由用戶端程式碼動態啟用，而不是頁面上的連結。
    - 用戶端應用程式通常不是 Web 應用程式，無法檢查啟用的連結，甚至無法檢查相關程式碼。
- 參數是非標準的，因此很難判斷什麼只是 URL 的一部分或固定的標頭，什麼才是值得進行[模糊測試（fuzzing）](https://owasp.org/www-community/Fuzzing)的參數。
- 作為機器介面，使用的參數數量可能非常龐大，例如一個 JSON 結構可能包含數十個參數。對每一個參數進行[模糊測試](https://owasp.org/www-community/Fuzzing)會大幅拉長測試所需的時間。
- 自訂的驗證機制需要逆向工程，也讓常見工具無法使用，因為它們無法追蹤登入工作階段。

## 如何對 RESTful Web 服務進行滲透測試

透過文件判定攻擊面——如果允許某種程度的白箱（clear-box）測試，並能取得服務的相關資訊，RESTful 滲透測試的成效可能更好。

這些資訊能確保對攻擊面有更完整的涵蓋。可以尋找的資訊包括：

- 正式的服務描述——對於 SOAP 等其他類型的 Web 服務，通常可取得以 WSDL 撰寫的正式描述，但 REST 很少如此。話雖如此，WSDL 2.0 或 WADL 都可以描述 REST，有時也會被使用。
- 使用該服務的開發者指南，可能不夠詳細，但通常找得到，甚至可能被視為*不透明箱（opaque-box）*測試。
- 應用程式原始碼或設定——在許多框架（包括 dotNet）中，REST 服務的定義可能很容易從設定檔取得，而不必從程式碼取得。

使用[代理伺服器（proxy）](https://www.zaproxy.org/)收集完整的請求——這雖然一直是重要的滲透測試步驟，但對於以 REST 為基礎的應用程式更為重要，因為應用程式的使用者介面可能無法提供實際攻擊面的線索。

請注意，代理伺服器必須能收集完整的請求，而不只是 URL，因為 REST 服務使用的不只是 GET 參數。

分析所收集的請求，以判定攻擊面：

- 尋找非標準參數：
    - 尋找異常的 HTTP 標頭——這些很多時候就是基於標頭的參數。
    - 判斷某個 URL 區段是否在不同 URL 間有重複的模式。這類模式可能包含日期、數字或類似 ID 的字串，並表示該 URL 區段是嵌入 URL 的參數。
        - 例如：`http://server/srv/2013-10-21/use.php`
    - 尋找結構化的參數值——這些可能是 JSON、XML 或非標準結構。
    - 如果 URL 的最後一個元素沒有副檔名，它可能是個參數。如果應用程式技術通常使用副檔名，或前面的區段確實有副檔名，這種情況尤其明顯。
        - 例如：`http://server/svc/Grid.asmx/GetRelatedListItems`
    - 尋找變化極大的 URL 區段——單一 URL 區段若有許多不同的值，可能是參數，而不是實體目錄。
        - 例如，如果 URL `http://server/src/XXXX/page` 的 `XXXX` 重複出現數百種值，那麼 `XXXX` 很可能是參數。

驗證非標準參數：在某些情況下（並非全部），把疑似參數的 URL 區段之值，設成預期為無效的值，有助於判斷它是路徑元素還是參數。如果是路徑元素，Web 伺服器會回傳 *404* 訊息；而如果是參數的無效值，由於該值在 Web 伺服器層級是合法的，回應會是應用程式層級的訊息。

分析所收集的請求以最佳化[模糊測試](https://owasp.org/www-community/Fuzzing)——在找出可進行模糊測試的潛在參數之後，分析針對每個參數所收集的值，以判定：

- 有效值與無效值，以便讓[模糊測試](https://owasp.org/www-community/Fuzzing)能聚焦於邊際的無效值。
    - 例如，對於一個經查總是正整數的值，傳送 *0*。
- 可讓測試超出目前使用者預期被分配範圍的序列。

最後，在進行[模糊測試](https://owasp.org/www-community/Fuzzing)時，別忘了模擬所使用的驗證機制。

## 評估以 OpenAPI 與 Swagger 為基礎的 REST API

現代 REST API 通常會以 [OpenAPI](https://spec.openapis.org/oas/v3.1.0)（前身為 Swagger）發布機器可讀的描述。與上述的 WADL 選項不同，這種格式被廣泛採用，對評估而言，它是找到攻擊面最快的途徑。

- 先探測常見的描述位置——`/openapi.json`、`/swagger.json` 與 `/docs`——再考慮只依賴透過[代理伺服器](https://www.zaproxy.org/)擷取的流量。該描述會在同一處列出路徑、方法、參數、結構描述與安全需求。
- 將描述與觀察到的行為互相對照。呼叫描述中沒有提到的端點，並傳送結構描述未定義的欄位；API 接受未記載的欄位是需要調查的差異，但並不證明違反了合約，因為依預期的結構描述及其文件而定，額外的屬性可能是有效的。在將該欄位視為違規之前，請先將您的觀察與預期的結構描述及授權政策做比較（參見下方的 mass assignment）。
- 從結構描述進行模糊測試：先從符合已宣告型別、必要欄位與 `enum` 值的有效請求開始，然後一次變動一項限制，遵循上述相同的[模糊測試](https://owasp.org/www-community/Fuzzing)方法。
- 依據實際生效的 OpenAPI [`security`](https://spec.openapis.org/oas/v3.1.0#security-requirement-object) 需求，建立每個操作的安全測試矩陣；除非操作宣告了自己的 `security`（此時該宣告會取代而不是合併根層級的需求），否則生效的就是根層級的需求：無憑證、有效的權杖，以及缺少所宣告需求的權杖（參見下一節）。[`securitySchemes`](https://spec.openapis.org/oas/v3.1.0#security-scheme-object) 只是定義這些需求所引用的可重複使用安全機制。

## JWT 與 OAuth2 評估

REST API 的強度取決於它前面的權杖檢查，因此在測試其背後的端點之前，應先測試權杖處理本身。

- 竄改權杖：修改酬載中的宣告（claim）、以您控制的金鑰重新簽章，或移除簽章，並確認 API 會拒絕它。也要嘗試 `alg: none` 與演算法混淆（algorithm confusion）。對應的伺服器端規則請見 [JSON Web Token Cheat Sheet](JSON_Web_Token_Cheat_Sheet.md) 與 [REST Security Cheat Sheet](REST_Security_Cheat_Sheet.md#jwt)，威脅背景則請見 [RFC 8725](https://datatracker.ietf.org/doc/html/rfc8725)。
- 傳送已過期（`exp`）、尚未生效（`nbf`），或簽發給其他簽發者（`iss`）或受眾（`aud`）的權杖。這些[標準宣告](https://datatracker.ietf.org/doc/html/rfc7519#section-4)必須對照 API 的設定進行檢查，而不是照單全收地信任。
- 傳送格式錯誤的權杖——被截斷或多出的部分、無效的 Base64 或 JSON——並確認 API 回傳的是驗證失敗，而不是伺服器錯誤或只解析了一部分的權杖。
- 檢查 scope 與角色的強制執行：使用其 [OAuth 2.0](https://www.rfc-editor.org/rfc/rfc6749) scope 未授予該操作的有效權杖，以及屬於較低權限角色而缺少該操作權限的有效權杖，來呼叫每個操作。兩者都應被拒絕取得結果，無論讀取或寫入操作皆然，並回傳該 API 已記載的回應政策對此類拒絕所規定的狀態碼：例如 [RFC 6750 第 3.1 節](https://www.rfc-editor.org/rfc/rfc6750#section-3.1)針對 bearer 請求所述的 [`401 Unauthorized`](https://www.rfc-editor.org/rfc/rfc9110#section-15.5.2) 或 [`403 Forbidden`](https://www.rfc-editor.org/rfc/rfc9110#section-15.5.4)，或是當 API [隱藏資源的存在](https://www.rfc-editor.org/rfc/rfc9110#section-15.5.4)時使用 `404 Not Found`。

## 物件層級授權失效（BOLA）

[物件層級授權失效（Broken Object Level Authorization）](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/)是 [IDOR](https://owasp.org/www-community/attacks/insecure_direct_object_reference) 在 API 中的形式：端點使用請求中的識別碼，卻沒有檢查呼叫者是否可以存取該識別碼所指向的物件。

- 執行交換測試：以兩個帳戶或租戶建立同一類物件，然後在另一個工作階段的識別碼下重播每個請求。涵蓋讀取與寫入（`GET`、`PUT`、`PATCH`、`DELETE`）；常見的結果是同一資源上的 `GET` 有擁有者檢查，但 `PUT` 卻沒有檢查。
- 優先使用另一個工作階段已能觀察到的識別碼——清單回應、錯誤訊息、通知連結——而不是猜測，並包含巢狀路由，例如 `/users/{id}/orders/{id}`，這類路由通常只對外層資源強制執行授權。
- 也要測試垂直權限提升：使用低權限權杖去呼叫同一個 API 中僅限擁有者或僅限管理員的操作；某個角色是否能呼叫此類操作，屬於[功能層級授權失效（Broken Function Level Authorization）](https://owasp.org/API-Security/editions/2023/en/0xa5-broken-function-level-authorization/)，與 BOLA 的逐物件存取是不同的檢查。
- 對 API 公開的每種物件類型重複上述測試；物件就在請求中識別碼最終所指向的任何地方，而不只是明顯的個人資料或訂單端點。

預防指引請見 [Insecure Direct Object Reference Prevention Cheat Sheet](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md) 與 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md)；測試方法請見 [WSTG IDOR 測試](https://wstg.owasp.org/latest/09-Authorization/04-Insecure_Direct_Object_References/)。

## JSON API 中的 Mass Assignment

當框架將 JSON 請求本文直接繫結到內部物件時，只要一個請求就能測試 [mass assignment](Mass_Assignment_Cheat_Sheet.md)：用戶端傳送的任何內容都可能被寫入，包括 API 從未公布的欄位。

- 取一個一般的建立或更新請求，加入合約之外的欄位——角色、驗證旗標、內部識別碼——然後讀回該物件，看這些欄位是否被儲存。對巢狀物件與陣列，以及每個更新動詞（包括部分更新的端點）重複測試。
- 要確認實際效果，而不只是回顯：回應中回顯某個欄位的意義不大，要等後續請求顯示它已被保存並改變了行為才算數。
- 將伺服器接受但結構描述未定義的每個欄位，都視為此測試的候選對象（參見上方的 OpenAPI 一節）。

關於弱點分類，請參閱 [CWE-915](https://cwe.mitre.org/data/definitions/915.html)。

## 速率限制與節流評估

缺少或薄弱的限制，會讓攻擊者能隨意猜測憑證、蒐集資料或消耗容量；這就是 [API4:2023 Unrestricted Resource Consumption](https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/)。

- 對驗證、權杖與帳戶復原端點發送請求，並檢查節流是否啟動；若沒有節流，密碼猜測與[憑證填充（credential stuffing）](Credential_Stuffing_Prevention_Cheat_Sheet.md)的成本仍然很低。可與 Web 應用程式的[登入節流](Authentication_Cheat_Sheet.md#login-throttling)期望相比較。
- 測試成本高的操作——搜尋、匯出、批次寫入——並留意它們是否有任何限制。以請求頻率進行節流，本身並不能限制單一請求內所執行的工作量，所以也要檢查單一請求可能造成多少成本。
- 找出限制是以什麼作為鍵值（key）：以 IP 為單位的限制，只要更換位址就能繞過，所以以帳戶或 API 金鑰為單位的限制仍必須有效，而且已驗證的工作階段不得停用這些限制。
- 記錄觀察到的限制、觸發的時間點，以及回傳的回應，使每項發現都能精確指出缺少的控制措施。

## 相關資源

請參閱 [REST Security Cheat Sheet](REST_Security_Cheat_Sheet.md)，了解與這些評估主題相對應的實作指引。

## 參考資料

- [RFC 8725: JSON Web Token Best Current Practices](https://datatracker.ietf.org/doc/html/rfc8725)
- [RFC 6750: OAuth 2.0 Bearer Token Usage](https://www.rfc-editor.org/rfc/rfc6750#section-3.1)
