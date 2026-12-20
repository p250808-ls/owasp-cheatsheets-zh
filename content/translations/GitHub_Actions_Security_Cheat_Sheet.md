# GitHub Actions 安全 Cheat Sheet

## 簡介

本 Cheat Sheet 提供保護 GitHub Actions 工作流程的指引，主要針對公開的 GitHub 儲存庫。其主要目標是防止攻擊者控制的程式碼被執行，因為這可能導致以下結果。

- **機密外洩（Secrets exfiltration）。** CI/CD 管線經常使用長效憑證來存取外部服務（例如雲端供應商憑證或套件登錄庫的權杖）。這類機密可能透過遠端程式碼執行而被外洩（印到日誌、傳送到外部端點，或嵌入到產物中）。
- **具 `write` 權限的 `GITHUB_TOKEN` 遭入侵。** GitHub 會自動為每次工作流程執行提供一個短效的 `GITHUB_TOKEN`，其範圍限於該儲存庫並具有特定權限。若此權杖被授予 `write` 權限，而攻擊者能夠外洩或濫用該權杖，他們就可能修改儲存庫內容、建立或更改發行版本，或與其他 GitHub 資源互動。
- **GitHub Actions 快取投毒。** 工作流程可能在不同的工作流程執行之間重複使用快取資料。如果攻擊者能將惡意內容注入快取，而後續的工作流程（例如發行管線）還原並使用這個快取，被投毒的資料就可能在具特權的環境中被執行，進而可能損及已發布發行產物的完整性、在具特權的工作流程中取得程式碼執行能力，並竊取正式環境的機密。
- **錢包阻斷攻擊（Denial-of-wallet）。** CI/CD 管線經常與付費的外部服務整合，例如用於程式碼審查的 LLM。如果攻擊者能反覆觸發管線，或操縱輸入以最大化資源消耗，就可能導致失控的支出與財務衝擊。

## 將你的 CI/CD 管線視為關鍵的正式環境程式碼

由於 CI/CD 管線通常能存取敏感的憑證與功能／端點，它必須被視為關鍵資產，甚至可能比它所處理的原始碼更為關鍵。
因此必須套用安全軟體開發的最佳實務，包括（但不限於）：威脅建模、安全程式碼審查、安全驗證與滲透測試。

更深入的指引與建議實務，請參閱：

- [NIST「Strategies for the Integration of Software Supply Chain Security in DevSecOps CI/CD Pipeline」](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204D.pdf)；
- [OWASP CI/CD 安全 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/CI_CD_Security_Cheat_Sheet.html)；
- [OWASP 安全管線驗證標準（Secure Pipeline Verification Standard）](https://owasp.org/www-project-spvs)。

## 假設失敗會發生，並備妥事件回應計畫

假設入侵事件一定會發生，並為快速回應而設計。定義清楚的事件回應程序，包含角色、溝通與升級路徑。
透過公開的事後檢討報告，主動從其他事件中學習，持續改進（例如 [Trivy 事後檢討](https://github.com/aquasecurity/trivy/discussions/10462)、[Cline 事後檢討](https://cline.bot/blog/post-mortem-unauthorized-cline-cli-npm)）。

## 為 GitHub Actions 工作流程啟用靜態分析

> [!IMPORTANT]
> CodeQL 對 GitHub 上的開源儲存庫免費提供。
> 請確認你的儲存庫已啟用 CodeQL，且設定為掃描 GitHub Actions 工作流程檔案。
> CodeQL 可透過 GitHub UI 啟用，或在 `.github/workflows` 資料夾下加入工作流程檔案來啟用：
>
> - 若透過工作流程啟用，請確保工作流程中包含 `language: actions`。
> - 若透過 `Settings` → `Advanced Security` → `Code scanning` → `CodeQL analysis` 啟用，請確保 `GitHub Actions` 出現在 Languages 區段下。

- 若可用，請在你的儲存庫中啟用 [CodeQL](https://docs.github.com/en/code-security/reference/code-scanning/codeql/codeql-queries/actions-built-in-queries) 的 `actions` 掃描，以偵測 GitHub Actions 工作流程中的漏洞。此外，使用 [Zizmor](https://docs.zizmor.sh/) 作為縱深防禦。定期升級這些工具，因為新版本可能包含更新的偵測規則。
- 將這些工具設定為在每個相關的 pull request 上執行，並在合併前把它們標記為必要的狀態檢查。至少，在偵測到高風險或嚴重等級的問題時要阻擋合併。
- 以排程方式（例如每天）執行完整的工作流程掃描，並確保發現的問題被追蹤並隨時間獲得修復。
- 若需要在多個儲存庫中啟用掃描，請嘗試使用集中式的可重複使用工作流程或共用 action，來標準化安全實務（請參閱這個 [Grafana 範例](https://github.com/grafana/shared-workflows/blob/main/.github/workflows/reusable-zizmor.yml)）。

## 強化儲存庫設定

> [!IMPORTANT]
> 請注意，`Require approval for first-time contributors` 設定存在安全風險，因為攻擊者可以先提交一個看起來合法的 pull request
> （例如修正錯字）來取得信任，之後再提交引入惡意變更的後續 PR，而這些變更會在 CI 中被執行，不需要進一步核准。

- 在儲存庫設定中啟用 `Require approval for all external contributors` 設定。這可確保由 fork 的 pull request（亦即非儲存庫或組織成員的使用者）所觸發的工作流程不會自動執行，因而防止不受信任的程式碼被執行。
- 在儲存庫設定中，將預設的 `GITHUB_TOKEN` 權限限制為 `Read repository contents and packages permissions`。如有需要，在工作流程檔案中明確授予額外權限。
- 強制執行嚴格的分支保護規則。設定分支保護，要求在合併到受保護分支之前，必須有 pull request 審查、狀態檢查、已簽章的提交（signed commits），以及 `CODEOWNERS` 核准。像 [OpenSSF Scorecard](https://github.com/ossf/scorecard-action) 這類工具，可協助稽核這些設定。
- 透過[儲存庫規則集（repository rulesets）](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#require-workflows-to-pass-before-merging)，要求工作流程在合併前通過，以在程式碼合併之前強制執行組織或企業層級的要求，例如檢查必要的標籤，或驗證提交訊息。

## 限制 GitHub 託管 runner 的外送流量

使用解決方案（例如 [Harden-Runner](https://github.com/step-security/harden-runner)）來監控並限制 GitHub 託管 runner 的外送流量，以防止機密外洩。

## 謹慎使用自行託管的 runner

自行託管的 runner 通常能存取內部網路，並可能快取憑證、機密或儲存內部資料。
由於它們在設計上就會執行任意程式碼，攻擊者可以利用它們建立持續的遠端存取並外洩機密。
一般而言，絕不要將自行託管的 runner 用於公開儲存庫，因為任何人都能 fork 該儲存庫並開啟 pull request，進而可能在你的 runner 上執行程式碼。

如果你對公開儲存庫使用自行託管的 runner：

- 啟用自行託管的 runner 時，使用標準的安全軟體開發最佳實務（威脅建模、安全程式碼審查、安全驗證、滲透測試、修補與強化）。
- 使用 `Require approval for all external contributors` 選項，審查提議的變更，並對所有外部貢獻者手動核准每一次工作流程執行。
- 使用短暫存在的（ephemeral）runner（例如以容器為基礎的 runner），並在每次作業執行後銷毀 runner 環境，以防止持久化。
- 不要在 runner 機器上儲存敏感資料，因為任何能叫用工作流程的使用者都能存取 runner 環境。
- 限制 runner 的網路存取，並避免讓自行託管的 runner 存取敏感的基礎設施。

## 使用 runner 群組與標籤區隔 runner

使用 [runner 群組](https://docs.github.com/en/actions/concepts/runners/runner-groups)與[標籤](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/apply-labels)，將高權限的 runner 與低權限的 runner 分開。高權限的 runner 可能存取敏感資源，而低權限的 runner 不應如此。

這種區隔讓你能更細緻地控制[哪些儲存庫可以存取某個 runner 群組](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/manage-access#changing-which-repositories-can-access-a-runner-group)，以及哪些工作流程可以指定特定的 runner，降低遭入侵或設定錯誤的工作流程取得敏感資源的風險。

例如，可考慮建立：

- 一個用於容器映像檔建置 runner 的 runner 群組，僅限於需要這些權限的儲存庫。
- 一個用於可存取受限網路之 runner 的 runner 群組。
- 一個獨立的 runner 群組，用於 lint 與靜態分析等低權限任務，供不含機密、或機密被隔離在獨立環境中的儲存庫使用。

## 維護經過審核的共用工作流程與 action

如果你需要支援多個儲存庫，請建立一個集中的儲存庫，存放經過精選、通過安全審查的工作流程／action，並在其他儲存庫中重複使用。

實際範例請參閱 [grafana/shared-workflows](https://github.com/grafana/shared-workflows)。

## 防止產物投毒

產物投毒發生於惡意或不受信任的內容被引入建置產物時，通常是透過共用快取或先前儲存的相依套件
（[GitHub Actions 快取投毒](https://adnanthekhan.com/2024/05/06/the-monsters-in-your-build-cache-github-actions-cache-poisoning)）。
這可能損及已發布軟體的完整性，或導致正式環境機密外洩。
為降低此風險，請在發行或發布的工作流程中停用所有形式的快取，以避免重複使用可能已遭入侵的產物，或外洩正式環境的機密。

## 小心在 CI/CD 管線中執行的 AI 助理

有時 AI 助理會直接用於工作流程中，例如審查 pull request 或對提交的 issue 進行分流。
這會帶來提示詞注入攻擊的風險，即惡意輸入操縱 AI 助理的行為。如果執行 AI 助理的工作流程可存取機密，或具有 `write` 權限的 `GITHUB_TOKEN`，且能被不受信任的使用者（例如任何 GitHub 帳號）觸發，就可能導致機密外洩或未經授權的動作。
一個真實案例是[「clinejection」攻擊](https://adnanthekhan.com/posts/clinejection/)。

為緩解潛在攻擊，請限制 AI 助理的能力，只啟用執行任務所需的最少工具與動作。

## 撰寫安全的 GitHub 工作流程

本節包含一些建議。一般而言，靜態程式碼分析器（CodeQL、Zizmor）應該會回報這類問題。

### 避免危險的觸發條件

#### 避免使用 `pull_request_target` 觸發條件

由 `pull_request_target` 觸發的工作流程，會在基底（目標）儲存庫的環境中執行，並能存取具 `write` 權限的 `GITHUB_TOKEN`，以及該工作流程可用的 GitHub 機密。
如果來自 PR 的不受信任程式碼被簽出並使用，就可能導致程式碼執行。
有一些常見的模式，例如不簽出不受信任程式碼的標籤工作流程，但一般而言，請盡量避免 `pull_request_target` 觸發條件。

> [!IMPORTANT]
> 絕不要在這個環境中簽出（透過 `actions/checkout` 或 GitHub CLI）並執行不受信任的程式碼。

#### 避免使用 `workflow_run` 觸發條件

`workflow_run` 觸發條件會根據其他工作流程的執行來自動化任務，並可能授予對具 `write` 權限的 `GITHUB_TOKEN` 與 GitHub 機密的存取權。
攻擊者可以透過 pull request 修改觸發端的工作流程，並使具特權的工作流程被執行。
即使初始的工作流程沒有特權，被觸發的工作流程也可能以較高的權限執行，從而造成權限提升。
此外，攻擊者可以利用產物投毒，注入惡意檔案，供下游工作流程在未經驗證的情況下使用，進而可能導致程式碼執行。
如果你需要實作工作流程鏈，請改用 `workflow_call` 搭配可重複使用的工作流程。

#### 謹慎使用 `issue_comment` 觸發條件

這個觸發條件可以針對 issue 或 pull request 上的留言，自動化執行工作流程（例如端對端測試），並可能授予對具 `write` 權限的 `GITHUB_TOKEN` 與 GitHub 機密的存取權。
其實作可能引入檢查時間到使用時間（Time-of-Check to Time-of-Use，TOCTOU）的問題，即攻擊者可以在留言核准與工作流程執行之間修改 pull request，以執行惡意程式碼。
此外，這個觸發條件可能繞過 pull request 的核准機制，讓攻擊者在未經適當審查的情況下執行工作流程。

要保護使用 `issue_comment` 觸發條件的實作：

1. 檢查觸發的行為者是否符合授權條件，例如僅在由特定 GitHub 組織的受信任成員觸發時，才允許工作流程執行。
2. 在觸發工作流程的留言中使用提交 SHA：不要使用 `/ok-to-test` 留言，而是設計工作流程接受 `/ok-to-test(<trusted_sha_commit>)`，並且只簽出由授權行為者提交的 `<trusted_sha_commit>` 中的程式碼。這有助於緩解不受信任程式碼被簽出與執行的情況。

或者，可考慮以標籤式的觸發條件取代 `issue_comment` 觸發條件。
當使用 `pull_request` 觸發條件搭配 labeled 事件時，`github.event.pull_request.head.sha` 包含該 pull request 的最新提交 SHA。
具有[分流（triage）存取權的使用者可以套用標籤](https://docs.github.com/en/issues/using-labels-and-milestones-to-track-work/managing-labels#applying-a-label)。請驗證套用觸發工作流程之標籤的行為者是否被授權執行該操作；有權套用標籤，並不代表該提交已經過審查。
套用標籤並不會提升工作流程的權限。對於來自公開儲存庫 fork 的 pull request，`pull_request` 工作流程仍然只會收到唯讀的 `GITHUB_TOKEN`，且沒有其他機密，如 [GitHub 對 fork 工作流程的限制](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflows-in-forked-repositories)所述。
在審查提議的程式碼之後，簽出可透過 `github.event.pull_request.head.sha` 取得的確切提交 SHA，它反映套用標籤當時 pull request 的狀態。不要把標籤視為對後續提交的核准。

> [!IMPORTANT]
> 一般而言，絕不要使用可變的參照（例如 pull request 編號或分支名稱）來簽出程式碼 - 一律使用不可變的參照，例如完整的提交 SHA。

### 安全地使用第三方 GitHub Actions 與可重複使用的工作流程

#### 謹慎使用第三方 action

一般而言，盡量減少第三方 action 的使用，例如在可能時，在你的工作流程中使用 GitHub API 來實作所需的邏輯。

使用第三方 action 時，要驗證其來源、確認作者可信且持續活躍，並確保有多位活躍的貢獻者。
檢查程式碼是否穩定且可安全使用，並且該 action 不需要不必要的權限。

#### 一律以提交雜湊值固定所有 action 與可重複使用工作流程的版本，並檢查冒牌提交（impostor commit）

檢查所使用的提交是否屬於指定的組織／儲存庫。這可防止相依性混淆攻擊，因為目前 GitHub 會解析提交 SHA，
找到相符的物件並執行它，而不論它源自哪個 fork。這項檢查可以用 Zizmor 的 `impostor-commit` [規則](https://docs.zizmor.sh/audits/#impostor-commit)自動化。

#### 使用工作流程相依性鎖定檔來固定 action 相依項

作為把提交 SHA 寫進工作流程檔案的替代方案，請使用[工作流程相依性鎖定檔](https://docs.github.com/actions/concepts/security/workflow-dependency-lockfiles)。[`gh actions-lock`](https://github.com/github/gh-actions-lock) 擴充功能會產生 `.github/workflows/actions.lock`，它記錄每個 action 參照所解析到的確切提交，包括遞移相依項（你的 action 所使用的 action）。工作流程保留易讀的標籤參照，但每次執行都使用鎖定的提交，即使標籤已移動也一樣。

- 在執行階段，GitHub 會拒絕僅存在於 fork 中、或已無法從其記錄的標籤或分支到達的鎖定提交。這也能阻擋已鎖定 action 的冒牌提交。
- 鎖定檔**不會**固定可重複使用的工作流程呼叫（`jobs.<job_id>.uses`）。請持續以完整的提交 SHA 固定這些呼叫。
- 鎖定檔只控制哪些 action 程式碼會執行。它不涵蓋輸入、機密或 runner 映像檔，也不會告訴你某個相依項是否安全。請在鎖定一個 action 之前先審查它。
- 在企業、組織或儲存庫層級，以 **Require lockfile** 政策強制採用，並在鎖定檔過期時讓 CI 失敗。Dependabot 會在其版本更新 pull request 中更新鎖定檔的條目（[GitHub 變更記錄](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/)）。

#### 使用自動化的相依性更新工具

- 使用 Dependabot 或 Renovate 等工具，讓第三方 GitHub Actions 保持最新。
- 在相依套件發布與採用之間設定延遲（例如幾天）。這有助於避免立即拉入剛發布的惡意或已遭入侵的版本，讓社群有時間偵測並回報問題。要設定這點，Dependabot 有 `cooldown` [旗標](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference#cooldown)，Renovate 有 `minimumReleaseAge` [旗標](https://docs.renovatebot.com/key-concepts/minimum-release-age/)。

### 將 `GITHUB_TOKEN` 權限降到最低

一律在工作流程層級設定 `permissions: {}`，預設停用所有權限。然後只在作業層級授予所需的特定權限。

### 對關鍵環境的部署或發布要求核准

使用具有必要核准規則的 [GitHub 環境](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)。定義一份授權帳號清單，這些帳號必須在工作流程執行之前，手動核准對正式環境或其他關鍵環境的部署。

### 清理使用者輸入

攻擊者可能透過情境（例如透過 PR 標題）提交惡意酬載，導致遠端執行。
為防止注入，一律使用[中介環境變數](https://docs.github.com/en/actions/reference/security/secure-use#good-practices-for-mitigating-script-injection-attacks)，將任何情境傳入 `run:` 與類似的程式碼執行區塊。
雖然某些輸入情境看起來相對安全，但為了一致性與安全性，最好始終遵循這種做法。

### 保護工作流程中使用的機密

#### 盡量從工作流程中消除所有靜態憑證

盡量消除工作流程中使用的所有靜態憑證（例如個人存取權杖、靜態雲端金鑰）。遷移到以 OIDC 為基礎的短效驗證權杖（「Trusted publishing」）。
目前，許多主要的登錄庫與雲端供應商都[支援](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments)這項功能。
關於雲端部署的信任限制與憑證處理，請參閱[工作負載身分聯邦 Cheat Sheet](Workload_Identity_Federation_Cheat_Sheet.md)。

#### 安全地處理靜態憑證（若無法避免消除）

如果無法完全消除：

- 絕不要在工作流程檔案中寫死機密。
- 在步驟層級傳遞機密，而不是作業層級。
- 優先使用[環境層級的機密](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)，這類機密只有在作業指定特定環境時才可存取。
- 定期輪替機密。

#### 在重複使用工作流程時消除 `secrets: inherit`

叫用可重複使用的工作流程時，`secrets: inherit` 會傳遞呼叫端工作流程可用的所有機密，包括被呼叫的工作流程可能不需要的機密。請[明確地只傳遞所需的機密](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows#using-inputs-and-secrets-in-a-reusable-workflow)。
同時也要檢視可重複使用工作流程內某個作業所選擇的任何 `environment`：GitHub 的文件指出，該處會使用環境的機密，且可能覆寫呼叫端所傳遞的機密。明確的呼叫端機密對應，並不會移除這個獨立的存取來源。

#### 遮罩敏感資料

使用 `::add-mask::{value}` 遮罩所有不是 GitHub 機密的敏感資訊。
遮罩某個值，可防止該字串或變數被印在日誌中

#### 使用機密掃描工具

在 pre-commit 與 pull request 階段都實作機密掃描，以防止敏感資料意外暴露在儲存庫中：

- 在本機執行機密掃描（例如透過 pre-commit hook），在程式碼提交前就發現問題。
- 在 pull request 中強制執行掃描，在合併前偵測並阻擋任何洩漏的機密。
- 在偵測到潛在機密時自動讓檢查失敗，確保在繼續之前先完成修復。

#### `actions/checkout` 應搭配 `persist-credentials: false` 使用

除非 git 操作需要，否則 `actions/checkout` 應搭配 `persist-credentials: false` 使用。
這可防止 Git 憑證被持久化到工作流程的環境中，降低工作流程遭入侵時憑證暴露的風險。

## 參考資料

- [GitHub Actions：安全使用參考](https://docs.github.com/en/actions/reference/security/secure-use)
- [GitHub Actions：OpenID Connect](https://docs.github.com/en/actions/concepts/security/openid-connect)
