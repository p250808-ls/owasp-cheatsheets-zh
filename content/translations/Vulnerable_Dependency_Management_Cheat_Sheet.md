# 有漏洞的相依套件管理 Cheat Sheet

## 簡介

本 Cheat Sheet 的目標，是針對偵測到有漏洞的第三方相依套件（dependency）時該如何處理，依不同情況提出做法建議。

本 Cheat Sheet 並不以工具為導向，但包含一個[工具](#tools)章節，依對手邊技術的支援程度，向讀者介紹可用來偵測有漏洞相依套件的免費與商用解決方案

**注意：**

本 Cheat Sheet 中提到的建議並非萬靈丹（即在所有情況下都有效的配方），但可以作為基礎，並依你的情境加以調整。

## 背景

大多數專案會使用第三方相依套件，將各類操作委派出去處理，_例如_產生特定格式的文件、HTTP 通訊、解析特定格式的資料等。

這是個好做法，因為它讓開發團隊能專注於支援預期業務功能的實際應用程式程式碼。但相依套件也帶來可預期的缺點：實際應用程式的安全態勢現在有一部分取決於它。

此議題在下列專案中被提及：

- [OWASP Top 10:2025](https://owasp.org/Top10/2025/) 的 _[A03:2025 - Software Supply Chain Failures](https://owasp.org/Top10/2025/A03_2025-Software_Supply_Chain_Failures/)_ 一項。
- [OWASP Application Security Verification Standard Project](https://owasp.org/www-project-application-security-verification-standard/)（5.0 版）的 _[V15.2 Security Architecture and Dependencies](https://github.com/OWASP/ASVS/blob/v5.0.0_release/5.0/en/0x24-V15-Secure-Coding-and-Architecture.md#v152-security-architecture-and-dependencies)_ 章節。

基於這樣的背景，專案必須確保所採用的所有第三方相依套件都沒有任何安全問題；如果它們碰巧含有安全問題，開發團隊需要知悉，並採取必要的緩解措施來保護受影響的應用程式。

強烈建議從專案一開始就對相依套件進行自動化分析。事實上，如果在專案中期或後期才加入這項工作，可能需要耗費龐大的工作量來處理所發現的所有問題，進而對開發團隊造成沉重的負擔，並可能阻礙手邊專案的進展。

**注意：**

在本 Cheat Sheet 的其餘部分，當我們提到_開發團隊_時，假設團隊中有具備所需應用程式安全技能的成員，或者可以請教公司內具備這類技能的人，來分析影響相依套件的漏洞。

## 關於偵測的說明

請務必記住，安全問題在被發現後有不同的處理方式。

### 1. 負責任的揭露（Responsible disclosure）

說明請見[這裡](https://en.wikipedia.org/wiki/Responsible_disclosure)。

研究人員在某個元件中發現漏洞，並在與元件提供者合作之後，發布一個與該問題相關的 [CVE](https://en.wikipedia.org/wiki/Common_Vulnerabilities_and_Exposures)（有時會建立提供者專屬的漏洞識別碼，但一般偏好使用 CVE 識別碼），使該問題以及可用的修復／緩解措施可以被公開引用。

如果提供者沒有妥善與研究人員合作，預期會出現下列結果：

- 廠商接受了 CVE，但提供者[拒絕修復該問題](https://www.excellium-services.com/cert-xlm-advisory/cve-2019-7161/)。
- 大多數時候，如果研究人員在 30 天內沒有收到回覆，就會直接對該漏洞進行[完全揭露](#2-full-disclosure)。

在這種情況下，漏洞一定會被收錄於 [CVE 全球資料庫](https://nvd.nist.gov/vuln/data-feeds)，偵測工具通常會將它作為所使用的多個輸入來源之一。

### 2. 完全揭露（Full disclosure）

說明請見[這裡](https://en.wikipedia.org/wiki/Full_disclosure)中標題為 **Computers** 的章節下的 **Computer Security** 部分。

研究人員決定在 [Full Disclosure mailing list](https://seclists.org/fulldisclosure/)、[Exploit-DB](https://www.exploit-db.com) 等服務上公開所有資訊，包括利用程式碼／方法。

在這種情況下，不一定會建立 CVE，因此漏洞不一定會在 CVE 全球資料庫中，導致偵測工具可能對此一無所知，除非這些工具使用其他輸入來源。

## 關於安全問題處理決策的說明

偵測到安全問題時，可以決定接受該安全問題所代表的風險。然而，這項決定必須由公司的[風險長（Chief Risk Officer）](https://en.wikipedia.org/wiki/Chief_risk_officer)（可退而求其次由[資訊安全長（Chief Information Security Officer）](https://en.wikipedia.org/wiki/Chief_information_security_officer)決定）做出，依據是已分析該問題之開發團隊的技術回饋（參見 _[情況](#cases)_ 章節），以及 CVE 的 [CVSS](https://www.first.org/cvss/user-guide) 分數指標。

### 排定優先處理哪些問題

CVSS 分數描述的是漏洞有多嚴重，而不是它被利用的可能性有多高。當一次偵測到許多問題時，請結合下列訊號與嚴重性，來決定處理順序：

- **已知遭利用：** 優先處理 [CISA Known Exploited Vulnerabilities 目錄](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)中列出的任何漏洞。另請參閱 [Legacy Application Management Cheat Sheet](Legacy_Application_Management_Cheat_Sheet.md#vulnerability-management)。
- **利用機率：** [FIRST Exploit Prediction Scoring System（EPSS）](https://www.first.org/epss/)估計漏洞在未來 30 天內被利用的機率。可用它來為嚴重性相近的問題排序：分數低代表較晚處理，而不是永遠不處理。
- **可達性與暴露程度：** 應用程式從未呼叫的有漏洞函式，或不受信任輸入無法觸及的函式，優先順序較低。請記錄這項分析，並在程式碼變更時重新檢視。
- **VEX 聲明：** 在依賴供應商的「不受影響」聲明之前，請先加以驗證，做法見 [Dependency Graph and SBOM Cheat Sheet](Dependency_Graph_SBOM_Cheat_Sheet.md#use-inventory-for-vulnerability-response)。

這些訊號會改變補救的順序。它們並不會免除處理每個問題的需要，也不會免除依上述方式記錄風險接受決策的需要。

## 情況

偵測到安全問題時，開發團隊可能遇到下列子章節所述的其中一種情況（在本 Cheat Sheet 的其餘部分稱為_情況_）。

如果漏洞影響的是[遞移相依套件（transitive dependency）](https://en.wikipedia.org/wiki/Transitive_dependency)，則會對專案的直接相依套件採取行動，因為對遞移相依套件採取行動，往往會影響應用程式的穩定性。

對遞移相依套件採取行動，需要開發團隊先完整了解從專案第一層相依套件到受安全漏洞影響之相依套件之間的完整關聯／通訊／使用方式，這項工作非常耗時。

### 情況 1

#### 背景

提供者已發布該元件的修補版本。

#### 套用此做法的理想條件

針對應用程式中使用受影響相依套件的功能，存在一組自動化的單元、整合、功能或安全測試，可用來驗證該功能仍可正常運作。

#### 做法

**步驟 1：**

在測試環境中更新專案內相依套件的版本。

**步驟 2：**

執行測試之前，有 2 條可能的輸出路徑：

- 所有測試都成功，因此可以將更新推送到正式環境。
- 一個或多個測試失敗，有幾條可能的輸出路徑：
    - 失敗是由於某些函式呼叫的變更（_例如_簽章、引數、套件等）。開發團隊必須更新其程式碼以適應新的函式庫。完成後，重新執行測試。
    - 完全無法採用已修復的版本（_例如_修復僅隨會破壞應用程式的新主版本發布，或有漏洞的版本被某個遞移相依套件所鎖定）。套用[情況 5](#case-5)，並以[情況 2](#case-2)作為暫時的緩解措施。
    - 所發布的相依套件在技術上不相容（_例如_需要較新的執行環境版本），這會導致下列行動：
    1. 向提供者提出該問題。
    2. 在等待提供者回覆的期間，套用[情況 2](#case-2)。

### 情況 2

#### 背景

提供者通知團隊，修復問題需要一段時間，因此在數個月內都不會有修補版本。

#### 套用此做法的理想條件

提供者可以與開發團隊分享下列任何一項：

- 利用程式碼。
- 受該漏洞影響的函式清單。
- 防止該問題被利用的因應措施（workaround）。

#### 做法

**步驟 1：**

如果提供者給了因應措施，應在測試環境中套用並驗證，然後部署到正式環境。

找出對受影響函式的可達呼叫，以及利用該漏洞所需的條件。只有當包裝器（wrapper）的檢查能在每一條受影響的呼叫路徑上阻擋這些條件時，才使用包裝器。否則，在尋求修復的同時，停用受影響的功能或將其隔離。將包裝器視為暫時的緩解措施，並追蹤能移除有漏洞相依套件的升級或替換工作。

此外，網頁應用程式防火牆（WAF）等安全設備，可以透過參數驗證，並為這些特定函式庫產生偵測規則，保護內部應用程式，進而處理這類問題。然而，本 Cheat Sheet 的重點放在應用程式層級，以便盡可能貼近來源修補漏洞。

_示意用的允許清單包裝器：只有在針對該特定漏洞的分析確認所接受的值無法觸發漏洞時，才使用此做法。這種模式並非針對遠端程式碼執行的通用防禦。_

```java
public void callFunctionWithRCEIssue(String externalInput){
    //Apply input validation on the external input using regex
    if(Pattern.matches("[a-zA-Z0-9]{1,50}", externalInput)){
        //Call only with values covered by the vulnerability-specific analysis
        functionWithRCEIssue(externalInput);
    }else{
        //Log rejected input without assuming it was an exploit
        SecurityLogger.warn("Input rejected by temporary vulnerability mitigation");
        //Raise an exception leading to a generic error send to the client...
    }
}
```

如果提供者沒有提供任何關於該漏洞的資訊，可以套用[情況 3](#case-3)，並略過本情況的_步驟 2_。我們在此假設至少已有提供 [CVE](https://en.wikipedia.org/wiki/Common_Vulnerabilities_and_Exposures)。

**步驟 2：**

將提供者提供的任何利用程式碼作為回歸測試（regression test）。阻擋該酬載並不能證明函式庫是安全的：請測試其他輸入，以及所有可到達受影響功能的路徑。[Core Rule Set 規則撰寫指引](https://coreruleset.org/docs/3-about-rules/creating/#advanced-transformation-usage)說明了酬載的微小變化如何能繞過過濾器。請遵循[虛擬修補測試指引](Virtual_Patching_Cheat_Sheet.md#implementationtesting-phase)，並將永久修復保留在補救計畫中。

如果應用程式有一組自動化的單元、整合、功能或安全測試，請執行它們，以驗證新增的保護程式碼不會影響應用程式的穩定性。

在專案的 _README_ 中加入註解，說明該問題（指明相關的 [CVE](https://en.wikipedia.org/wiki/Common_Vulnerabilities_and_Exposures)）在等待修補版本的期間已被處理，因為偵測工具會持續對這個相依套件發出警示。

**注意：** 你可以將該相依套件加入忽略清單，但該相依套件的忽略範圍必須只涵蓋與該漏洞相關的 [CVE](https://en.wikipedia.org/wiki/Common_Vulnerabilities_and_Exposures)，因為一個相依套件可能受到多個漏洞影響，每個漏洞都有各自的 [CVE](https://en.wikipedia.org/wiki/Common_Vulnerabilities_and_Exposures)。

### 情況 3

#### 背景

提供者通知團隊，他們無法修復該問題，因此根本不會發布修補版本（若提供者不願修復該問題，或完全不回應，也適用）。

在這種情況下，提供給開發團隊的唯一資訊是 [CVE](https://en.wikipedia.org/wiki/Common_Vulnerabilities_and_Exposures)。

**備註：**

- 這種情況非常複雜且耗時，通常作為最後手段。
- 如果受影響的相依套件是開放原始碼函式庫，那麼我們開發團隊可以自行建立修補並提出[拉取請求（pull request）](https://help.github.com/en/articles/about-pull-requests)——如此一來，我們既能從源頭保護公司／應用程式，也能協助其他人保護他們的應用程式。

#### 套用此做法的理想條件

沒有特別的條件，因為這裡是「自行修補」的狀況。

#### 做法

**步驟 1：**

如果我們因為下列其中一種情況而處於這種狀況，建議開始並行研究，尋找另一個維護得更好的元件；如果它是有提供支援的商用元件，則**對提供者施壓**，並請 [風險長](https://en.wikipedia.org/wiki/Chief_risk_officer)（可退而求其次請[資訊安全長](https://en.wikipedia.org/wiki/Chief_information_security_officer)）協助：

- 提供者不願修復該問題。
- 提供者完全不回應。

無論哪種情況，我們都需要立即處理該漏洞。

**步驟 2：**

由於我們知道有漏洞的相依套件，所以也知道它在應用程式中的使用位置（如果它是遞移相依套件，則可以利用 [IDE](https://en.wikipedia.org/wiki/Integrated_development_environment) 內建功能或所使用的相依套件管理系統（Maven、Gradle、NuGet、npm 等）找出使用它的第一層相依套件）。請注意，IDE 也可用來找出對該相依套件的呼叫。

找出對此相依套件的呼叫固然不錯，但這只是第一步。團隊仍然缺乏關於需要執行哪種修補的資訊。

請利用 CVE 說明找出所回報的弱點，然後查閱上游的公告、議題（issue）與修復，以判斷受影響的行為與所需的變更。光憑漏洞類別，無法判斷哪些檢查或設定變更能防止被利用。如果根本原因仍不明確，請不要假設[情況 2](#case-2)的包裝器能修復它。

_範例：_

團隊有一個應用程式，使用的 Jackson API 版本受 [CVE-2016-3720](https://nvd.nist.gov/vuln/detail/CVE-2016-3720) 影響。

該 CVE 的說明如下：

```text
XML external entity (XXE) vulnerability in XmlMapper in the Data format extension for Jackson
(aka jackson-dataformat-xml) allows attackers to have unspecified impact via unknown vectors.
```

[上游議題](https://github.com/FasterXML/jackson-dataformat-xml/issues/190)與[修復](https://github.com/FasterXML/jackson-dataformat-xml/commit/f0f19a4c924d9db9a1e2830434061c8640092cc0)針對 Jackson 所建立的輸入工廠（input factory），停用了 `XMLInputFactory.IS_SUPPORTING_EXTERNAL_ENTITIES`。這是解析器設定的變更，而不是通用的 XML 預先驗證。請使用包含該修復且持續維護的版本。如果升級受阻，請透過[情況 5](#case-5)評估該特定修復；同時也請依 [XXE 防範指引](XML_External_Entity_Prevention_Cheat_Sheet.md#xmlinputfactory-stax)強化任何由應用程式提供的解析器。

**步驟 3：**

如果可能，建立一個模擬該漏洞的單元測試，以確保修補有效，並有辦法在專案演進過程中持續確保修補仍然存在。

如果應用程式有一組自動化的單元、整合、功能或安全測試，請執行它們，以驗證修補不會影響應用程式的穩定性。

自行撰寫的修補不會像上游發布版本那樣獲得「存疑時從寬認定」的待遇，因此在認定漏洞已被處理之前，要以明確的標準來要求它：

- 重現該漏洞的測試，對未修補的相依套件會失敗，對已修補的相依套件則會通過。在兩種情況下都通過的測試，無法證明任何關於修補的事。
- 相依套件本身的測試仍然通過，這能抓出修補所破壞、但應用程式並未直接運用到的行為。
- 只有在上述兩點都成立後，才依每個 [CVE](https://en.wikipedia.org/wiki/Common_Vulnerabilities_and_Exposures) 抑制偵測工具發出的警示。抑制警示，或更改版本字串使工具不再比對到它，只是記錄了一次修復，並不代表真的做了修復。

預期即使修補正確，工具仍會持續標記該相依套件，因為[查看套件的版本號碼無法得知修復是否存在](https://access.redhat.com/security/updates/backporting)。這是一個報告上的問題，應以限定範圍的抑制來處理，而不是更動修補的理由。

### 情況 4

#### 背景

在下列情況之一中發現有漏洞的相依套件，且提供者並不知道該漏洞：

- 透過在網際網路上發現完全揭露的貼文。
- 在滲透測試期間。

#### 套用此做法的理想條件

提供者在被告知該漏洞後，願意與你合作。

#### 做法

**步驟 1：**

與提供者分享該貼文，告知其該漏洞。

**步驟 2：**

使用完全揭露貼文或滲透測試人員的利用回饋所提供的資訊：如果提供者願意合作，則套用[情況 2](#case-2)，否則套用[情況 3](#case-3)；此時團隊需要分析的不再是 CVE 資訊，而是完全揭露貼文／滲透測試人員利用回饋中的資訊。

### 情況 5

#### 背景

提供者已發布修復版本，但專案無法採用：

- 修復僅隨新的主版本發布，而該版本會破壞應用程式程式碼。
- 有漏洞的版本被尚未更新的[遞移相依套件](https://en.wikipedia.org/wiki/Transitive_dependency)所鎖定。
- 正在使用的版本線已不再維護，修復只落在較新的版本線上。

這不是[情況 3](#case-3)：修復已存在且已公開，因此不需要憑空創造，但必須將它移植到專案實際能執行的版本線上。這種做法稱為_回移植（backporting）_，作業系統廠商多年來一直以這種方式處理相同的問題。[Debian](https://www.debian.org/security/faq) 表示「我們不是升級到新版本，而是將安全修復回移植到穩定版本所附帶的那個版本」，而 [Red Hat](https://access.redhat.com/security/updates/backporting) 將回移植定義為「從上游軟體套件的最新版本中取出針對安全缺陷的修復，並將該修復套用到較舊版本的動作」。

#### 套用此做法的理想條件

能夠識別上游的修復（一個 commit、一個修補檔，或精確到足以定位變更的公告），所使用版本的原始碼可取得，並且針對使用該相依套件的應用程式功能，存在自動化測試。

#### 做法

**步驟 1：**

依[情況 1](#case-1)所述，在測試環境中實際嘗試升級，確認升級確實受阻。回移植在短期內比大版本升級便宜，但在專案整個生命週期中則更昂貴，因此必須是經過深思熟慮的選擇，而不是第一反應。請記錄確切的阻礙（會破壞的 API、遞移鎖定、不受支援的執行環境），因為那就是日後要重新測試的條件。

**步驟 2：**

將與安全相關的變更，從上游發布版本的其餘部分中隔離出來。修復的 commit 經常與重構、重新命名及不相關的錯誤修正綑綁在一起，這些不應被帶過去；而且修復可能仰賴較舊版本線上不存在的內部函式，在這種情況下，必須重新實作相同的檢查，而不是直接挑選（cherry-pick）。請讓修補保持最小：目標是在不改變任何既有合法行為的前提下，阻擋該漏洞。

**步驟 3：**

驗證修補，而不是假設它有效。重現該漏洞的測試對未修補的相依套件必須失敗，對已修補的相依套件則必須通過，而且相依套件本身的測試套件與應用程式測試都必須仍然通過。讓掃描器閉嘴，或調高版本字串，都不算補救。

**步驟 4：**

分發已修補的成品，使每一次建置都會解析到它：將它發布到建置流程已信任的內部登錄庫（registry）或代理伺服器，而不是把本機建置的檔案提交到每個專案中。為它指定一個仍可追溯到其所衍生之上游版本的版本識別碼，並記錄其來源（provenance）（來源 commit、CVE、由誰產出），讓後來的讀者可以稽核。預期偵測工具會持續標記該相依套件，因為[查看套件的版本號碼無法得知回移植的修復是否存在](https://access.redhat.com/security/updates/backporting)；請依[情況 2](#case-2)的註記所述，依每個 CVE 抑制警示。

**步驟 5：**

將修補視為持續的承諾，而不是一次性的任務。該相依套件的每個新的上游發布版本都必須重新修補，而每個影響它的新 CVE 都會增加另一個需要維護的修補。在決定自行維護修補之前，請將這項重複性工作的規模，與向以產出回移植為業的提供者取得持續維護的回移植相比較。一旦已修復的版本變得可以採用，就立即放棄回移植：在每次相依套件審查時，重新測試步驟 1 所記錄的阻礙，然後回到[情況 1](#case-1)。

## 工具

本節列出數個可用來分析專案所使用之相依套件，以偵測漏洞的工具。

在挑選有漏洞相依套件偵測工具的過程中，務必確保該工具：

- 使用多個可靠的輸入來源，以處理兩種漏洞揭露方式。
- 支援將針對某元件提出的問題標記為[誤判（false-positive）](https://www.whitehatsec.com/glossary/content/false-positive)。

- 免費
    - [OWASP Dependency Check](https://owasp.org/www-project-dependency-check/)：
        - 完整支援：Java、.Net。
        - 實驗性支援：Python、Ruby、PHP（composer）、NodeJS、C、C++。
    - [NPM Audit](https://docs.npmjs.com/cli/audit)
        - 完整支援：NodeJS、JavaScript。
        - 可透過這個[模組](https://www.npmjs.com/package/npm-audit-html)取得 HTML 報告。
    - [OWASP Dependency Track](https://dependencytrack.org/) 可用來在整個組織內管理有漏洞的相依套件。
    - [Trivy](https://github.com/aquasecurity/trivy)
        - 完整支援：Base OS、Java、NodeJS、JavaScript、Ruby、Python、Go、.NET、Rust、PHP、Dart、Swift
        - 目標：Kubernetes（節點與容器）、Docker（節點與容器）、檔案系統、Git 儲存庫、雲端映像檔
    - [Grype](https://github.com/anchore/grype)
        - 以 SBOM 驅動的掃描，完整支援主流語言生態系
        - 目標：容器映像檔、檔案系統，以及由 [Syft](https://github.com/anchore/syft) 產生的 SBOM
    - [Renovate](https://github.com/renovatebot/renovate) 會開啟拉取請求來更新過時的相依套件，並在啟用漏洞警示（GitHub）或 `osvVulnerabilityAlerts` 時，開啟安全更新的拉取請求。
        - 對許多語言與套件管理工具[完整支援](https://docs.renovatebot.com/modules/manager/)。
- 商用
    - [Snyk](https://snyk.io/)（有開放原始碼與免費選項）：
        - 對許多語言與套件管理工具[完整支援](https://snyk.io/docs/)。
    - [JFrog XRay](https://jfrog.com/xray/)：
        - 對許多語言與套件管理工具[完整支援](https://jfrog.com/integration/)。

### 補救與持續維護的回移植

上述大多數工具只偵測有漏洞的相依套件，並不修復它們。當無法採用已修復的版本時，修補仍然必須有來源：要嘛由開發團隊自行維護，要嘛由其他人維護。

Linux 發行版的安全團隊是第二種選項的參考模型。[Debian](https://www.debian.org/security/faq) 與 [Red Hat](https://access.redhat.com/security/updates/backporting) 都是將安全修復回移植到穩定版本所附帶的版本中，而不是將它升級。當相依套件是以作業系統套件的形式取用時，請採用發行版已修補的建置版本，而不是自行維護私有修補。

語言生態系的套件很少獲得這類涵蓋，因此在那裡的選擇是自行維護修補，或付費請人維護。請以與偵測工具相同的標準來評判這兩種選項，並加上：

- 對專案所依賴之生態系、版本線與嚴重性的涵蓋範圍，並公布回應時間。
- 公開修補本身及其來源，讓變更可以被審查，而不是盲目信任。
- 以相容成品的形式，透過建置流程已在使用的登錄庫或代理伺服器交付，使不需要改寫任何清單檔（manifest）。
- 有明確記載的退出方式，讓離開該來源不代表要從頭重新修補所有東西。

## 參考資料

- [OpenSSF: Concise Guide for Evaluating Open Source Software](https://best.openssf.org/Concise-Guide-for-Evaluating-Open-Source-Software)
- [Debian security FAQ](https://www.debian.org/security/faq)
- [Red Hat: Backporting Security Fixes](https://access.redhat.com/security/updates/backporting)
