# 身分傳遞模式 Cheat Sheet

## 簡介

身分傳遞（Identity propagation）是在服務之間攜帶已驗證的使用者情境。請選擇每個接收者都能驗證、且能限制憑證使用範圍的表示方式；[OAuth 安全指引](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.3)建議將存取權杖限制在其預期的資源與動作。如何驗證原始請求請參考[驗證模式](Authentication_Patterns_Cheat_Sheet.md)，如何執行存取決策請參考[授權模式](Authorization_Patterns_Cheat_Sheet.md)。

## 在每個邊界進行驗證

請將呼叫端服務的身分與其代為行動的使用者區分開來。使用 [微服務安全](Microservices_Security_Cheat_Sheet.md#service-to-service-authentication)中的控制措施來驗證服務之間的連線；僅持有使用者情境並不能證明呼叫者的服務身分。

- 只接受來自已設定、且被授權做出這些斷言之簽發者的身分斷言。對於 JSON Web Token（JWT），應依照適用的權杖規範（profile）驗證簽章、允許的演算法、簽發者、受眾、權杖類型與有效期間。[RFC 8725](https://www.rfc-editor.org/rfc/rfc8725#section-3) 說明了為何只驗證簽章並不足夠。
- 對於不透明（opaque）的存取權杖，請使用簽發者支援的驗證機制。權杖的表示方式並不能決定它是否允許存取某項特定操作。
- 不要把 [OpenID Connect ID 權杖](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation)當作 API 存取權杖。轉送憑證也無法保留[在 TLS 連線上持有私鑰的證明](https://www.rfc-editor.org/info/rfc8705/)。請保留各協定的驗證與證明要求。
- 拒絕缺少或無效的情境。每個接收的服務仍必須對所請求的動作與資源進行授權。有效的簽章只能確立斷言的簽發者與完整性，並不代表允許每一個請求。

下方的圖表說明身分資料的流向。其中的驗證步驟包含上述檢查；標示為「Verifier」的元件不一定是獨立的線上服務。

## 傳遞模式

### 外部身分傳遞

邊緣（edge）將外部存取權杖傳給屬於預期接收者的服務。每個接收者在使用前都要先驗證。

![External identity propagation](../assets/External_Identity_Propagation.png)

當各服務共用權杖的驗證規範，且該權杖就是為這些服務而簽發時，這種做法是合理的。不要只為了讓轉送可行就放寬權杖的受眾。[受眾限制](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.10.2)可降低權杖外洩的影響；將持有者（bearer）權杖轉送給更多服務，會增加其可能外洩的地方。轉送並不必然與零信任（Zero Trust）相抵觸，但對於接受同一憑證的接收者之間，它並不提供隔離。

### 簡單的服務層級身分轉送

服務擷取使用者屬性，並轉送由它自己簽章的 JSON 物件、標頭或斷言。

![Simple service-level identity forwarding](../assets/Simple_Service_Level_Identity_Forwarding.png)

避免讓任意的應用程式服務成為身分簽發者。已驗證的通道，或轉送服務所做的簽章，可以識別傳送者並保護傳輸中的完整性；但兩者都不能證明傳送者有資格斷言某位使用者的身分或權限。每個被信任可提供這些屬性的服務，都可能錯誤陳述它們。若使用受信任的代理標頭，請移除用戶端自行提供的副本、驗證代理伺服器，並防止請求繞過它。當情境需要跨越多個服務邊界時，建議使用來自指定簽發者的斷言。

### 權杖交換

服務將收到的權杖出示給安全權杖服務（Security Token Service，STS），並請求一個給下游接收者的權杖。[RFC 8693](https://www.rfc-editor.org/rfc/rfc8693#section-2) 定義了這種交換，包括主體（subject）與行動者（actor）權杖、請求的受眾與範圍（scope）。需向 STS 驗證請求的服務。STS 必須授權該交換並限制所簽發的權限；請求範圍更窄的權杖並不能取代簽發端的強制執行。

![Token exchange](../assets/Token_Exchange_Based_Identity_Issuance.png)

當下游呼叫需要不同的受眾或明確的委派時，請使用交換。若策略取決於此，請保留使用者與代為行動之服務之間的區別。交換會增加對簽發的依賴；請規劃 STS 中斷時的因應方式，但不得因此接受無效的憑證。RFC 8693 並未要求所有輸入憑證都必須是 OAuth 存取權杖，也未要求所有簽發的權杖都必須是簽章的 JWT。

### 與協定無關的身分傳遞

邊緣驗證外部憑證，並從受信任的簽發者取得正規化的內部斷言。內部服務驗證該斷言，而不必各自實作每一種外部驗證協定。

![Protocol-agnostic identity propagation](../assets/Protocol_Agnostic_Identity_Propagation.png)

當多種外部驗證機制必須餵給相同的內部服務時，建議採用這種做法。請將簽發權限與驗證權限分開，並限制斷言的接收者與有效期限。簽章保護的是完整性；它不會隱藏宣告（claims）、不能防止持有者權杖被重放，也無法彌補簽發者遭入侵的情況。

[Transaction Tokens 草案](https://datatracker.ietf.org/doc/html/draft-ietf-oauth-transaction-tokens-11#section-12.2)是一個正在發展的範例：入口或發起端的工作負載（workload）取得交易權杖（transaction token），而各工作負載通常在信任網域內原封不動地傳遞它。接收者驗證其簽章、信任網域受眾與到期時間，然後授權自己的操作。該草案也允許[由權杖服務進行受限的替換](https://datatracker.ietf.org/doc/html/draft-ietf-oauth-transaction-tokens-11#section-13.15)。其權杖不具備抗重放能力；這也不是在每個服務跳點都進行全新的、針對特定受眾的交換。

## 隱私與建議

只傳送接收者所需的身分屬性。適當時使用假名識別碼（pseudonymous identifiers），並保護傳輸中的權杖；[RFC 8693 的隱私考量](https://www.rfc-editor.org/rfc/rfc8693#section-6)說明了這些控制措施。將外部識別碼對應到內部識別碼，本身並不能防止關聯比對（correlation），而簽章也不提供機密性。請勿把內部斷言放進給用戶端的回應中，並在記錄身分事件時遵循 [Logging Cheat Sheet](Logging_Cheat_Sheet.md#data-to-exclude)。

請從每個預期接收者都能驗證的權杖開始。針對特定接收者的委派使用交換，或使用受信任的內部簽發者來正規化外部憑證。無論採用哪種模式，都要在每個接收的服務驗證情境，並在該處落實最小權限。

## 參考資料

- [RFC 9700: OAuth 2.0 Security Best Current Practice](https://www.rfc-editor.org/rfc/rfc9700.html)
- [RFC 8725: JSON Web Token Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725)
- [RFC 8693: OAuth 2.0 Token Exchange](https://www.rfc-editor.org/rfc/rfc8693)
