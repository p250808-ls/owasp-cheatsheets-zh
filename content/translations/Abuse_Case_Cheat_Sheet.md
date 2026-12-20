# 濫用案例 Cheat Sheet（歷史文件）

## 封存聲明

審查者指出，濫用案例（abuse case）在實務上很少被使用。此外，這份資料是以「入門教學」的形式呈現，並不適合放在 Cheat Sheet 系列中。

## 簡介

當需求中提到應用程式的安全等級時，常會見到下列*說法*：

- _應用程式必須是安全的_。
- _應用程式必須防禦所有針對此類應用程式的攻擊_。
- _應用程式必須防禦 OWASP TOP 10 的攻擊_
- ...

這些安全需求過於籠統，因此對開發團隊毫無用處...

要建構安全的應用程式，從務實的角度來看，重要的是依據其業務與技術背景，找出應用程式必須防禦的攻擊。濫用案例曾是經常被推薦的_威脅建模_技術，而參閱[威脅建模](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html) Cheat Sheet 可能會有幫助。在實務上，濫用案例框架似乎過於笨重，且公開的範例與成功案例很少。

### 目標

本 Cheat Sheet 的目標，是說明什麼是**濫用案例**、濫用案例在考量應用程式安全時為何重要，最後提出一個務實的做法，用來建立濫用案例清單，並針對計畫作為應用程式一部分來實作的每個功能追蹤這些案例。無論所用的專案方法論為何（瀑布式或敏捷式），都可以使用本 Cheat Sheet 達成此目的。

**關於本 Cheat Sheet 的重要說明：**

```text
The main objective is to provide a pragmatic approach in order to allow a company or a project team
to start building and handling the list of abuse cases and then customize the elements
proposed to its context/culture in order to, finally, build its own method.

This cheat sheet can be seen as a getting-started tutorial.
```

### 脈絡與做法

#### 為何要明確找出攻擊

明確找出應用程式必須防禦的攻擊，對於在專案或衝刺（sprint）中進行下列步驟至關重要：

- 評估每個已識別攻擊的業務風險，以便依業務風險與專案／衝刺預算進行篩選。
- 推導出安全需求，並將其加入專案規格或衝刺的使用者故事（user story）與驗收條件中。
- 估算在初始專案／衝刺工作量中，為實作對策所需預留的額外負擔。
- 關於對策：讓專案團隊自行定義，並決定它們應放在哪個位置（網路、基礎架構、程式碼...）。

#### 濫用案例的概念

你可以用兩種方式思考**濫用案例**。第一種是發現攻擊（回答「可能出什麼問題」這個問題），第二種是協助以對開發人員較不具威嚇感的形式記錄這些攻擊（非正式地說，這包括威脅、問題與風險）。

**濫用案例**可以這樣定義：

```text
A way to use a feature that was not expected by the implementer,
allowing an attacker to influence the feature or outcome of use of
the feature based on the attacker action (or input).
```

Synopsis 對**濫用案例**的定義如下：

```text
Misuse and abuse cases describe how users misuse or exploit the weaknesses
of controls in software features to attack an application.

This can lead to tangible business impact when a direct attack against
business functionalities, which may bring in revenue or provide
positive user experience, are attacked.

Abuse cases can also be an effective way to drive security requirements
that lead to proper protection of these critical business use cases.
```

[Synopsis 來源](https://www.synopsys.com/blogs/software-security/abuse-cases-can-drive-security-requirements.html)

#### 如何定義濫用案例清單

有許多不同的方式可以為一個功能（在敏捷專案中可對應到一則使用者故事）定義濫用案例清單。

[威脅建模](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html)是一組用來預想可能出什麼問題，並確保我們對每個已識別的可能情境都採取行動的技術。把「我們要對此採取什麼行動」清單中的每一項，寫成一個濫用案例，可能有助於你的工程團隊消化其輸出。

[OWASP Open SAMM](https://owasp.org/www-project-samm/) 專案在成熟度等級 2 的安全實務「需求驅動測試」（_Requirements Driven Testing_）的_流程 B_（Stream B）中，提出下列做法：

```text
Misuse and abuse cases describe unintended and malicious use scenarios of the application, describing how an attacker could do this. Create misuse and abuse cases to misuse or exploit the weaknesses of controls in software features to attack an application. Use abuse-case models for an application to serve as fuel for identification of concrete security tests that directly or indirectly exploit the abuse scenarios.

Abuse of functionality, sometimes referred to as a “business logic attack”, depends on the design and implementation of application functions and features. An example is using a password reset flow to enumerate accounts. As part of business logic testing, identify the business rules that are important for the application and turn them into experiments to verify whether the application properly enforces the business rule. For example, on a stock trading application, is the attacker allowed to start a trade at the beginning of the day and lock in a price, hold the transaction open until the end of the day, then complete the sale if the stock price has risen or cancel if the price dropped?
```

Open SAMM 來源：[Verification Requirement Driven Testing Stream B](https://owaspsamm.org/model/verification/requirements-driven-testing/stream-b/)

建立清單的另一種方式如下（更偏向由下而上且以協作為導向）：

召開一場工作坊，成員包括具有下列背景的人員：

- **業務分析師**：是業務上的關鍵人員，將從業務角度描述每個功能。
- **風險分析師**：是公司的風險人員，將評估所提出攻擊的業務風險（視公司而定，有時由**業務分析師**擔任）。
- **滲透測試人員**：將扮演_攻擊者_，提出他們能對相關業務功能執行的攻擊。如果公司沒有具備此背景的人員，則可以請求外部專家的服務。如果可能，請納入 2 位背景不同的滲透測試人員，以增加能被識別與考量的可能攻擊數量。
- **專案的技術負責人**：是專案的技術人員，可就工作坊期間識別出的攻擊與對策進行技術交流。
- **品質保證分析師或功能測試人員**：這類人員可能很清楚應用程式／功能預期應如何運作（正向測試）、不應如何運作（負向測試），以及哪些情況會導致失敗（失敗案例）。

在這場工作坊期間（時間長短取決於功能清單的大小，但 4 小時是個不錯的起點），會處理專案或衝刺中包含的所有業務功能。工作坊的產出，將是針對所有業務功能的攻擊（濫用案例）清單。所有濫用案例都會有風險評級，以便進行篩選與排定優先順序。

考量**技術性**與**業務性**兩種濫用案例並加以標記很重要。

_範例：_

- 標記為技術性的濫用案例：在評論輸入欄位中加入跨站腳本（XSS）注入。
- 標記為業務性的濫用案例：能在下訂單之前任意修改線上商店中某商品的價格，使使用者以較低的金額購買想要的商品。

#### 何時定義濫用案例清單

在敏捷專案中，定義工作坊必須在把使用者故事納入衝刺的會議之後舉行。

在瀑布式專案中，定義工作坊必須在要實作的業務功能已被識別、且業務單位已知悉時舉行。

無論使用何種專案模式（敏捷或瀑布式），被選定要處理的濫用案例，都必須成為每個功能規格章節（瀑布式）或使用者故事驗收條件（敏捷式）中的安全需求，以便進行額外的成本／工作量評估，以及對策的識別與實作。

每個濫用案例都必須有唯一的識別碼，以便在整個專案／衝刺中追蹤（關於這點的細節會在提案章節中說明）。

唯一 ID 格式的範例可以是 **ABUSE_CASE_001**。

下圖概述了所涉及各個步驟的串接（由左至右）：

![Overview Schema](../assets/Abuse_Case_Cheat_Sheet_Overview.png)

### 提案

此提案將著重於前一節所述工作坊的產出。

#### 步驟 1：工作坊的準備

首先，即使看似顯而易見，關鍵業務人員也必須確保知道、理解並能夠說明工作坊期間將處理的業務功能。

其次，建立一個新的 Microsoft Excel 檔案（你也可以使用 Google Sheets 或任何類似軟體），包含下列工作表（或分頁）：

- **FEATURES**
    - 將包含一張表格，列出工作坊所規劃的業務功能清單。
- **ABUSE CASES**
    - 將包含一張表格，列出工作坊期間識別出的所有濫用案例。
- **COUNTERMEASURES**
    - 將包含一張表格，列出針對所識別濫用案例所設想的可能對策清單（簡要說明）。
    - 此工作表並非必要，但可能很有用（讓濫用案例知道）：如果修復很容易實作，就會影響風險評級。
    - 對策可由 AppSec 背景的人員在工作坊期間識別，因為 AppSec 人員必須能夠執行攻擊，也能建構或識別防禦措施（滲透測試人員不一定如此，因為這類人員的焦點通常只放在攻擊面，因此滲透測試人員 + AppSec 的組合，對於取得 360 度的全面視野非常有效）。

以下是每張工作表的呈現方式，以及工作坊期間將填寫的內容範例：

_FEATURES_ 工作表：

| 功能唯一 ID |     功能名稱      |           功能簡短說明           |
| :---------------: | :-------------------: | :-------------------------------------------: |
|    FEATURE_001    | DocumentUploadFeature | 允許使用者隨訊息上傳文件 |

_COUNTERMEASURES_ 工作表：

| 對策唯一 ID | 對策簡短說明                       | 對策說明／提示                                |
| ------------------------ | ------------------------------------------------------ | ------------------------------------------------------- |
| DEFENSE_001              | 以解析器載入已上傳的檔案來驗證該檔案 | 使用 OWASP 檔案上傳 Cheat Sheet 的建議 |

_ABUSE CASES_ 工作表：

| 濫用案例唯一 ID | 受影響的功能 ID | 濫用案例的攻擊說明 | 攻擊參考 ID（如適用） | 業務風險評級 | CVSS 嚴重度與向量（如適用） | 濫用案例類型 | 適用的對策 ID | 處理決定（待處理或接受風險） |
| ------------------- | ------------------- | ------------------------------ | ------------------------------------ | -------------------- | --------------------------------------- | ------------------ | ---------------------------- | ---------------------------------------------- |
| ABUSE_CASE_001 | FEATURE_001 | 上傳含有惡意巨集、用於植入惡意軟體的 Office 檔案 | CAPEC-17 | 待評估 | 未指派 | 技術性 | DEFENSE_001 | 待處理 |

#### 步驟 2：工作坊期間

使用試算表逐一檢視所有功能。

對每個功能，依循下列流程：

1. 關鍵業務人員從業務角度說明目前的功能。
2. 滲透測試人員提出並說明他們能對該功能執行的一組攻擊。
3. 對於每個提出的攻擊：
   1. AppSec 提出對策，以及偏好的設置位置（基礎架構、網路、程式碼、設計...）。
   2. 技術人員就所提對策的可行性提供意見回饋。
   3. 如果濫用案例涉及特定弱點，滲透測試人員可以記錄其通用弱點評分系統（Common Vulnerability Scoring System，CVSS）嚴重度分數與向量。[FIRST 說明 CVSS 衡量的是嚴重度，不應單獨用來評估風險](https://www.first.org/cvss/v3.1/user-guide#2-1-CVSS-Measures-Severity-not-Risk)。
   4. 風險負責人使用組織的風險評估方法，評估該濫用案例的可能性與業務衝擊。請將此業務風險評級及其理由，與任何 CVSS 分數分開記錄；不要修改 CVSS 分數來代表業務風險。

4. 業務、風險與技術負責人應達成共識，並篩選目前功能的濫用清單，保留必須處理的項目，然後在 _ABUSE CASES_ 工作表中相應地標記（**如果接受風險，則加上註解說明原因**）。
5. 進入下一個功能...

如果無法請到滲透測試人員，則可以使用下列參考資料，找出適用於你的功能的攻擊：

- [OWASP Automated Threats to Web Applications](https://owasp.org/www-project-automated-threats-to-web-applications/)
- [OWASP Testing Guide](https://owasp.org/www-project-web-security-testing-guide/stable/)
- [OWASP Mobile Testing Guide](https://github.com/OWASP/owasp-mstg)
- [Common Attack Pattern Enumeration and Classification (CAPEC)](https://capec.mitre.org/)

關於攻擊與對策知識庫的重要說明：

```text
With time and experience across projects, you will obtain your own dictionary of attacks and countermeasures
that are applicable to the kind of application in your business domain.

This dictionary will speed up the future workshops in a significant way.

To promote the creation of this dictionary, you can, at the end of the project/sprint, gather the list
of attacks and countermeasures identified in a central location (wiki, database, file...) that will be
used during the next workshop in combination with input from penetration testers.
```

#### 步驟 3：工作坊之後

此時，試算表包含所有必須處理的濫用案例清單，以及（視能力而定）可能對應的對策。

現在，還剩下兩項任務：

1. 關鍵業務人員必須更新每個功能的規格（瀑布式）或使用者故事（敏捷式），把相關的濫用案例納入為安全需求（瀑布式）或驗收條件（敏捷式）。
2. 關鍵技術人員必須評估為了納入對策，在費用／工作量方面的額外負擔。

#### 步驟 4：實作期間：濫用案例處理的追蹤

為了追蹤所有濫用案例的處理情形，可以使用下列做法：

如果有一個或多個濫用案例在下列層級處理：

- **設計、基礎架構或網路層級**
    - 在文件或結構圖中加註，表明_此設計／網路／基礎架構已考量濫用案例 ABUSE_CASE_001、ABUSE_CASE_002、ABUSE_CASE_xxx_。
- **程式碼層級**
    - 在類別／腳本／模組中放置特殊註解，表明_此類別／模組／腳本已考量濫用案例 ABUSE_CASE_001、ABUSE_CASE_002、ABUSE_CASE_xxx_。
    - 可使用像 `@AbuseCase(ids={"ABUSE_CASE_001","ABUSE_CASE_002"})` 這樣的專用註解，以便利追蹤，並能在整合式開發環境中進行識別。

以這種方式，就有可能（透過一些簡單的腳本）找出哪些地方處理了濫用案例。

#### 步驟 5：實作期間：濫用案例處理的驗證

隨著濫用案例被定義，就可以建立自動化或手動的驗證，以確保：

- 所有被選定的濫用案例都已被處理。
- 濫用案例被正確／完整地處理。

驗證可以是下列幾種類型：

- 自動化（在專案的持續整合作業中，於提交時、每日或每週定期執行）：
    - 在靜態應用程式安全測試（Static Application Security Testing，SAST）或動態應用程式安全測試（Dynamic Application Security Testing，DAST）工具中使用自訂稽核規則。
    - 專門的單元、整合或功能性的安全導向測試。
    - ...
- 手動：
    - 在設計或實作期間，由專案同儕進行安全程式碼審查。
    - 將所有已處理的濫用案例清單提供給滲透測試人員，使其能在針對應用程式的入侵測試中，驗證每個濫用案例的保護成效（滲透測試人員會驗證所識別的攻擊已不再有效，並且也會嘗試找出其他可能的攻擊）。
    - ...

新增自動化測試也讓團隊能追蹤對策對抗濫用案例的有效性，並在專案的維護或錯誤修復階段判斷對策是否仍然存在（以防止意外移除／停用）。在使用[持續交付（Continuous Delivery）](https://continuousdelivery.com/)的做法時，這也很有用，能確保在開放應用程式存取之前，所有濫用案例的保護都已就位。

### 將濫用案例推導為使用者故事的範例

下一節示範如何將濫用案例推導為使用者故事，此處以 [OWASP TOP 10](https://owasp.org/www-project-top-ten/) 作為輸入來源。

以威脅為導向的角色（Persona）：

- 惡意使用者
- 濫用型使用者
- 不知情的使用者

#### A1:2017-注入（Injection）

_史詩（Epic）：_

幾乎任何資料來源都可能是注入向量，包括環境變數、參數、外部與內部網路服務，以及所有類型的使用者。當攻擊者能夠向直譯器傳送惡意資料時，就會發生[注入](https://owasp.org/www-community/Injection_Flaws)缺陷。

_濫用案例：_

身為攻擊者，我將對使用者或 API 介面的輸入欄位執行注入攻擊（SQL、LDAP、XPath 或 NoSQL 查詢、作業系統指令、XML 解析器、SMTP 標頭、運算式語言與 ORM 查詢）

#### A2:2017-失效的驗證（Broken Authentication）

_史詩（Epic）：_

攻擊者可取得數億組有效的使用者名稱與密碼組合，用於撞庫攻擊（credential stuffing）、預設管理帳號清單、自動化暴力破解與字典攻擊工具。工作階段管理攻擊已被充分了解，特別是與未過期的工作階段權杖相關的攻擊。

_濫用案例：_

身為攻擊者，我可取得數億組有效的使用者名稱與密碼組合，用於撞庫攻擊。

_濫用案例：_

身為攻擊者，我擁有預設管理帳號清單、自動化暴力破解與字典攻擊工具，用來攻擊應用程式與支援系統的登入區域。

_濫用案例：_

身為攻擊者，我使用已過期與偽造的權杖來操縱工作階段權杖，以取得存取權。

#### A3:2017-敏感資料外洩（Sensitive Data Exposure）

_史詩（Epic）：_

攻擊者不會直接攻擊密碼學，而是竊取金鑰、執行中間人攻擊，或在伺服器上、傳輸過程中，或從使用者的客戶端（例如瀏覽器）竊取明文資料。通常需要手動攻擊。先前取得的密碼資料庫，可被圖形處理器（Graphics Processing Units，GPU）暴力破解。

_濫用案例：_

身為攻擊者，我竊取應用程式中暴露的金鑰，以取得對應用程式或系統的未授權存取。

_濫用案例：_

身為攻擊者，我執行中間人攻擊以取得流量存取權，並利用它取得敏感資料，並可能取得對應用程式的未授權存取。

_濫用案例：_

身為攻擊者，我在伺服器上、傳輸過程中，或從使用者的客戶端（例如瀏覽器）竊取明文資料，以取得對應用程式或系統的未授權存取。

_濫用案例：_

身為攻擊者，我透過擷取流量並破解加密，找出並針對舊的或薄弱的密碼演算法。

#### A4:2017-XML 外部實體（XXE）

_史詩（Epic）：_

如果攻擊者能上傳 XML，或在 XML 文件中包含惡意內容，就能利用有弱點的 XML 處理器，進而利用有弱點的程式碼、相依套件或整合。

_濫用案例：_

身為攻擊者，我利用應用程式中使用者或系統可上傳 XML 的有弱點區域，以擷取資料、從伺服器執行遠端請求、掃描內部系統、執行阻斷服務攻擊，以及執行其他攻擊。

_濫用案例：_

身為攻擊者，我在上傳到應用程式或系統的 XML 文件中包含惡意內容，以擷取資料、從伺服器執行遠端請求、掃描內部系統、執行阻斷服務攻擊，以及執行其他攻擊。

_濫用案例：_

身為攻擊者，我加入惡意的 XML 程式碼，以利用有弱點的程式碼、相依套件或整合，進而擷取資料、從伺服器執行遠端請求、掃描內部系統、執行阻斷服務攻擊（例如 Billion Laughs 攻擊），以及執行其他攻擊。

#### A5:2017-失效的存取控制（Broken Access Control）

_史詩（Epic）：_

利用存取控制是攻擊者的核心技能。存取控制可透過手動方式偵測，或在某些框架中，可能透過自動化偵測是否缺少存取控制。

_濫用案例：_

身為攻擊者，我透過修改 URL、應用程式內部狀態或 HTML 頁面，或單純使用自訂的 API 攻擊工具，來繞過存取控制檢查。

_濫用案例：_

身為攻擊者，我操縱主鍵並將其改為存取其他使用者的紀錄，以檢視或編輯他人的帳號。

_濫用案例：_

身為攻擊者，我操縱應用程式中的工作階段、存取權杖或其他存取控制，以在未登入的情況下冒充使用者，或在以使用者身分登入時冒充管理員／特權使用者。

_濫用案例：_

身為攻擊者，我利用中繼資料操縱，例如重放或竄改 JSON Web Token（JWT）存取控制權杖，或操縱 Cookie 或隱藏欄位以提升權限，或濫用 JWT 失效機制。

_濫用案例：_

身為攻擊者，我利用跨來源資源共用（CORS）的錯誤設定，取得未授權的 API 存取。

_濫用案例：_

身為攻擊者，我以未驗證使用者的身分強制瀏覽需驗證的頁面，或以一般使用者的身分強制瀏覽特權頁面。

_濫用案例：_

身為攻擊者，我存取缺少 POST、PUT 與 DELETE 存取控制的 API。

_濫用案例：_

身為攻擊者，我針對正在使用的預設密碼學金鑰、產生或重複使用的薄弱密碼學金鑰，或缺少輪替的金鑰。

_濫用案例：_

身為攻擊者，我找出使用者代理（例如應用程式、郵件客戶端）未驗證收到的伺服器憑證是否有效的地方，並執行攻擊以取得資料的未授權存取。

#### A6:2017-安全設定錯誤（Security Misconfiguration）

_史詩（Epic）：_

攻擊者經常嘗試利用未修補的缺陷，或存取預設帳號、未使用的頁面、未受保護的檔案與目錄等，以取得對系統的未授權存取或知識。

_濫用案例：_

身為攻擊者，我找出並利用應用程式堆疊任何部分缺少適當的安全強化設定，或雲端服務上權限設定不當之處。

_濫用案例：_

身為攻擊者，我找出已啟用或已安裝的不必要功能（例如不必要的連接埠、服務、頁面、帳號或權限），並攻擊或利用該弱點。

_濫用案例：_

身為攻擊者，我使用預設帳號及其密碼，存取系統、介面，或對我不應能操作的元件執行動作。

_濫用案例：_

身為攻擊者，我找出應用程式中錯誤處理會洩漏堆疊追蹤（stack trace）或其他過度詳細的錯誤訊息之處，並用於進一步利用。

_濫用案例：_

身為攻擊者，我找出系統已升級、但最新安全功能被停用或未安全設定的地方。

_濫用案例：_

身為攻擊者，我找出應用程式伺服器、應用程式框架（例如 Struts、Spring、ASP.NET）、函式庫、資料庫等中，安全設定未設為安全值的情形。

_濫用案例：_

身為攻擊者，我發現伺服器未傳送安全標頭或指令，或將其設為不安全的值。

#### A7:2017-跨站腳本攻擊（XSS）

_史詩（Epic）：_

XSS 是 OWASP Top 10 中第二常見的問題，約三分之二的應用程式都有此問題。

_濫用案例：_

身為攻擊者，我執行反射型 XSS：應用程式或 API 將未經驗證且未跳脫的使用者輸入，納入 HTML 輸出的一部分。我成功的攻擊可讓攻擊者在受害者的瀏覽器中執行任意的 HTML 與 JavaScript。通常受害者需要與某個指向攻擊者控制頁面的惡意連結互動，例如惡意的水坑（watering hole）網站、廣告或類似管道。

_濫用案例：_

身為攻擊者，我執行儲存型 XSS：應用程式或 API 儲存未經清理的使用者輸入，之後由另一位使用者或管理員檢視。

_濫用案例：_

身為攻擊者，我執行 DOM 型 XSS：JavaScript 框架、單頁應用程式，以及會動態把攻擊者可控資料納入頁面的 API，都易受 DOM 型 XSS 攻擊。

#### A8:2017-不安全的反序列化（Insecure Deserialization）

_史詩（Epic）：_

利用反序列化有些困難，因為現成的攻擊程式碼，若不對底層攻擊程式碼做修改或調整，很少能奏效。

_濫用案例：_

身為攻擊者，我找出應用程式與 API 中可被提供惡意或遭竄改物件進行反序列化的地方。因此，我可以專注於與物件及資料結構相關的攻擊：如果應用程式可用的類別會在反序列化期間或之後改變行為，攻擊者就能修改應用程式邏輯或達成任意遠端程式碼執行。或者，我專注於資料竄改攻擊，例如與存取控制相關的攻擊，這類攻擊使用既有的資料結構，但更改其內容。

#### A9:2017-使用含有已知弱點的元件（Using Components with Known Vulnerabilities）

_史詩（Epic）：_

雖然許多已知弱點很容易找到現成寫好的攻擊程式碼，但其他弱點需要集中精力開發自訂的攻擊程式碼。

_濫用案例：_

身為攻擊者，我找出具有弱點的常見開源或閉源套件，並針對已揭露的弱點與攻擊程式碼執行攻擊

#### A10:2017-記錄與監控不足（Insufficient Logging & Monitoring）

_史詩（Epic）：_

利用記錄與監控不足，是幾乎每一起重大事件的基石。攻擊者仰賴缺乏監控與及時回應，在不被偵測的情況下達成目標。2016 年，識別一次入侵[平均需要 191 天](https://www-01.ibm.com/common/ssi/cgi-bin/ssialias?htmlfid=SEL03130WWEN)，讓損害有相當大的機會發生。

_濫用案例：_

身為攻擊者，我攻擊某個組織，而日誌、監控系統與團隊都沒有看到或回應我的攻擊。

## 結構圖的來源

所有圖表均使用 <https://www.draw.io/> 網站建立，並匯出（為 PNG 圖片）以整合到本文中。

每張結構圖的所有 XML 描述檔都可在下方取得（使用 XML 描述，可透過 DRAW.IO 網站修改結構圖）：

[結構圖描述檔封存檔](../assets/Abuse_Case_Cheat_Sheet_SchemaBundle.zip)

## 參考資料

- [OWASP SAMM: Misuse/Abuse Testing](https://owaspsamm.org/model/verification/requirements-driven-testing/stream-b/)
- [OWASP SAMM: Security Requirements](https://owaspsamm.org/model/design/security-requirements/)
