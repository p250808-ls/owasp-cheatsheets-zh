# Secure Application Development Cheat Sheet

## 簡介

本 cheat sheet 協助開發人員找出適用於其應用程式架構的安全疑慮，並在 OWASP Cheat Sheets 中找到可付諸實行的指引。

現代應用程式開發需要在整個軟體開發生命週期中融入安全性。[OWASP Top 10:2025](https://owasp.org/Top10/2025/) 是一份重要的認知文件，列出最關鍵的應用程式安全風險；而 [NIST Secure Software Development Framework (SSDF)](https://csrc.nist.gov/pubs/sp/800/218/final) 等框架則概述了安全開發的作法。以下每一節都針對一個核心架構領域，說明該領域何時以及為何重要，簡要對應到相關的 [OWASP Top 10:2025](https://owasp.org/Top10/2025/) 類別，並指向相關的專門 cheat sheet。

## 1. 身分、驗證與存取控制

身分、驗證與存取控制確立了是誰在與應用程式互動（無論是人類使用者或自動化服務），並強制規範該主體可以執行哪些動作。**驗證（Authentication）**透過驗證憑證、驗證器或密碼學斷言來確認實體是誰。**授權（Authorization）**則決定已通過驗證的身分可以存取或執行什麼。兩種控制都是必要的，因為光是驗證身分，並不代表有權執行任何特定操作。控制不足會讓攻擊者得以冒充合法實體、劫持有效的工作階段、繞過租戶（tenant）邊界，或執行未經授權的動作。

**OWASP Top 10 對應：**

- [A01:2025 – Broken Access Control](https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/)
- [A07:2025 – Authentication Failures](https://owasp.org/Top10/2025/A07_2025-Authentication_Failures/)

**相關的 OWASP Cheat Sheets：**

- **使用者驗證與憑證：**
    - [Authentication Cheat Sheet](Authentication_Cheat_Sheet.md)：一般驗證控制、密碼政策與憑證驗證。
    - [Password Storage Cheat Sheet](Password_Storage_Cheat_Sheet.md)：具工作因子（work-factor）的密碼雜湊演算法（Argon2id、bcrypt、scrypt）與儲存衛生。
    - [Multifactor Authentication Cheat Sheet](Multifactor_Authentication_Cheat_Sheet.md)：多因素驗證（MFA）設計與因子驗證。
    - [Passkey Security Cheat Sheet](Passkey_Security_Cheat_Sheet.md)：使用 WebAuthn 與 FIDO2 的抗釣魚無密碼驗證。
    - [Forgot Password Cheat Sheet](Forgot_Password_Cheat_Sheet.md)：安全的帳號復原與憑證重設流程。
- **工作階段管理：**
    - [Session Management Cheat Sheet](Session_Management_Cheat_Sheet.md)：工作階段生命週期、cookie 安全屬性、逾時與終止。
    - [JSON Web Token Cheat Sheet](JSON_Web_Token_Cheat_Sheet.md)：以權杖為基礎之工作階段的密碼學驗證與宣告（claims）處理。
- **授權與存取控制：**
    - [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md)：最小權限原則、預設拒絕的授權，以及存取強制執行。
    - [Transaction Authorization Cheat Sheet](Transaction_Authorization_Cheat_Sheet.md)：針對高影響操作的情境式升級授權與重新驗證。
- **服務身分與信任邊界：**
    - [Workload Identity Federation Cheat Sheet](Workload_Identity_Federation_Cheat_Sheet.md)：不使用長期靜態憑證的機器身分聯合。
    - [Identity Propagation Patterns Cheat Sheet](Identity_Propagation_Patterns_Cheat_Sheet.md)：在微服務之間傳遞經驗證的使用者情境與呼叫服務的身分。

## 2. 輸入處理與注入防範

輸入處理與注入防禦規範應用程式如何接收、檢查、處理及顯示來自不受信任來源的資料。不受信任的輸入不僅限於使用者直接提交的內容；還包括來自外部服務、收到的電子郵件、第三方 API、webhook、上傳檔案、資料庫饋送與訊息佇列的資料。當應用程式在處理不受信任的資料時沒有進行驗證、參數化或依情境編碼，攻擊者就可能操縱查詢直譯器、執行未經授權的命令，或在用戶端環境中執行惡意指令碼。

**OWASP Top 10 對應：**

- [A05:2025 – Injection](https://owasp.org/Top10/2025/A05_2025-Injection/)

**相關的 OWASP Cheat Sheets：**

- **輸入驗證：**
    - [Input Validation Cheat Sheet](Input_Validation_Cheat_Sheet.md)：允許清單驗證策略、語法檢查與語意驗證。
- **查詢參數化與資料庫注入：**
    - [Query Parameterization Cheat Sheet](Query_Parameterization_Cheat_Sheet.md)：使用預備陳述式與參數化，將 SQL 程式碼與不受信任的資料分開。
    - [SQL Injection Prevention Cheat Sheet](SQL_Injection_Prevention_Cheat_Sheet.md)：針對各種關聯式資料庫介面的 SQL 注入縱深防禦。
- **輸出編碼與跨站腳本攻擊（XSS）：**
    - [Cross Site Scripting Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)：依情境進行輸出編碼，以防止反射型與儲存型 XSS。
    - [DOM based XSS Prevention Cheat Sheet](DOM_based_XSS_Prevention_Cheat_Sheet.md)：安全的用戶端 JavaScript 執行、sink 防禦與 DOM 操作。
- **檔案、酬載與系統命令：**
    - [File Upload Cheat Sheet](File_Upload_Cheat_Sheet.md)：檔案類型驗證、儲存隔離與上傳檔案的安全處理。
    - [XML External Entity Prevention Cheat Sheet](XML_External_Entity_Prevention_Cheat_Sheet.md)：停用 XML 剖析器中的外部實體解析與 DTD 處理。
    - [OS Command Injection Defense Cheat Sheet](OS_Command_Injection_Defense_Cheat_Sheet.md)：安全的引數處理，並避免直接執行 shell。
    - [Deserialization Cheat Sheet](Deserialization_Cheat_Sheet.md)：安全的物件序列化，並防止反序列化期間執行任意程式碼。
    - [Webhook Security Cheat Sheet](Webhook_Security_Cheat_Sheet.md)：驗證傳入 webhook 的真實性與酬載完整性。

## 3. 密碼學與敏感資料保護

密碼學與敏感資料保護，是在不同的運作狀態下維護資訊的機密性與完整性：

- **傳輸中的保護**：保護在網路上流動的資料，防止竊聽與竄改。現代的[傳輸層安全性（TLS）](Transport_Layer_Security_Cheat_Sheet.md)是所有網路通訊的基本要求，包括一般應用程式流量與內部服務呼叫，無論其中是否含有傳統上被視為敏感的資料。
- **靜態資料的保護**：使用穩健的加密演算法與安全的金鑰處理，保護永久儲存在資料庫、物件儲存、檔案與備份中的資訊，詳見 [Cryptographic Storage Cheat Sheet](Cryptographic_Storage_Cheat_Sheet.md)。
- **端對端保護**：保護資料從原始端點到最終目的地的過程，使中間系統、服務供應商或基礎設施營運者無法取得明文。當中間的傳輸節點無法完全信任時，這項控制就是必要的。

這些控制各有不同用途，不能互相取代；TLS 保護的是在網路上傳輸的資料，但無法保護已儲存的紀錄，也無法防範不受信任的中介者。請優先在所有通訊邊界建立 TLS，對敏感資產與備份套用靜態加密，並在架構要求中介者不得讀取明文時，搭配完善的[金鑰管理](Key_Management_Cheat_Sheet.md)來實作端對端加密。

**OWASP Top 10 對應：**

- [A04:2025 – Cryptographic Failures](https://owasp.org/Top10/2025/A04_2025-Cryptographic_Failures/)

**相關的 OWASP Cheat Sheets：**

- **傳輸層安全性：**
    - [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)：現代 TLS 協定設定、憑證驗證與安全通道建立。
    - [HTTP Strict Transport Security Cheat Sheet](HTTP_Strict_Transport_Security_Cheat_Sheet.md)：強制使用加密的 HTTPS 連線，並防止降級攻擊。
    - [Pinning Cheat Sheet](Pinning_Cheat_Sheet.md)：針對原生應用程式與受控端點的憑證與公鑰固定（pinning）。
- **靜態資料與隱私：**
    - [Cryptographic Storage Cheat Sheet](Cryptographic_Storage_Cheat_Sheet.md)：為靜態資料選擇經過審查的演算法、加密模式與初始向量。
    - [User Privacy Protection Cheat Sheet](User_Privacy_Protection_Cheat_Sheet.md)：個人資料在整個生命週期中的資料最小化與隱私控制。
- **機密與金鑰管理：**
    - [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)：保護應用程式憑證、API 金鑰、保險庫（vault）整合與輪替作法。
    - [Key Management Cheat Sheet](Key_Management_Cheat_Sheet.md)：密碼學金鑰的生命週期管理，包括產生、儲存、輪替與銷毀。

## 4. 應用程式架構與通訊邊界

應用程式架構與通訊邊界定義了服務之間如何互動、信任如何劃分，以及如何處理非預期的狀況。每當應用程式對外提供 API、跨越網路邊界通訊、與第三方系統整合，或在反向代理後方運作時，這些控制就很重要。若缺乏安全的架構預設值與明確的邊界防禦，應用程式容易遭受請求偽造、內部拓樸被意外暴露，以及透過診斷訊息洩漏資訊。

**OWASP Top 10 對應：**

- [A01:2025 – Broken Access Control](https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/)
- [A02:2025 – Security Misconfiguration](https://owasp.org/Top10/2025/A02_2025-Security_Misconfiguration/)
- [A06:2025 – Insecure Design](https://owasp.org/Top10/2025/A06_2025-Insecure_Design/)
- [A10:2025 – Mishandling of Exceptional Conditions](https://owasp.org/Top10/2025/A10_2025-Mishandling_of_Exceptional_Conditions/)

**相關的 OWASP Cheat Sheets：**

- **對外請求保護：**
    - [Server Side Request Forgery Prevention Cheat Sheet](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)：驗證目的地主機並控制網路出口，以防範 SSRF。
- **API 與服務架構：**
    - [REST Security Cheat Sheet](REST_Security_Cheat_Sheet.md)：REST API 的端點授權、HTTP 方法限制與輸入約束。
    - [GraphQL Cheat Sheet](GraphQL_Cheat_Sheet.md)：保護 GraphQL API 免於查詢深度攻擊、內省（introspection）暴露與批次濫用。
    - [Microservices Security Cheat Sheet](Microservices_Security_Cheat_Sheet.md)：安全邊界的強制執行與服務對服務的信任模型。
    - [Zero Trust Architecture Cheat Sheet](Zero_Trust_Architecture_Cheat_Sheet.md)：微分段（microsegmentation）、最小權限與持續的明確驗證。
- **安全預設值、瀏覽器防禦與錯誤處理：**
    - [HTTP Headers Cheat Sheet](HTTP_Headers_Cheat_Sheet.md)：透過防禦性的 HTTP 回應標頭強化瀏覽器用戶端。
    - [Content Security Policy Cheat Sheet](Content_Security_Policy_Cheat_Sheet.md)：限制指令碼來源、資源載入與框架祖先。
    - [Cross-Site Request Forgery Prevention Cheat Sheet](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)：以防 CSRF 權杖與 SameSite cookie 作為縱深防禦，減緩跨站請求偽造。
    - [Error Handling Cheat Sheet](Error_Handling_Cheat_Sheet.md)：故障安全（fail-safe）的錯誤處理，並防止在堆疊追蹤（stack trace）中洩漏敏感資訊。

## 5. 相依套件、部署與安全營運

相依套件、部署與安全營運，在整個建置管線、執行環境與正式環境生命週期中保護軟體。組織必須維護並及時更新第三方相依套件、作業系統、中介軟體與執行階段環境，以免已知弱點不斷累積。安全營運需要主動追蹤弱點公告，並及時修補受影響的元件，詳見 [Vulnerable Dependency Management Cheat Sheet](Vulnerable_Dependency_Management_Cheat_Sheet.md) 與 [Software Supply Chain Security Cheat Sheet](Software_Supply_Chain_Security_Cheat_Sheet.md)。修補管理不足、不安全的管線觸發條件、設定錯誤的容器主機，或未受監控的日誌，都會使應用程式容易遭受供應鏈入侵與未被察覺的入侵行為。

**OWASP Top 10 對應：**

- [A03:2025 – Software Supply Chain Failures](https://owasp.org/Top10/2025/A03_2025-Software_Supply_Chain_Failures/)
- [A08:2025 – Software or Data Integrity Failures](https://owasp.org/Top10/2025/A08_2025-Software_or_Data_Integrity_Failures/)
- [A09:2025 – Security Logging and Alerting Failures](https://owasp.org/Top10/2025/A09_2025-Security_Logging_and_Alerting_Failures/)

**相關的 OWASP Cheat Sheets：**

- **相依套件與供應鏈安全：**
    - [Software Supply Chain Security Cheat Sheet](Software_Supply_Chain_Security_Cheat_Sheet.md)：驗證成品來源（provenance）、相依套件完整性與建置環境安全。
    - [Vulnerable Dependency Management Cheat Sheet](Vulnerable_Dependency_Management_Cheat_Sheet.md)：識別、追蹤並修補第三方函式庫中的已知弱點。
    - [CI CD Security Cheat Sheet](CI_CD_Security_Cheat_Sheet.md)：強化持續整合與持續部署管線，防止遭竄改。
- **基礎設施與部署強化：**
    - [Docker Security Cheat Sheet](Docker_Security_Cheat_Sheet.md)：容器映像檔強化、無 root 執行與容器隔離。
    - [Kubernetes Security Cheat Sheet](Kubernetes_Security_Cheat_Sheet.md)：叢集強化、Pod 安全標準與網路政策。
    - [Infrastructure as Code Security Cheat Sheet](Infrastructure_as_Code_Security_Cheat_Sheet.md)：對基礎設施即程式碼（infrastructure-as-code）定義進行靜態分析與安全掃描。
- **日誌、監控與回應：**
    - [Logging Cheat Sheet](Logging_Cheat_Sheet.md)：記錄安全事件、淨化日誌資料，並保護日誌檔案的完整性。
    - [Vulnerability Disclosure Cheat Sheet](Vulnerability_Disclosure_Cheat_Sheet.md)：建立協調式弱點揭露計畫與 security.txt 聯絡窗口。

## 參考資料

- [OWASP Top 10:2025](https://owasp.org/Top10/2025/)
- [OWASP Application Security Verification Standard (ASVS)](https://owasp.org/www-project-application-security-verification-standard/)
- [NIST SP 800-218: Secure Software Development Framework (SSDF) Version 1.1](https://csrc.nist.gov/pubs/sp/800/218/final)
