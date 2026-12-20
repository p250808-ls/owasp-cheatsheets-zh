# 授權迴歸測試 Cheat Sheet

## 簡介

授權（authorization）的實作很少是一成不變的。隨著應用程式演進，新的 API 端點會被加入、資料層會被重構、微服務會被拆分。初期的資安測試或許能在上線時驗證存取控制，但「Day 2」問題很快就會浮現：**工程團隊要如何確保新功能或結構變更，不會破壞既有的授權邏輯？**

[Broken Access Control (BAC)](https://owasp.org/Top10/A01_2021-Broken_Access_Control/) 在 OWASP Top Ten 2021 中名列第一大風險，而[不安全的直接物件參照（Insecure Direct Object Reference，IDOR）](https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/05-Authorization_Testing/04-Testing_for_Insecure_Direct_Object_References)則是其中最常被利用的子類別之一。本 Cheat Sheet 提供在軟體開發生命週期（SDLC）中實作自動化授權迴歸測試的可執行、架構層級的指引。透過從手動、單一時間點的滲透測試，轉向持續性、以開發者為中心的迴歸測試套件，工程團隊可以在 BAC、IDOR 與租戶隔離失效進入正式環境之前就抓到它們。

基本控制措施請參閱 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md)。

本 Cheat Sheet 涵蓋的主要主題包括：

- 設計自動化的授權測試矩陣。
- 水平、垂直與租戶隔離測試的常見迴歸測試模式。
- 使用 API 合約（contract）驗證授權綱要（schema）。
- 把授權測試整合進 CI/CD 管線。

## 授權測試矩陣設計

> **與 Authorization Testing Automation Cheat Sheet 的關係**
>
> [Authorization Testing Automation Cheat Sheet](Authorization_Testing_Automation_Cheat_Sheet.md) 提供了以 XML 驅動、針對 REST 服務建置並執行授權矩陣的基礎做法，包括完整的 Java/JUnit 整合測試框架。**本 Cheat Sheet 延伸了該基礎**，著重在*持續迴歸*的面向：如何以適合現代測試執行器的格式（YAML/JSON）設計矩陣、迴歸測試套件中應優先處理哪些特定的失效模式（IDOR、垂直提權、租戶邊界）、如何把測試與 OpenAPI 合約結合，以及如何在 CI/CD 中自動把關 pull request。如果你是第一次接觸授權測試矩陣，請先閱讀 [Authorization Testing Automation Cheat Sheet](Authorization_Testing_Automation_Cheat_Sheet.md)，再回到這裡了解與 SDLC 整合的指引。

持續授權測試的基礎，是一份能被自動化框架使用、結構化的規則對應表。與其撰寫零散、一次性的測試案例，不如設計一份中央矩陣。

### 定義存取政策模型

撰寫測試之前，先依照 [OWASP WSTG - Testing for Authorization](https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/05-Authorization_Testing/) 所述的 **Actor-Resource-Action（行為者—資源—動作）** 模式，明確定義應用程式的存取模型：

- **Actor（誰）：** 嘗試執行該操作的邏輯角色或特定使用者（例如 `Tenant_Admin`、`Standard_User`、`Anonymous_User`）。
- **Resource（什麼）：** 被存取的物件或資料（例如 `Invoice_123`、`/api/v2/users`、`System_Settings`）。
- **Action（如何）：** 所執行的操作（例如 `READ`、`CREATE`、`DELETE`、`EXECUTE`）。

### 機器可讀的規則

把這份矩陣存成機器可讀的格式（例如 JSON、YAML 或結構化的測試 fixture），而不是試算表。這讓測試框架能動態產生測試案例，隨著授權政策演進，減少手動維護的負擔。

```yaml
# Example Test Fixture Definition
policies:
  - resource: "/api/invoices/{id}"
    method: "GET"
    owner_role: "tenant_user"
    allowed_roles: ["tenant_admin", "system_auditor"]
    denied_roles: ["anonymous", "different_tenant_user"]
    expected_denial_code: 403
```

## 迴歸測試模式

自動化測試應該特別針對授權通常隨時間劣化的幾種方式。請在你的迴歸測試套件中實作以下測試模式。

### 水平提權（IDOR）驗證

[水平權限提升（Horizontal privilege escalation）](https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/05-Authorization_Testing/04-Testing_for_Insecure_Direct_Object_References)指的是使用者存取了另一位具有相同權限等級的使用者所擁有的資源。[OWASP IDOR Prevention Cheat Sheet](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md) 說明了根本原因：對物件識別碼缺少伺服器端的擁有者檢查。

- **模式：**「多使用者重放」（Multi-User Replay）。
- **實作方式：** 以使用者 A 身分驗證並建立資源 X，記下該資源的識別碼。再以使用者 B（相同角色、不同帳號）身分驗證，嘗試讀取、更新與刪除資源 X。
- **斷言：** 系統必須回傳 [`403 Forbidden`](https://www.rfc-editor.org/rfc/rfc9110#section-15.5.4) 或 `404 Not Found`（以避免洩漏資源是否存在的資訊），絕不能是 `200 OK`。

### 垂直提權驗證

垂直提權（Vertical escalation）指的是低權限使用者存取了保留給較高權限角色的功能。這直接對應到 [CWE-269: Improper Privilege Management](https://cwe.mitre.org/data/definitions/269.html)。

- **模式：**「角色降級檢查」（Role Demotion Check）。
- **實作方式：** 建立一組針對管理端點（例如 `/api/admin/users/delete`）的測試。遍歷所有非管理員角色（包括未驗證的使用者），嘗試執行這些端點。
- **斷言：** 確保端點明確拒絕這些請求。只靠隱藏 UI 並不足夠；[API 層必須強制執行檢查](https://owasp.org/www-project-proactive-controls/v3/en/c7-enforce-access-controls)，因為用戶端控制很容易被繞過。

### 租戶隔離失效

在多租戶 SaaS 應用程式中，邏輯變更（例如快取或查詢修改）可能無意間讓資料跨越租戶邊界洩漏，這種情境在 [Multi-Tenant Security Cheat Sheet](Multi_Tenant_Security_Cheat_Sheet.md) 中有說明。

- **模式：**「跨租戶邊界測試」（Cross-Tenant Boundary Test）。
- **實作方式：** 在測試環境中建立兩個不同的租戶（Tenant Alpha 與 Tenant Beta）。把資料寫入 Tenant Alpha。以 Tenant Beta 的使用者身分執行範圍廣泛的讀取查詢（例如 `GET /api/all-records`）。
- **斷言：** 斷言回應內容中完全不含屬於 Tenant Alpha 的任何紀錄。即使只洩漏一筆紀錄識別碼，也構成嚴重失敗。

## 以合約驅動的授權驗證

建置 API 時，授權綱要應該明確定義在 API 合約中。[OpenAPI Specification](https://spec.openapis.org/oas/v3.1.0#security-scheme-object) 提供 `securitySchemes` 與 `security` 欄位，可在全域與每個操作的層級正式宣告授權需求。

- **感知綱要的測試（Schema-Aware Testing）：** 使用 OpenAPI 定義找出已宣告的驗證機制與所需的範圍（scope），再依據應用程式的存取政策對它們進行測試。[Schemathesis 的 `ignored_auth` 檢查](https://schemathesis.readthedocs.io/en/stable/reference/checks/#ignored_auth)會探測缺少憑證與無效憑證的情況。另外要加入明確的測試，使用本身有效但缺少所需範圍的權杖；拒絕缺少憑證的請求，並不能證明範圍的強制執行運作正常。
- **中介層強制執行（Middleware Enforcement）：** 設定 API 閘道或網頁框架，自動強制執行 OpenAPI 合約中的安全定義。迴歸測試應驗證在重構之後，這個中介層沒有被繞過或停用。

## 自動化測試框架整合

授權測試必須與功能測試一起放在開發者的標準工具組中，並遵循 [OWASP SAMM: Security Testing](https://owaspsamm.org/model/verification/security-testing/) 的指引。

- **測試框架：** 使用標準測試執行器（例如 Python 的 [`pytest`](https://docs.pytest.org/)、JavaScript 的 [`Jest`](https://jestjs.io/)、Java 的 [`JUnit`](https://junit.org/junit5/)）來建置授權測試套件。這樣可以降低入門門檻，並確保測試與功能測試在同一條 CI 管線中執行。
- **產生式與自訂測試：** 使用以綱要驅動的測試來補充授權矩陣。針對過期權杖與缺少範圍的情況，建立明確的 fixture 與預期的拒絕回應，而不是假設 OpenAPI 合約會產生這些憑證。如果使用 Dredd，它的 [hooks](https://dredd.org/en/latest/hooks/) 可以讓你修改請求，並為這些情況設定自訂的預期結果。
- **工作階段切換（Session Switching）：** 設計測試套件時，要能快速且低成本地切換驗證情境（例如依 [RFC 6750](https://www.rfc-editor.org/rfc/rfc6750) 的定義，替換 `Authorization` 標頭中的 JWT），而不需要每個測試都跑完整的登入流程。

## CI/CD 把關與 SDLC 整合

授權迴歸測試套件的價值，只有在它能阻止有漏洞的程式碼被合併時才能實現。[OWASP CI/CD Security Cheat Sheet](CI_CD_Security_Cheat_Sheet.md) 說明了更廣泛的管線強化；以下建議則專注於授權把關。

- **阻擋 PR 建置：** 授權測試套件必須是 CI/CD 管線中的必要檢查（例如 [GitHub Actions](https://docs.github.com/en/actions)、GitLab CI）。如果授權測試失敗，Pull Request 就不能被合併。
- **專用測試套件：** 為授權測試加上獨特的標記或分組（例如 `@pytest.mark.authz`，或專用的 `authz-tests` npm 腳本）。這讓開發者能在本機開發時快速且獨立地執行它們。
- **在較低層級環境中監控：** 設定 CI 環境，在整合測試期間，對異常大量的 [`401 Unauthorized`](https://www.rfc-editor.org/rfc/rfc9110#section-15.5.2) 或 [`403 Forbidden`](https://www.rfc-editor.org/rfc/rfc9110#section-15.5.4) 回應發出警示，這可能表示開發者的功能變更與既有的安全控制產生了衝突。

## 參考資料

- [OWASP WSTG: Testing for Insecure Direct Object References](https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/05-Authorization_Testing/04-Testing_for_Insecure_Direct_Object_References)
- [OWASP SAMM: Security Testing](https://owaspsamm.org/model/verification/security-testing/)
- [OpenAPI 3.1.0: Security Scheme Object](https://spec.openapis.org/oas/v3.1.0#security-scheme-object)
