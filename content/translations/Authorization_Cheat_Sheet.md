# 授權（Authorization）Cheat Sheet

## 簡介

授權（authorization）可以定義為「驗證所請求的動作或服務是否已核准給特定實體的過程」（[NIST](https://csrc.nist.gov/glossary/term/authorization)）。授權有別於驗證（authentication），後者是驗證實體身分的過程。在設計與開發軟體解決方案時，務必記得這些區別。通過驗證的使用者（也許是透過提供使用者名稱與密碼）通常並未被授權存取系統在技術上可存取的每項資源或執行每個動作。例如，網頁應用程式可能同時有一般使用者與管理員，管理員可以執行一般使用者沒有權限執行的動作，即使兩者都已通過驗證。此外，存取資源並不一定都需要驗證；未驗證的使用者可能被授權存取某些公開資源，例如圖片或登入頁面，甚至整個網頁應用程式。

本 cheat sheet 的目標是協助開發人員實作穩健、符合應用程式業務情境、可維護且可擴充的授權邏輯。本 cheat sheet 提供的指引應適用於開發生命週期的所有階段，並具有足夠的彈性，以滿足各種不同開發環境的需求。

與授權邏輯有關的缺陷，是網頁應用程式值得關注的問題。存取控制失效（Broken Access Control）在 [OWASP 2021 年 Top 10](https://owasp.org/Top10/A01_2021-Broken_Access_Control/) 中被列為最令人擔憂的網頁安全弱點，並被 [MITRE 的 CWE 計畫](https://cwe.mitre.org/data/definitions/285.html)斷言為被利用的可能性「高」。此外，根據 [Veracode 的 State of Software 第 10 卷](https://www.veracode.com/sites/default/files/pdf/resources/sossreports/state-of-software-security-volume-10-veracode-report.pdf)，存取控制雖然是所檢視風險中最不普遍的之一，卻是 OWASP Top 10 風險中較常涉入攻擊與安全事件的項目之一。

利用授權缺陷所造成的潛在影響，無論在形式或嚴重程度上都高度不一。攻擊者可能得以讀取、建立、修改或刪除原本應受保護的資源（進而危及其機密性、完整性及／或可用性）；然而，這些行為的實際影響必然與受害資源的關鍵性與敏感度相關。因此，授權缺陷被成功利用所造成的商業成本，可能從非常低到極高。

完全未驗證的外部人員，與已驗證（但不一定被授權）的使用者，都可能利用授權弱點。雖然非惡意實體的誠實錯誤或疏忽，也可能導致授權被繞過，但存取控制威脅通常需要有惡意意圖才會完全實現。水平權限提升（horizontal privilege escalation，即能夠存取另一位使用者的資源）是已驗證使用者可能加以利用的一種特別常見的弱點。與授權控制有關的缺失，可能使惡意的內部人員與外部人員都能檢視、修改或刪除各種形式的敏感資源（資料庫紀錄、靜態檔案、個人可識別資訊（PII）等），或執行他們不應有權限執行的動作，例如建立新帳號或發起代價高昂的訂單。此外，如果與存取控制有關的日誌記錄沒有妥善設定，這類授權違規可能不會被發現，或至少無法歸因於特定的個人或團體。

## 建議

### 落實最小權限

作為一項安全概念，最小權限（Least Privileges）是指只授予使用者完成其工作所需最小權限的原則。雖然最常應用在系統管理上，這項原則與軟體開發人員同樣相關。最小權限必須同時從水平與垂直兩個方向落實。例如，即使會計與業務代表在組織階層中可能處於相同層級，兩者為了執行其工作仍需要存取不同的資源。會計很可能不該被授予存取客戶資料庫的權限，而業務代表也不應能存取薪資資料。同樣地，業務部門主管很可能需要比其下屬更高的存取權限。

在應用程式中未能落實最小權限，可能危及敏感資源的機密性。緩解策略主要在架構與設計階段實施（請參閱 [CWE-272](https://cwe.mitre.org/data/definitions/272.html)）；然而，這項原則必須貫穿整個軟體開發生命週期（SDLC）。

請考慮下列要點與最佳作法：

- 在設計階段，確保已定義信任邊界。列舉將存取系統的使用者類型、對外暴露的資源，以及可能對這些資源執行的操作（例如讀取、寫入、更新等）。針對每一種使用者類型與資源的組合，判斷使用者（依角色及／或其他屬性）必須能對該資源執行哪些操作（如果有的話）。對於 ABAC 系統，請確保考慮所有類別的屬性。例如，業務代表可能需要在上班時間從內部網路存取客戶資料庫，但不需要在半夜從家中存取。
- 建立測試，驗證設計階段所規劃的權限是否被正確落實。
- 應用程式部署後，定期檢視系統中的權限是否有「權限蔓延（privilege creep）」；也就是確保目前環境中使用者的權限不會超出設計階段所定義的權限（加減任何經正式核准的變更）。
- 請記住，授予使用者額外的權限，比收回他們先前擁有的權限容易得多。在 SDLC 早期仔細規劃並實施最小權限，有助於降低日後需要撤銷被認為過於寬鬆之權限的風險。

### 預設拒絕

即使沒有任何存取控制規則被明確比對到，當某個實體請求存取特定資源時，應用程式也不能保持中立。應用程式必須一律做出決定（無論是隱含或明確的），決定拒絕或允許所請求的存取。與存取控制有關的邏輯錯誤及其他錯誤可能發生，尤其是在存取需求複雜時；因此，不應完全仰賴明確定義的規則來比對所有可能的請求。基於安全考量，應將應用程式設定為預設拒絕存取。

請考慮下列要點與最佳作法：

- 無論在初期開發，或是每當應用程式開放新功能或資源時，都要採取「預設拒絕」的思維。應該要能明確說明為何授予特定使用者或群組某項特定權限，而不是假設存取是預設立場。
- 雖然有些框架或函式庫本身可能採用預設拒絕的策略，但應優先採用明確的設定，而不是依賴框架或函式庫的預設值。第三方程式碼的邏輯與預設值可能隨著時間演變，而開發人員可能並不完全知道或了解這些變更對特定專案的影響。
  
### 對每個請求都驗證權限

無論請求是由 AJAX 指令碼、伺服器端或任何其他來源發起，每個請求都應正確驗證權限。用來執行這類檢查的技術，應允許全域、涵蓋整個應用程式的設定，而不是必須個別套用到每個方法或類別。請記住，攻擊者只需要找到一個入口。即使只有一個存取控制檢查被「遺漏」，資源的機密性及／或完整性就可能受到危害。只對大多數請求正確驗證權限是不夠的。以下特定技術可協助開發人員執行這類一致的權限檢查：

- [Java/Jakarta EE Filters](https://jakarta.ee/specifications/platform/8/apidocs/javax/servlet/Filter.html)，包括 [Spring Security](https://docs.spring.io/spring-security/site/docs/5.4.0/reference/html5/#servlet-security-filters) 中的實作
- [Django 框架中的 Middleware](https://docs.djangoproject.com/en/4.0/ref/middleware/)
- [.NET Core Filters](https://docs.microsoft.com/en-us/aspnet/core/mvc/controllers/filters?view=aspnetcore-3.1#authorization-filters)
- [Laravel PHP 框架中的 Middleware](https://laravel.com/docs/8.x/middleware)

### 徹底檢視所選工具與技術的授權邏輯，必要時實作自訂邏輯

現今的開發人員可以取得大量的函式庫、平台與框架，讓他們不費太多力氣就能把穩健、複雜的邏輯整合到應用程式中。然而，這些框架與函式庫不應被視為解決所有開發問題的萬靈丹；開發人員有責任負責任且明智地使用它們。就適當的存取控制而言，選擇框架／函式庫時有兩個一般性的疑慮：開發人員的設定錯誤／缺乏設定，以及元件本身的弱點（有關這些主題的一般指引，請參閱 [A6](https://owasp.org/www-project-top-ten/OWASP_Top_Ten_2017/Top_10-2017_A6-Security_Misconfiguration) 與 [A9](https://owasp.org/www-project-top-ten/2017/A9_2017-Using_Components_with_Known_Vulnerabilities.html)）。

即使是在其他方面開發得很安全的應用程式中，第三方元件的弱點也可能讓攻擊者繞過正常的授權控制。這類疑慮不必然僅限於未經驗證或維護不佳的專案，即使是最穩健、最受歡迎的函式庫與框架也會受到影響。撰寫複雜且安全的軟體很困難。即使是最稱職的開發人員，在開發高品質的函式庫與框架時也會犯錯。請假設你納入應用程式的任何第三方元件*可能*存在或將會出現授權弱點。重要的考量包括：

- 建立、維護並遵循偵測與回應有弱點元件的流程。
- 將 [Dependency Check](https://owasp.org/www-project-dependency-check/) 等工具納入 SDLC，並考慮訂閱廠商、[NVD](https://nvd.nist.gov/vuln/data-feeds) 或其他相關來源的資料饋送。
- 實施縱深防禦。不要依賴任何單一框架、函式庫、技術或控制措施，作為強制執行適當存取控制的唯一手段。

設定錯誤（或完全沒有設定）是開發人員所依賴的元件可能導致授權失效的另一個主要領域。這些元件通常是設計為相對通用的工具，以吸引廣大的使用者。除了最簡單的使用情境外，這些框架與函式庫都必須經過客製化，或以額外的邏輯加以補充，才能滿足特定應用程式或環境的獨特需求。當涉及包括授權在內的安全需求時，這項考量尤其重要。針對授權值得注意的設定考量包括：

- 花時間徹底了解你用來建構授權邏輯的任何技術。分析該技術的功能時，要了解*元件所提供的授權邏輯可能不足以滿足你的應用程式的特定安全需求*。依賴預先建置的邏輯或許很方便，但這並不代表它足夠。要了解可能確實需要自訂的授權邏輯，才能滿足應用程式的安全需求。
- 不要讓任何函式庫、平台或框架的功能主導你的授權需求。相反地，應先決定授權需求，再根據這些需求分析第三方元件。
- 不要依賴預設設定。
- 測試設定。不要只是假設對第三方元件所做的任何設定，在你的特定環境中都會完全如預期運作。文件可能被誤解、含糊、過時，或就是不正確。

### 優先採用屬性式與關係式存取控制，而非 RBAC

在軟體工程中，廣泛使用兩種基本的存取控制形式：角色式存取控制（Role-Based Access Control，RBAC）與屬性式存取控制（Attribute-Based Access Control，ABAC）。還有第三種較新、也越來越受歡迎的模型：關係式存取控制（Relationship-Based Access Control，ReBAC）。選擇哪種模型對整個 SDLC 有重大影響，應儘早決定。

- RBAC 是一種存取控制模型，根據指派給使用者的角色來授予或拒絕存取。權限並非直接指派給實體；而是將權限與角色關聯，實體則繼承指派給它的任何角色的權限。一般而言，角色與使用者之間的關係可以是多對多，角色本質上也可以有階層。

- ABAC 可定義為一種存取控制模型，其中「主體對物件執行操作的請求，是根據主體被指派的屬性、物件被指派的屬性、環境條件，以及以這些屬性與條件所指定的一組政策，來決定授予或拒絕」（[NIST SP 800-162](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-162.pdf)，第 7 頁）。如 NIST SP 800-162 所定義，屬性只是可以用名稱－值對表示並指派給主體、物件或環境的特性。職務角色、一天中的時間、專案名稱、MAC 位址與建立日期，只是眾多可能屬性中的一小部分，突顯了 ABAC 實作的彈性。

- ReBAC 是一種根據資源之間的關係來授予存取權的存取控制模型。例如，只允許建立貼文的使用者編輯該貼文。這在社群網路應用程式（如 Twitter 或 Facebook）中特別必要，因為使用者希望將其資料（推文或貼文）的存取限制給他們選擇的人（朋友、家人、追蹤者）。

雖然 RBAC 有悠久的歷史，至今仍受軟體開發人員歡迎，但在應用程式開發中，通常應優先採用 ABAC 與 ReBAC。它們相較於 RBAC 的優點包括：

- **支援細緻、複雜的布林邏輯**。在 RBAC 中，存取決策是依據角色的有無來做出；也就是說，所考慮請求實體的主要特徵是指派給它的角色。這種過於簡化的邏輯，在支援物件層級或水平的存取控制決策，以及需要多重因素的決策時表現不佳。

    - ABAC 大幅擴增了可考慮之特徵的數量與類型。在 ABAC 中，「角色」或職務功能當然可以是指派給主體的屬性之一，但不必單獨考慮（如果該特徵與所請求的特定存取無關，甚至完全不必考慮）。此外，ABAC 可以納入環境與其他動態屬性，例如一天中的時間、所使用的裝置類型與地理位置。在正常上班時間之外，或使用者最近未完成必修訓練時，拒絕存取敏感資源，只是 ABAC 能夠滿足 RBAC 難以滿足之存取控制需求的幾個例子。因此，在落實最小權限原則方面，ABAC 比 RBAC 更有效。
    - ReBAC 因為支援在直接的物件與直接的使用者之間指派關係（而不只是角色），所以允許細緻的權限。有些系統也支援 AND 與 NOT 等代數運算子，以表達像「如果此使用者與該物件有關係 X 但沒有關係 Y，則授予存取」這類政策。

- **穩健性**。在大型專案中，或有大量角色存在時，很容易遺漏或不當執行角色檢查（[OWASP C7: Enforce Access Controls](https://owasp.org/www-project-proactive-controls/v3/en/c7-enforce-access-controls)）。這可能導致存取過多或過少。在沒有角色階層、必須串接多個角色檢查才能達到預期效果的 RBAC 實作中尤其如此（即 `if(user.hasAnyRole("SUPERUSER", "ADMIN", "ACCT_MANAGER"))`）。
- **速度**。在 RBAC 中，當系統定義過多角色時，可能發生「角色爆炸（role explosion）」。如果使用者透過 HTTP 標頭等有大小限制的方式傳送其憑證與角色，可能沒有足夠的空間容納使用者的所有角色。此問題一個可行的變通方式是只傳送使用者 ID，再由應用程式取得使用者的角色，但這會增加每個請求的延遲。
- **支援多租戶與跨組織請求**。RBAC 不太適合不同組織或客戶需要存取同一組受保護資源的使用情境。以 RBAC 滿足這類需求，需要非常繁瑣的方法，例如在多租戶環境中為每個客戶設定規則集，或要求為跨組織請求預先佈建身分（[OWASP C7](https://owasp.org/www-project-proactive-controls/v3/en/c7-enforce-access-controls)；[NIST SP 800-162](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-162.pdf)）。相較之下，只要屬性定義一致，ABAC 實作就允許存取控制決策「在相同或分開的基礎設施中執行與管理，同時維持適當的安全等級」（[NIST SP 800-162](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-162.pdf)，第 6 頁）。
- **易於管理**。雖然 RBAC 的初始設定通常比 ABAC 簡單，但隨著系統規模與複雜度增長，這種短期優勢很快就會消失。一開始，對某些應用程式而言，使用者與管理員等幾個簡單的角色可能就足夠，但在正式環境的應用程式中，這很難長期成立。隨著角色越來越多，測試與稽核（這兩者是建立對程式碼與邏輯信任的關鍵流程）都會變得更加困難（[OWASP C7](https://owasp.org/www-project-proactive-controls/v3/en/c7-enforce-access-controls)）。相較之下，ABAC 與 ReBAC 的表達能力要強得多，納入更能反映真實世界考量的屬性與布林邏輯，在存取控制需求變更時更容易更新，並鼓勵將政策管理與執行及身分佈建分離（[NIST SP 800-162](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-162.pdf)；另請參閱 [XACML-V3.0](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html)，這是突顯這些優點的標準）

### 確保查詢用 ID 即使被猜到也無法存取，或無法被竄改

應用程式經常會暴露用來定位與參照物件的內部物件識別碼（例如帳號號碼或資料庫中的主鍵）。此 ID 可能以查詢參數、路徑變數、「隱藏」表單欄位或其他方式暴露。例如：

```https://mybank.com/accountTransactions?acct_id=901```

根據這個 URL，我們可以合理地假設應用程式會回傳一份交易清單，而且回傳的交易會限定在某個特定帳號，也就是 `acct_id` 參數所指的帳號。但如果使用者把 `acct_id` 的值改成另一個值，例如 `523`，會發生什麼事？即使該帳號不屬於他，使用者是否能檢視與另一個帳號相關的交易？如果不能，失敗只是因為帳號「523」不存在／找不到，還是因為存取控制檢查未通過？這個例子或許過度簡化，但它說明了應用程式開發中非常常見的資安缺陷——[CWE 639：透過使用者可控制的金鑰繞過授權（Authorization Bypass Through User-Controlled Key）](https://cwe.mitre.org/data/definitions/639.html)。一旦被利用，這個弱點可能導致授權繞過、水平權限提升，以及較少見的垂直權限提升（請參閱 [CWE-639](https://cwe.mitre.org/data/definitions/639.html)）。這類漏洞也是不安全的直接物件參照（Insecure Direct Object Reference，IDOR）的一種形式。以下段落將說明這個弱點及可能的緩解方式。

在上面的例子中，查詢用 ID 不僅暴露給使用者而且容易被竄改，看起來還是相當可預測的值，甚至可能是依序遞增的。雖然可以用各種技術來遮蔽或隨機化這些 ID，使其難以猜測，但這種做法通常本身並不足夠。使用者不應該只因為能猜到並在查詢參數或其他地方操縱物件的識別碼，就能存取他沒有權限的資源。與其仰賴某種「以隱匿求安全」的做法，重點應該放在控制對底層物件和／或識別碼本身的存取。針對這個弱點，建議的緩解措施包括：

- 盡可能避免把識別碼暴露給使用者。例如，某些物件（如帳號詳細資料）應該可以僅根據目前已驗證使用者的身分與屬性來取得（例如透過安全實作的 JSON Web Token（JWT）或伺服器端 session 中所含的資訊）。
- 使用 [OWASP ESAPI](https://owasp.org/www-project-enterprise-security-api/) 等工具，實作針對使用者／工作階段的間接參照（請參閱 [OWASP Top 10:2025 A01 失效的存取控制（Broken Access Control）](https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/)與 [Insecure Direct Object Reference Prevention Cheat Sheet](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)）。
- 對*每一個*請求，針對所存取的*特定*物件或功能執行存取控制檢查。使用者能存取某個類型的某個物件，並不代表他應該能存取該類型的每一個物件。

### 對靜態資源強制執行授權檢查

保護靜態資源的重要性常被忽視，或至少被其他資安考量所掩蓋。雖然資料庫與類似的資料儲存體的安全，理所當然地受到重視資安的團隊相當的關注，但靜態資源同樣必須受到適當的保護。未受保護的靜態資源對各種形式的網站與網頁應用程式固然都是問題，但近年來，雲端儲存服務（例如 Amazon S3 Bucket）中保護不當的資源已特別引人注目。保護靜態資源時，請考慮以下幾點：

- 確保靜態資源被納入存取控制政策。靜態資源所需的保護類型必然高度取決於情境。有些靜態資源公開存取完全可以接受，而其他資源則應該只在具備一組高度嚴格的使用者與環境屬性時才能存取。因此，了解所考量之特定資源所暴露的資料類型至關重要。請考慮是否應建立正式的資料分類（Data Classification）機制，並將其納入應用程式的存取控制邏輯（資料分類的概述請見[這裡](https://resources.infosecinstitute.com/information-and-asset-classification/)）。
- 確保用來儲存靜態資源的任何雲端服務，都使用供應商提供的設定選項與工具來保護。請檢閱雲端供應商的文件（具體實作細節請參閱 [AWS](https://aws.amazon.com/premiumsupport/knowledge-center/secure-s3-resources/)、[Google Cloud](https://cloud.google.com/storage/docs/best-practices#security) 與 [Azure](https://docs.microsoft.com/en-us/azure/storage/blobs/security-recommendations) 的指引）。
- 可能的話，使用與保護其他應用程式資源及功能相同的存取控制邏輯與機制，來保護靜態資源。

### 確認授權檢查是在正確的位置執行

開發人員絕不可依賴用戶端的存取控制檢查。這類檢查或許可以用來改善使用者體驗，但絕不應成為允許或拒絕存取資源的決定性因素；用戶端邏輯通常很容易被繞過。存取控制檢查必須在伺服器端、閘道（gateway），或使用無伺服器函式（serverless functions）來執行（請參閱 [OWASP ASVS 4.0.3，V1.4.1 與 V4.1.1](https://raw.githubusercontent.com/OWASP/ASVS/v4.0.3/4.0/OWASP%20Application%20Security%20Verification%20Standard%204.0.3-en.pdf)）。

### 授權檢查失敗時安全地結束

在受保護的應用程式中，存取控制檢查失敗是正常現象；因此，開發人員必須針對這類失敗做好規劃，並以安全的方式處理。對這類失敗處理不當，可能使應用程式處於不可預測的狀態（[CWE-280：權限或特權不足的處理不當（Improper Handling of Insufficient Permissions or Privileges）](https://cwe.mitre.org/data/definitions/280.html)）。具體建議包括：

- 確保所有例外與失敗的存取控制檢查都被處理，無論它們看起來多麼不可能發生（[OWASP Top Ten Proactive Controls C10：處理所有錯誤與例外](https://owasp.org/www-project-proactive-controls/v3/en/c10-errors-exceptions)）。這不代表應用程式應該總是試圖「修正」失敗的檢查；通常只需要一則簡單的訊息或 HTTP 狀態碼即可。
- 將處理失敗存取控制檢查的邏輯集中管理。
- 驗證例外與授權失敗的處理方式。確保這類失敗無論多麼不可能發生，都不會使軟體進入可能導致授權繞過的不穩定狀態。
- 確保敏感資訊（例如系統日誌或除錯輸出）不會暴露在錯誤訊息中。設定不當的錯誤訊息會擴大應用程式的攻擊面。（[CWE-209：產生含有敏感資訊的錯誤訊息（Generation of Error Message Containing Sensitive Information）](https://cwe.mitre.org/data/definitions/209.html)）

### 實作適當的日誌記錄

日誌記錄是應用程式安全中最重要的偵測型控制措施之一；日誌與監控不足，被 [OWASP Top Ten 2021](https://owasp.org/Top10/A09_2021-Security_Logging_and_Monitoring_Failures/) 列為最關鍵的資安風險之一。適當的日誌不僅能偵測惡意活動，也是事後調查中非常寶貴的資源，可用來排解存取控制及其他資安相關問題，並有助於資安稽核。雖然在最初的設計與需求階段很容易被忽略，但日誌記錄是整體應用程式安全的重要組成部分，必須納入 SDLC（軟體開發生命週期）的所有階段。日誌記錄的建議包括：

- 使用一致且定義明確、易於剖析以供分析的格式記錄日誌。根據 [OWASP Top Ten Proactive Controls C9](https://owasp.org/www-project-proactive-controls/v3/en/c9-security-logging)，[Apache Logging Services](https://logging.apache.org/) 是提供多種語言與平台支援的專案之一。
- 謹慎決定要記錄的資訊量。這應依特定的應用程式環境與需求而定。記錄過多與過少都可能被視為安全弱點（請參閱 [CWE-778](https://cwe.mitre.org/data/definitions/778.html) 與 [CWE-779](https://cwe.mitre.org/data/definitions/779.html)）。記錄過少可能導致惡意活動未被發現，並大幅降低事後分析的效果。記錄過多不僅可能耗用資源並導致過多的誤報，還可能使敏感資料被不必要地記錄下來。
- 確保各系統之間的時鐘與時區同步。在事件應變期間與事後，要拼湊出攻擊的先後順序，準確性至關重要。
- 考慮將應用程式日誌整合到集中式日誌伺服器或 SIEM。

### 為授權邏輯建立單元測試與整合測試案例

單元測試與整合測試，對於驗證應用程式在各次變更中都能如預期且一致地運作至關重要。存取控制邏輯中的缺陷可能很細微，尤其是在需求複雜時；然而，存取控制中即使只是一個小小的邏輯或設定錯誤，都可能造成嚴重後果。雖然這不能取代專門的資安測試或滲透測試（關於存取控制相關主題的絕佳指南，請參閱 [OWASP WSTG 4.5](https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/05-Authorization_Testing/README)），但對存取控制邏輯進行自動化的單元與整合測試，有助於減少進入正式環境的安全缺陷數量。這些測試擅長抓出資安問題中的「唾手可得的目標（low-hanging fruit）」，但無法抓出較精密的攻擊向量（[OWASP SAMM：安全測試](https://owaspsamm.org/model/verification/security-testing/)）。

單元測試與整合測試應該盡量涵蓋本文件所探討的許多概念。例如：是否預設拒絕存取？即使在異常情況下，應用程式在存取控制檢查失敗時是否能安全地終止？ABAC 政策是否被正確執行？雖然簡單的單元與整合測試永遠無法取代熟練駭客所做的手動測試，但它們是以遠低於手動測試的資源、快速偵測並修正資安問題的重要工具。

## 參考資料

- [NIST SP 800-162：屬性式存取控制（ABAC）定義與考量指南](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-162.pdf)
- [OWASP Proactive Controls 2018：強制執行存取控制](https://top10proactive.owasp.org/archive/2018/c7-enforce-access-controls/)
- [Ferraiolo 與 Kuhn：角色式存取控制（Role-Based Access Controls，1992）](https://csrc.nist.gov/files/pubs/conference/1992/10/13/rolebased-access-controls/final/docs/ferraiolo-kuhn-92.pdf)
