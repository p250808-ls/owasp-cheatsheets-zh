# CI/CD 安全 Cheat Sheet

## 簡介

CI/CD pipeline 與流程促成了高效、可重複的軟體建置與部署；因此，它們在現代 SDLC 中扮演重要角色。然而，鑑於其重要性與普及程度，CI/CD pipeline 也成為惡意駭客眼中誘人的目標，其安全性不容忽視。本 Cheat Sheet 的目標，是為開發人員提供實用的指引，以降低與這些關鍵元件相關的風險。本 Cheat Sheet 將聚焦於保護 pipeline 本身。內容會先提供一些簡短的背景資訊，再進入具體的 CI/CD 安全最佳實務。

### 定義與背景

CI/CD 指的是一組大致自動化、用來建置與交付軟體的流程；它常被描繪成由一連串循序、獨立的步驟組成的 pipeline。Pipeline 通常在開發中的程式碼被推送到儲存庫時開始，若所有步驟都成功完成，則以軟體解決方案完成建置、測試並部署到正式環境（production）作結。CI/CD 可分解為兩個不同的部分：持續整合（continuous integration，CI）與持續交付（continuous delivery）及／或持續部署（continuous deployment）（CD）。CI 著重於建置與測試的自動化；持續交付著重於將建置好的程式碼提升到預備（staging）或更高的環境，並且通常執行額外的自動化測試。在 CI/CD 的定義中，持續交付與持續部署不一定會被區分；然而，依據 [NIST](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204C.pdf)，持續交付要求程式碼以手動方式推送到正式環境，而持續部署則連這個步驟也自動化。

CI/CD pipeline 中的確切步驟可能因組織與專案而異；然而，自動化，以及它所帶來的可重複性與敏捷性，應是任何 CI/CD 實作的核心重點。

### 了解 CI/CD 風險

雖然 CI/CD 帶來許多好處，它也增加了組織的攻擊面。人員、流程與技術都是 CI/CD 所需，也都可能是攻擊途徑；程式碼儲存庫、Jenkins 等自動化伺服器、部署程序，以及負責執行 CI/CD pipeline 的節點，只是可被惡意實體利用的 CI/CD 元件中的幾個例子。此外，由於 CI/CD 步驟經常使用高權限身分執行，針對 CI/CD 的成功攻擊往往具有很高的潛在損害。如果組織選擇善用 CI/CD 的諸多好處，也必須確保投入所需資源，妥善保護它；[Codecov](https://blog.gitguardian.com/codecov-supply-chain-breach/) 與 [SolarWinds](https://www.cyberark.com/resources/blog/the-anatomy-of-the-solarwinds-attack-chain) 入侵事件，只是 CI/CD 遭入侵潛在衝擊的兩個發人深省的例子。

攻擊者利用 CI/CD 環境的具體方法各不相同；然而，某些風險比其他風險更為突出。雖然不應將自己侷限於這些知識，了解 CI/CD 環境中最突出的風險，有助於組織更有效率地分配安全資源。[OWASP 的 Top 10 CI/CD Security Risks](https://owasp.org/www-project-top-10-ci-cd-security-risks/) 是這方面很有價值的資源；該專案將下列項目列為十大 CI/CD 風險：

- CICD-SEC-1：流程控制機制不足（Insufficient Flow Control Mechanisms）
- CICD-SEC-2：身分與存取管理不當（Inadequate Identity and Access Management）
- CICD-SEC-3：相依鏈濫用（Dependency Chain Abuse）
- CICD-SEC-4：遭污染的 Pipeline 執行（Poisoned Pipeline Execution，PPE）
- CICD-SEC-5：PBAC（Pipeline-Based Access Controls）不足
- CICD-SEC-6：憑證衛生不足（Insufficient Credential Hygiene）
- CICD-SEC-7：不安全的系統設定（Insecure System Configuration）
- CICD-SEC-8：未受管理的第三方服務使用（Ungoverned Usage of Third-Party Services）
- CICD-SEC-9：構件完整性驗證不當（Improper Artifact Integrity Validation）
- CICD-SEC-10：日誌與可見度不足（Insufficient Logging and Visibility）

本 Cheat Sheet 的其餘部分將著重於提供緩解這十大風險及其他 CI/CD 風險的指引。

## 安全設定

必須投入時間與心力，妥善保護使 CI/CD 流程得以運作的元件，例如 SCM 系統與自動化伺服器（Jenkins、TeamCity 等）。無論使用何種特定工具，都不應盲目依賴廠商的預設設定。同時，也不可在未完全了解影響的情況下調整設定，或以不受控制、完全臨時（ad-hoc）的方式進行任何必要的設定更新。必須具備變更管理與適當的治理。此外，教育訓練是關鍵；在利用工具執行程式碼部署這類關鍵且對安全敏感的操作之前，務必花時間了解其底層技術。安全設定不會自動發生；它需要教育訓練與規劃。

此外，也必須採取步驟，確保用於執行或支援上述 CI/CD 元件的作業系統、容器映像檔、網頁伺服器或其他基礎架構的安全。這些系統必須持續適當地套用修補，並且也應維護這些資產的清冊，包括軟體版本。適當時，這些技術應依照 [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks) 或 [STIGs](https://public.cyber.mil/stigs/downloads/) 等標準進行強化。

除了這些一般原則外，以下將探討一些與 CI/CD 設定相關的具體指引。

### 安全的 SCM 設定

CI/CD 環境允許程式碼被推送到儲存庫後，在幾乎無須人工介入的情況下部署到正式環境。然而，如果這讓不受信任、可能具惡意的程式碼得以直接部署到正式系統，這項好處很快就可能變成攻擊途徑。妥善設定 SCM 系統有助於降低此風險。最佳實務包括：

- 避免在 [GitLab](https://docs.gitlab.com/user/project/merge_requests/auto_merge/)、[GitHub](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/incorporating-changes-from-a-pull-request/automatically-merging-a-pull-request) 或 Bitbucket 等平台使用自動合併（auto-merge）規則。
- 要求 pull request 在合併前經過審查，並確保這個審查步驟無法被繞過。
- 善用[受保護分支（protected branches）](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)。
- 要求 commit 必須簽章
- 審慎權衡允許臨時貢獻者（ephemeral contributors）的風險與好處。可能時，限制外部貢獻的數量與權限。
- 在可用的地方啟用 MFA
- 避免為可存取你的 SCM 資產的使用者與角色指派預設權限。謹慎管理你的權限。
- 限制 fork 私有或內部儲存庫的能力。
- 限制將儲存庫可見性改為公開的選項。
你可以在這份[文件](https://policies.legitify.dev/)中找到各式各樣的其他政策。

為了協助應對 SCM 設定的挑戰，有一些工具可用，例如 [Legitify](https://github.com/Legit-Labs/legitify)，這是由 [Legit security](https://www.legitsecurity.com/) 推出的開源工具。Legitify 會掃描 SCM 資產，找出設定錯誤與安全問題，包括涵蓋上述所有最佳實務的政策（適用於 GitHub 與 GitLab）。

### Pipeline 與執行環境

除了 SCM 系統之外，負責執行 pipeline 的自動化伺服器也必須安全地設定。這類技術的例子包括 Travis、TeamCity、Jenkins 與 CircleCI。雖然確切的強化流程會依所用的特定平台而異，一些一般性的最佳實務包括：

- 在適當隔離的節點中執行建置（Jenkins 的範例請見[此處](https://www.jenkins.io/doc/book/security/controller-isolation/)）
- 確保 SCM 與 CI/CD 平台之間的通訊使用 TLS 1.2 或更高版本。優先採用[搭配 `X25519MLKEM768` 的 TLS 1.3](Transport_Layer_Security_Cheat_Sheet.md#set-the-appropriate-diffie-hellman-groups)。
- 可能的話，依 IP 限制對 CI/CD 環境的存取。
- 如果可行，將 CI 設定檔存放在託管被建置程式碼的儲存庫之外。如果該檔案與程式碼存放在一起，則必須在任何合併請求被核准之前審查該檔案。
- 啟用適當層級的日誌紀錄（下方的[可見度與監控](#visibility-and-monitoring)會有更多討論）
- 在 pipeline 中納入適用於該程式語言的 SAST、DAST、IaC 漏洞掃描及相關工具。
- 在觸發正式環境部署之前，要求人工核准與審查。
- 如果 pipeline 步驟是在 Docker 映像檔中執行，避免使用 `--privileged` 旗標 [ref](https://research.nccgroup.com/2022/01/13/10-real-world-stories-of-how-weve-compromised-ci-cd-pipelines/)
- 確保 pipeline 設定程式碼受版本控制（[ref](https://www.cisa.gov/sites/default/files/publications/ESF_SECURING_THE_SOFTWARE_SUPPLY_CHAIN_DEVELOPERS.PDF)）
- 盡可能強制啟用 MFA

## IAM

身分與存取管理（Identity and Access Management，IAM）是管理數位身分並控制其對數位資源之存取的流程。身分的例子包括系統帳號、角色、群組或個別使用者帳號。IAM 的應用遠超出 CI/CD 之外，但身分及其底層憑證的管理不當，是影響 CI/CD 環境最突出的風險之一。以下小節將強調一些與 IAM 相關、對 CI/CD 環境特別重要的安全最佳實務。

### 機密管理

CI/CD pipeline 要成功執行，通常需要 API 金鑰或密碼等機密。CI/CD 環境中的機密往往數量眾多，其中至少有一些能提供對敏感系統或操作的重大存取權。這樣的組合帶來一個挑戰：如何在安全地管理機密的同時，仍讓自動化的 CI/CD 流程能依需要存取它們？遵循一些簡單的指引，可大幅緩解風險，但當然無法完全消除。

首先，應採取步驟降低機密以可用格式被竊取的可能性。機密**絕不**可寫死在程式碼儲存庫或 CI/CD 設定檔中。請使用 [git-leaks](https://github.com/gitleaks/gitleaks) 或 [git-secrets](https://github.com/awslabs/git-secrets) 等工具偵測這類機密。努力從一開始就防止機密被提交，並進行持續監控以偵測任何偏離。機密也必須從 Docker 映像檔與編譯後的二進位檔等其他構件中移除。機密必須一律使用業界公認的標準加密。機密在檔案系統、保管庫（vault）或類似儲存空間中靜態存放時必須加密；然而，也必須確保這些機密不會因在 CI/CD pipeline 中被使用，而以明文被揭露或留存。例如，機密不得被印到主控台、被記錄到日誌，或儲存在系統的指令歷史檔案中（例如 `~/.bash-history`）。可使用 [HashiCorp Vault](https://www.hashicorp.com/products/vault)、[AWS Secrets Manager](https://aws.amazon.com/secrets-manager/)、[AKeyless](https://www.akeyless.io/) 或 [CyberArk](https://www.cyberark.com/) 等第三方解決方案達成此目的。

其次，必須採取步驟，降低機密以攻擊者可用的格式被竊取時的衝擊。使用臨時憑證或 OTP 是降低衝擊的一種方法。此外，可以施加以 IP 為基礎或其他限制，使得即使是有效的憑證，在不滿足這些額外要求時也無法存取資源。下方的[最小權限](#least-privilege)與[身分生命週期管理](#identity-lifecycle-management)章節，提供了緩解機密遭竊相關風險之技術的進一步指引。

關於安全管理機密的更多指引，請參閱 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)。

#### 機密應該放在哪裡？

部署應用程式時，請依據環境的隔離與生命週期需求，選擇機密的交付模式：

##### 作為 CI/CD 工具的一部分

當機密屬於 CI/CD 工具的一部分時（例如 GitHub secrets、GitLab repository secrets、Azure DevOps variable groups 或 Jenkins credentials），它們會暴露給 pipeline 工作與專案維護者。使用儲存在工具中的機密時：

- **限制爆炸半徑**：避免在 CI/CD 變數中儲存高價值、長期有效或範圍廣泛的憑證；絕不要在管理使用者之間共用憑證。
- **審查存取權限**：隨時掌握哪些使用者與角色可以檢視或修改所儲存的機密，並定期審查這些權限。
- **防止 fork 洩漏**：驗證儲存庫的 fork 或複製的工作定義不會暴露或複製已儲存的機密。
- **定期輪替**：為保存在 CI/CD 工具內的機密建立明確的輪替時程。
- **記錄已儲存的機密**：維護文件說明哪些機密儲存為 CI/CD 工具的一部分，包括其用途與負責人，以簡化稽核與日後的遷移。

##### 儲存在機密管理系統中

Pipeline 可以從專用的機密管理器動態取得憑證（請參閱 Cloud Secrets Management Cheat Sheet 中的[選擇機密管理服務](Cloud_Secrets_Management_Cheat_Sheet.md#choosing-a-secret-management-service)）。將 pipeline 與外部機密管理器整合時：

- **避免靜態的引導（bootstrap）憑證**：當 CI/CD 平台與機密儲存庫都支援時，使用短效的 OpenID Connect（OIDC）權杖與工作負載身分聯合（workload identity federation）來驗證 pipeline runner（請參閱 [Workload Identity Federation Cheat Sheet](Workload_Identity_Federation_Cheat_Sheet.md)），以 pipeline 簽署的 ID 權杖向目標機密儲存庫或雲端供應商交換短效憑證。這可從 CI/CD 平台中消除靜態的雲端存取金鑰。
- **將聯合與機密存取分開**：權杖交換確立的是工作負載的身分，但不會自動授予對機密的存取權。請將交換 OIDC 權杖或模擬（impersonate）身分的權限，與為目前建置或部署階段存取特定機密所需的、各自獨立的最小權限分開。如[最小權限](#least-privilege)所述，嚴格將 CI/CD 服務帳號的範圍限制在所需的機密或部署目標。
- **強制執行以工作為範圍的時效性**：發放具有短存活時間（time-to-live，TTL）租約的臨時、動態憑證，而不是長期有效的部署憑證，這可縮短其暴露時間窗，也讓濫用更容易被發現。停止 runner 或完成建置本身並不會撤銷已發放的憑證；憑證會依其設定的[租約 TTL](https://developer.hashicorp.com/vault/docs/concepts/lease)到期，或必須在不再需要時被明確撤銷。
- **保留呼叫者歸屬**：確保從 CI/CD pipeline 對機密管理器的請求，能歸屬到發起該次 pipeline 執行的特定使用者、工作觸發者或 commit，例如在權杖聲明（claims）或憑證中傳遞觸發的使用者、工作流程身分或工作建立者。定期驗證這些歸屬對應關係。

##### 完全不經過 CI/CD

建議的做法是完全避免讓應用程式的執行階段機密經過 CI/CD pipeline。Pipeline 以平台身分（例如 Kubernetes 服務帳號或雲端 IAM 角色）部署應用程式，而已部署的服務在執行階段直接從機密管理器取得自己的機密。這使建置基礎架構與正式環境應用程式的機密脫鉤。

#### Pipeline 產生的機密

當 pipeline 在部署期間產生機密時，可以將它們直接註冊到機密管理器，或將以非對稱方式加密的機密提交到 Git（GitOps 模式）。例如，使用 [Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets#sealed-secrets-for-kubernetes) 時，`kubeseal` CLI 會使用叢集的公鑰，將 Kubernetes Secret 加密成 `SealedSecret` 自訂資源。加密後的資源被提交到 Git，叢集內的 Sealed Secrets 控制器則使用其私鑰解密該資源，並建立標準的 Kubernetes Secret。在 GitOps 工作流程中，請使用各環境專屬的金鑰加密機密，使得只有指定環境的控制器能解密它們。任何由 pipeline 產生的機密，都必須使用密碼學安全的隨機產生方式與適當的金鑰長度。

[Sealed Secrets 以 RSA-OAEP 包裝其 AES-256-GCM 工作階段金鑰](https://github.com/bitnami/sealed-secrets/blob/main/docs/developer/crypto.md)。請將 Git 歷史中的密文視為長期存在：任何擁有 clone 的人都可以保留它以供日後解密。請限制儲存庫的讀取權限，並輪替底層機密，包括在舊 commit 中仍然有效的憑證。

#### 機密存取的日誌與紀錄

請定義安全警報規則，以偵測對機密的未授權存取或企圖外洩，例如異常的機密擷取、非預期的對外網路請求，或企圖將機密傾印到日誌中。請依事件調查需求與適用的法律或法規合規要求，訂定 CI/CD 稽核日誌的保存期限。關於一般的 pipeline 日誌設定，請參閱[可見度與監控](#visibility-and-monitoring)。

### 最小權限

最小權限（Least privilege），[NIST](https://csrc.nist.gov/glossary/term/least_privilege) 的定義為：

> 一項原則，主張安全架構的設計，應使每個實體僅被授予該實體履行其功能所需的最少系統資源與授權。

在 CI/CD 環境的情境中，這項原則至少應套用於三個主要領域：pipeline 步驟中用來存取外部資源的機密、某個 pipeline 或步驟對 CI/CD 平台中所設定之其他資源所擁有的存取權（[OWASP pipeline-based access controls](https://owasp.github.io/www-project-top-10-ci-cd-security-risks/CICD-SEC-05-Insufficient-PBAC)），以及執行 pipeline 的作業系統使用者的權限。

無論具體應用為何，一般性的指引不變：存取必須有正當理由，而非想當然耳。應採取「預設拒絕」的心態。Pipeline 中使用的任何身分，都必須只被指派完成其工作所需的最低權限。例如，如果 pipeline 必須存取某個 AWS 服務才能完成其任務，該 pipeline 所用的 AWS 憑證就只能對其完成任務所需的特定服務與資源執行特定操作。同樣地，跨 pipeline 共用憑證應降到最低；特別是，不應在敏感度或價值不同的 pipeline 之間共用。如果 pipeline A 不需要存取 pipeline B 所需的相同機密，理想上就不應共用。最後，負責執行 pipeline 的作業系統帳號不應擁有 root 或同等的權限；這有助於在遭入侵時降低衝擊。

### 身分生命週期管理

雖然妥善的機密管理與最小權限原則的運用，是安全 IAM 所必需的，但它們並不充分。必須審慎管理身分從建立到取消佈建（deprovisioning）的整個生命週期，以降低 CI/CD 與其他環境的風險。

在身分管理的初始或「加入者（Joiner）」階段（如 [ILM Playbook](https://www.idmanagement.gov/playbooks/ilm/) 所定義），需考慮的事項包括：使用集中式 IdP 而非允許本機帳號、禁止共用帳號、禁止身分自行佈建，以及只允許網域由負責該 CI/CD 環境之組織所控制的電子郵件帳號（[OWASP CI/CD identity and access management](https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-02-Inadequate-Identity-And-Access-Management)）。一旦完成佈建，身分必須被追蹤、維護，並在必要時取消佈建。在複雜的分散式 CI/CD 環境中，特別需要注意的是確保維護一份準確、全面且最新的身分清冊。這份清冊的格式可依組織需求而異，但除了身分本身之外，建議的欄位包括身分擁有者或負責人、身分提供者、最後使用時間、最後更新時間、已授予的權限，以及該身分實際使用的權限。這樣的清冊有助於輕易找出可能權限過大、或可考慮取消佈建的身分。不可忽視妥善的身分維護；「被遺忘」的身分，可能就是攻擊者入侵 CI/CD 系統的途徑。

## 管理第三方程式碼

部分由於 SolarWinds 等備受矚目的入侵事件，軟體供應鏈安全的概念近年來受到越來越多關注。在 CI/CD 的情境中，這個問題尤其迫切，因為這類環境以多種方式與第三方程式碼互動。下文將討論其中兩個互動領域：在 pipeline 中執行的專案所使用的相依套件，以及與 CI/CD 系統本身整合的第三方整合與外掛。

### 相依套件管理

使用具有已知漏洞的第三方套件是軟體工程中眾所周知的問題，也已開發出許多工具來處理。在 CI/CD 的情境中，自動化使用 SCA 及類似工具，實際上可協助改善這方面的安全。然而，CI/CD 環境本身容易受到另一種相關的風險影響：相依鏈濫用（dependency chain abuse）。

相依鏈濫用涉及利用系統相依鏈與相依性解析流程中的缺陷；成功的攻擊可能導致執行來自攻擊者控制套件的惡意程式碼。相依鏈本身指的是軟體解決方案運作所需的一組套件，包括內部、直接第三方，以及傳遞性相依套件。攻擊者可透過[相依性混淆](https://fossa.com/blog/dependency-confusion-understanding-preventing-attacks/)、[typosquatting](https://blog.gitguardian.com/protecting-your-software-supply-chain-understanding-typosquatting-and-dependency-confusion-attacks/)，或接管合法套件維護者的帳號等方法，利用這條相依鏈。相依鏈濫用攻擊可能相當複雜，因此全面的防禦也相應複雜；然而，基本的緩解措施相當直接。

緩解技術在 SDLC 中很早就開始，遠在 CI/CD pipeline 開始執行之前。專案的套件管理技術（例如 npm）應被設定為確保相依性參照是不可變的（CISA et al. 2022）。應進行版本鎖定（version pinning），所選擇鎖定的版本必須是已知有效且安全的，而且系統所下載之任何套件的完整性，都應透過將其雜湊值或校驗和與已知良好的鎖定套件雜湊值比對來驗證。達成此目的的確切程序會依專案的底層技術而異，但一般而言，版本鎖定與雜湊驗證都可透過平台的「lock」或類似檔案（即 [package-lock.json](https://docs.npmjs.com/cli/v7/configuring-npm/package-lock-json) 或 [Pipfile.lock](https://pipenv.pypa.io/en/latest/pipfile.html)）進行。請記得[強制使用 lockfile](https://cheatsheetseries.owasp.org/cheatsheets/NPM_Security_Cheat_Sheet.html#2-enforce-the-lockfile)。可能時優先使用私有儲存庫，並將套件管理器設定為只使用單一私有 feed（[Microsoft 的 feed 設定指引](https://learn.microsoft.com/azure/devops/artifacts/concepts/best-practices)）。對於私有套件，請善用[範圍化 NPM 套件（scoped NPM packages）](https://docs.npmjs.com/cli/v10/using-npm/scope)、[NuGet 套件的 ID 前綴](https://learn.microsoft.com/en-us/nuget/nuget-org/id-prefix-reservation)，或類似功能，以降低相依性混淆的風險。最後，無論使用何種平台，都要確保控制這些設定的檔案（例如 node 環境中的 `.npmrc`）已提交到原始碼控制，並可在 CI/CD 環境中存取。

### 外掛與整合管理

大多數 CI/CD 平台都可透過外掛或其他第三方整合來擴充。雖然這些擴充功能能帶來許多好處，包括可能改善系統的安全能力，它們也增加了攻擊面。這並不是說外掛必然應被禁止；而是必須單純地考慮風險，並將其降低到可接受的程度。

安裝外掛或與第三方服務整合，應與取得任何軟體一樣對待。這些工具往往容易安裝與設定，但這並不表示它們的安裝與使用就可以不受管理。必須落實最小權限，確保只有一小群使用者擁有擴充 CI/CD 平台所需的權限。此外，這類擴充功能在安裝前必須經過審查。需要考慮的問題，與取得任何軟體前應該詢問的問題相當：

- 該供應商是否為受認可且受尊敬的開發者或公司？
- 該供應商在應用程式安全方面的歷史是良好還是不佳？
- 該特定外掛或整合端點有多受歡迎？
- 該外掛或整合是否有持續維護？
- 該擴充功能是否需要可能降低安全性的設定變更（例如開放額外的連接埠）？
- 組織是否具備妥善設定與維護該產品所需的經驗與資源？

在外掛或其他整合獲得核准後，必須將其納入組織的組態管理流程。必須讓軟體保持最新，特別是任何釋出的安全修補。也必須持續審視該擴充功能的價值；如果不再需要，就應移除該擴充功能。

## 完整性保證

CI/CD 攻擊通常需要攻擊者把自己插入 pipeline 的正常流程，並修改一個或多個步驟的輸入及／或輸出。因此，完整性驗證是降低 CI/CD 環境風險的重要方法。

如同許多其他防禦行動，與完整性相關的控制措施從 SDLC 早期就開始實施。如前所述，SCM 應要求 commit 在程式碼可被合併之前必須簽章。此外，如[相依套件管理](#dependency-management)所討論，套件管理平台應設定為使用雜湊或類似機制來驗證套件的完整性。也應採用程式碼簽章；可使用 [Sigstore](https://www.sigstore.dev/) 或 [Signserver](https://www.signserver.org/) 等技術達成此目的。然而，必須注意程式碼簽章與相關技術並非安全的絕對保證；程式碼簽章流程本身也可能遭到利用。關於保護程式碼簽章流程的更多指引，請參閱 [NIST 的 Security Considerations for Code Signing](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.01262018.pdf)。最後，整合 [in-toto.to](https://in-toto.io/) 框架或類似工具，可進一步協助提升 CI/CD 環境內的完整性。變更簽章演算法時，請遵循[程式碼簽章指引](Software_Supply_Chain_Security_Cheat_Sheet.md#enforce-code-signing)。

## 可見度與監控

CI/CD 環境可能很複雜，對開發人員而言往往像個不透明的黑盒子。然而，對這些系統的可見度，對於偵測潛在攻擊、更了解自己的風險態勢，以及偵測並修補漏洞都至關重要。雖然其價值常被低估，日誌紀錄與日誌分析對於提供 CI/CD 系統的可見度至關重要。

提高 CI/CD 可見度的第一步，是確保 CI/CD 環境內的日誌設定符合組織的日誌管理政策。除了遵守內部政策之外，也要將系統設定為以 JSON 或 syslog 等容易剖析的格式記錄資料。請審慎考慮需要記錄哪些內容、以何種詳細程度記錄。雖然適當的日誌紀錄應能讓人端到端地看見 pipeline，但日誌並非越多越好。不僅必須考慮與日誌相關的儲存成本，也要注意避免記錄任何敏感資料。例如，大多數與驗證相關的事件很可能都應被記錄。然而，絕不應記錄明文密碼、驗證權杖、API 金鑰或類似的機密。

一旦定義了適當的日誌策略並完成必要的設定，就可以開始利用這些日誌來降低風險。將彙整後的日誌傳送到集中式日誌管理系統，或者更理想的是傳送到 SIEM，是實現日誌價值的第一步。如果使用 SIEM，警報應審慎設定並定期調整，以便對異常與潛在攻擊提供及時的警報。確切的設定會依 CI/CD 環境、SIEM 平台及其他因素而有很大差異。關於在 ELK Stack（一個熱門的 SIEM 平台）情境下 CI/CD 可觀測性的概觀，請參閱這篇[文章](https://www.elastic.co/guide/en/observability/current/ci-cd-observability.html#ci-cd-developers)，或參考[這篇文章](https://dzone.com/articles/jenkins-log-monitoring-with-elk)，了解另一種可輕易調整以適用多種 CI/CD 環境的做法。請記住，SIEM 警報在偵測 CI/CD 攻擊時絕不會是 100% 準確的。誤報與漏報都會發生。不應毫無疑問地信賴這類平台，但它們確實提供了對 CI/CD 環境的重要可見度，並且在經過周全設定後，可作為重要的警報系統。

## 參考資料

- [CISA, NSA, and ODNI: Securing the Software Supply Chain - Recommended Practices for Developers](https://www.cisa.gov/sites/default/files/publications/ESF_SECURING_THE_SOFTWARE_SUPPLY_CHAIN_DEVELOPERS.PDF)
- [NIST: Security Considerations for Code Signing](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.01262018.pdf)
