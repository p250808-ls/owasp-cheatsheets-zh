# 微服務安全 Cheat Sheet

## 簡介

微服務架構（microservice architecture）越來越常被用於設計與實作應用系統，無論是雲端或地端基礎設施、大規模應用程式與服務皆然。在應用程式的設計與實作階段，有許多安全挑戰需要處理。設計階段必須處理的基本安全需求是驗證（authentication）與授權（authorization）。因此，應用程式安全架構師必須了解並正確運用既有的架構模式，才能在以微服務為基礎的系統中實作驗證與授權。本 cheat sheet 的目標是找出這些模式，並向應用程式安全架構師提供運用這些模式的可行方式建議。

## 邊緣層級授權

使用閘道（gateway）檢查來拒絕未經授權的進入請求，並防止繞過這些檢查的直接存取。當需要資源或業務情境時，細粒度的授權仍應保留在服務端。關於閘道與代理（proxy）的強制執行、其限制，以及傳遞授權情境，請參閱 [Authorization Patterns](Authorization_Patterns_Cheat_Sheet.md#gateway-and-proxy-enforcement)。

## 服務層級授權

每個服務都必須對其受保護的操作強制執行存取控制，包括內部呼叫。隨著系統成長，應優先使用共用且經過審查的政策，並在服務端強制執行物件、租戶（tenant）及業務特定的規則。關於政策的放置位置，請參閱 [Authorization Patterns](Authorization_Patterns_Cheat_Sheet.md#service-level-authorization)；關於更新與中斷處理，請參閱 [Policy and Data Distribution](Authorization_Policy_And_Data_Distribution_Cheat_Sheet.md)。閘道檢查是這些控制措施的補充；它們無法證明下游操作已獲授權。

## 外部實體身分傳遞

以每個接收服務都能驗證的形式傳遞已驗證的使用者情境，並另外對呼叫端服務進行驗證。簽章保護的是斷言（assertion）的完整性；它本身並不會授予對所請求資源的存取權。關於轉發、權杖交換（token exchange）、受信任的內部斷言及其限制，請參閱 [Identity Propagation Patterns](Identity_Propagation_Patterns_Cheat_Sheet.md)。

## 服務對服務驗證

### 既有模式

#### 雙向傳輸層安全性

使用 mTLS 方式時，每個微服務除了能達成所傳輸資料的機密性與完整性外，還能合法地識別自己正在與誰通訊。部署中的每個微服務都必須持有一組公開／私密金鑰對，並使用該金鑰對透過 mTLS 向接收方微服務進行驗證。mTLS 通常以自行代管的公開金鑰基礎建設（Public Key Infrastructure）來實作。使用 mTLS 的主要挑戰在於金鑰配發與信任引導（trust bootstrap）、憑證撤銷，以及金鑰輪替。

#### 基於權杖

基於權杖（token-based）的方式運作於應用層。權杖是一種容器，可以包含呼叫者 ID（微服務 ID）及其權限（scope）。呼叫端微服務可以使用自己的服務 ID 與密碼呼叫專用的安全權杖服務來取得已簽章的權杖，然後將它附加在每個外送請求上，例如透過 HTTP 標頭。被呼叫的微服務可以取出權杖，並以線上或離線方式驗證。
![Signed ID propagation](../assets/Token_validation.png)

請依據所需的撤銷回應時間、權杖有效期限與可用性需求來選擇權杖驗證方式：

1. 線上驗證：
    - 微服務向權杖服務查詢。以 OAuth 而言，[權杖內省（token introspection）](https://www.rfc-editor.org/rfc/rfc7662.html#section-2.2)會回報權杖是否仍有效，並能反映授權伺服器已知的撤銷狀態。
    - 網路呼叫會增加延遲，並且依賴權杖服務的可用性。[快取內省回應會延遲撤銷的偵測](https://www.rfc-editor.org/rfc/rfc7662.html#section-4)；快取時間應限制在所需的新鮮度內，且絕不可超過權杖的到期時間。
2. 本地驗證：
    - 微服務使用受信任的簽發者金鑰與適用的權杖規範（profile）來驗證已簽章的權杖。例如，[RFC 9068 定義了 JSON Web Token（JWT）存取權杖的驗證](https://www.rfc-editor.org/rfc/rfc9068.html#section-4)；只驗證簽章並不足夠。請參閱[在每個邊界進行驗證](Identity_Propagation_Patterns_Cheat_Sheet.md#validation-at-each-boundary)。
    - 這能避免每個請求都要呼叫內省，但單靠本地驗證無法在權杖到期前偵測到伺服器端的撤銷。請使用[權杖有效期限或額外的撤銷機制](https://www.rfc-editor.org/info/rfc7009/#section-3)，以滿足所需的回應時間。

兩種方式都無法取代服務層級授權。若無法完成所需的權杖驗證，就應拒絕請求。

在大多數情況下，基於權杖的驗證是在 TLS 之上運作，TLS 可提供傳輸中資料的機密性與完整性。

## 日誌記錄

微服務系統中的日誌服務，目標是達成課責性（accountability）與可追溯性（traceability）的原則，並協助透過日誌分析偵測營運中的安全異常。因此，應用程式安全架構師必須了解並妥善運用既有的架構模式，在以微服務為基礎的系統中實作供安全營運使用的稽核日誌。下圖顯示了高階架構設計，其依據以下原則：

- 每個微服務使用標準輸出（透過 stdout、stderr）將日誌訊息寫入本地檔案。
- 日誌代理程式（logging agent）定期擷取日誌訊息，並將它們傳送（發布）到訊息代理（message broker，例如 NATS、Apache Kafka）。
- 中央日誌服務訂閱訊息代理中的訊息，接收並處理它們。
![Logging pattern](../assets/ms_logging_pattern.png)

以下列出對日誌子系統架構的高階建議及其理由。

1. 在此模式中，請在本地緩衝日誌，讓下游暫時中斷時不會立即中斷日誌收集。本地檔案並不保證不遺失任何資料的傳遞：儲存空間限制、輪替（rotation）與節點遺失，都可能在記錄送出之前就將其移除。例如，[Kubernetes 記載了容器日誌的輪替與驅逐行為](https://kubernetes.io/docs/concepts/cluster-administration/logging/#how-nodes-handle-container-logs)。
2. 在同一台主機上執行專用的日誌代理程式，以收集並轉發本地日誌。代理程式失效後，它只能繼續傳送仍保留在本地的記錄。
3. 使用訊息代理讓日誌收集與中央處理解耦。請定義緩衝上限以及儲存空間滿載時的行為，監控傳遞失敗，並測試中斷後的復原；請參閱[日誌驗證](Logging_Cheat_Sheet.md#verification)。僅靠訊息代理無法防止日誌遺失或阻斷服務。
4. 日誌代理程式與訊息代理應（shall）使用雙向驗證（例如基於 TLS）來加密所有傳輸的資料（日誌訊息）並驗證彼此的身分：
    - 這可以緩解以下威脅：微服務偽冒、日誌／傳輸系統偽冒、網路流量注入、網路流量嗅探
5. 訊息代理應（shall）強制執行存取控制政策，以緩解未經授權的存取，並落實最小權限原則：
    - 這可以緩解微服務權限提升的威脅
6. 在微服務輸出日誌項目之前（包括輸出到本地檔案或標準輸出），就要排除機密及不必要的敏感資料。代理程式端的過濾是額外的保障措施；它無法移除已經寫入本地日誌的敏感資料。請遵循 [OWASP Logging Cheat Sheet 關於應排除資料的指引](Logging_Cheat_Sheet.md#data-to-exclude)。
7. 微服務應（shall）產生關聯 ID（correlation ID），以唯一識別每條呼叫鏈，並協助將日誌訊息分組以便調查。日誌代理程式應（shall）在每則日誌訊息中包含關聯 ID。
8. 日誌代理程式應（shall）定期提供健康與狀態資料，以表明其可用或不可用。
9. 日誌代理程式應（shall）以結構化日誌格式（例如 JSON、CSV）發布日誌訊息。
10. 日誌代理程式應（shall）在日誌訊息中附加情境資料，例如平台情境（主機名稱、容器名稱）、執行階段情境（類別名稱、檔案名稱）。

關於應記錄哪些事件及可能的資料格式的完整概觀，請參閱 [OWASP Logging Cheat Sheet](Logging_Cheat_Sheet.md#which-events-to-log) 與 [Application Logging Vocabulary Cheat Sheet](Logging_Vocabulary_Cheat_Sheet.md)

## 參考資料

- [NIST SP 800-204: Security Strategies for Microservices-Based Application Systems](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204.pdf)
- [NIST SP 800-204A: Building Secure Microservices-Based Applications Using Service-Mesh Architecture](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204A.pdf)
