# 工作負載身分聯邦（Workload Identity Federation）Cheat Sheet

## 簡介

在持續整合與持續部署（CI/CD）中，若兩邊平台都支援，請使用工作負載身分聯邦，而不要儲存長效的雲端憑證。本 Cheat Sheet 涵蓋用於部署作業的 OpenID Connect（OIDC）聯邦。如 [GitHub 的 OIDC 概觀](https://docs.github.com/en/actions/concepts/security/openid-connect)所述，它讓管線不必保存可重複使用的雲端金鑰。無法被取代的機密，請透過[機密管理 Cheat Sheet](Secrets_Management_Cheat_Sheet.md)來管理。

聯邦機制不會讓遭入侵的作業變得可信。在已授權作業中執行的程式碼，可以使用該作業的身分與憑證。請讓不受信任的 pull request 程式碼遠離能取得正式環境存取權的作業；請套用 [CI/CD 安全 Cheat Sheet](CI_CD_Security_Cheat_Sheet.md)，適用時也請套用 [GitHub Actions 安全 Cheat Sheet](GitHub_Actions_Security_Cheat_Sheet.md)。請參閱 GitHub 對[遭入侵 runner 風險](https://docs.github.com/en/actions/concepts/security/compromised-runners)的說明。

## 理解信任邊界

CI/CD 平台會簽發一個描述該作業的已簽章 OIDC 權杖。作業將它出示給雲端供應商，供應商依已設定的信任政策驗證後，才會簽發臨時憑證。依供應商不同，這些憑證可能是存取權杖或臨時存取金鑰。請使用供應商支援的聯邦整合；不要在管線中自行實作權杖驗證器。請參閱 [Google Cloud 部署管線整合](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)。

僅依已設定的受信任簽發者驗證權杖，本身並不足以授權正式環境存取。兩種控制都要設定：

- **信任政策（Trust policy）：** 哪些外部工作負載可以取得憑證。
- **權限政策（Permissions policy）：** 這些憑證被授權使用哪些資源與操作。範圍很窄的信任政策，無法彌補管理員等級的部署角色。[AWS 區分了角色的信任政策與權限政策](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html)。

## 限制哪些作業受到信任

- 設定確切的受信任簽發者（`iss`）、預期的受眾（`aud`），以及允許的主體（`sub`）或等效的工作負載屬性。供應商除了這些限制外，還必須驗證簽章與權杖有效期間。請使用你的作業實際簽發的宣告（claims）與供應商文件記載的比對規則；例如 [Microsoft Entra 要求簽發者、主體與受眾的值必須相符](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation-considerations)。
- 將存取限制在預期的組織、儲存庫或專案，以及部署情境。僅信任共用的 CI/CD 簽發者，可能讓其他租戶也能通過。在支援時，優先使用不可變、不可重複使用的組織與儲存庫識別碼，而不是其他擁有者可能取得的名稱。[Google Cloud 記載了這些租戶限制與識別碼風險](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)。
- 只允許必要的分支、環境或工作流程。避免使用會讓所有儲存庫或所有作業情境都通過的萬用字元。請確認雲端供應商實際上能強制執行哪些宣告；宣告出現在權杖中，不代表它能當作政策條件使用。請遵循供應商的整合文件，例如 [GitHub 的 AWS OIDC 設定指引](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)。
- 對受信任的部署工作流程檔案之變更，要求進行審查；請參閱 [GitHub Actions 儲存庫強化指引](GitHub_Actions_Security_Cheat_Sheet.md#harden-repository-settings)。
- 信任某個部署環境時，要保護誰能使用它，以及哪些分支或標籤可以部署到該環境。對 GitHub Actions 而言，預設以環境為基礎的主體並不包含分支。請比對你的儲存庫所設定的主體格式，並透過環境保護或其他支援的條件來強制執行分支限制。請參閱 [GitHub OIDC 主體參考](https://docs.github.com/en/actions/reference/security/oidc)。

## 限制憑證暴露與權限

- 只授予部署所需的雲端操作與資源。正式與非正式環境使用不同的身分與信任規則。將聯邦設定與權限管理放在一般部署角色之外，避免遭入侵的作業擴大自己的存取權。請參閱 [Google Cloud 的聯邦安全實務](https://docs.cloud.google.com/iam/docs/best-practices-for-using-workload-identity-federation)。
- 只對需要雲端存取的作業啟用 OIDC 權杖請求。在 GitHub Actions 中，於作業層級設定 `id-token: write`；它允許請求權杖，本身並不授予雲端權限。請參閱 [GitHub 的 OIDC 權限要求](https://docs.github.com/en/actions/reference/security/oidc#workflow-permissions-for-the-requesting-the-oidc-token)。
- 在符合作業需求的前提下，請求供應商所支援的最短憑證效期。不要假設憑證會在作業結束或其 OIDC 權杖過期時失效：已簽發的雲端憑證有自己的效期。例如，[AWS 臨時憑證在到期前仍然有效，除非停用其存取權](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp_control-access_disable-perms.html)。
- 將 OIDC 權杖與已簽發的憑證都視為機密：不要印出、不要放進產物（artifact）或快取，也不要傳給無關的作業。確認遷移完成後，撤銷被取代的靜態金鑰並移除管線中的副本，避免它們繞過聯邦限制。請套用[機密管理的生命週期指引](Secrets_Management_Cheat_Sheet.md#27-secret-lifecycle)。

## 驗證與監控存取

在正式使用前，測試被允許的部署，並驗證未經授權的儲存庫、分支與作業情境無法取得正式環境憑證。確認已授權的作業無法存取其指派權限之外的資源。在信任政策、宣告格式或工作流程設定變更後，重複這些檢查。請使用平台記載的宣告（例如 [GitHub OIDC 參考](https://docs.github.com/en/actions/reference/security/oidc)）來挑選相關的測試案例。

啟用雲端稽核事件，涵蓋權杖交換以及角色或服務帳戶的使用。檢查記錄了哪些身分欄位，並與 CI/CD 執行紀錄進行關聯；完整的工作流程歸因並非自動具備。例如，[Google Cloud 要求啟用相關的資料存取記錄，並選擇不含糊的主體對應](https://docs.cloud.google.com/iam/docs/best-practices-for-using-workload-identity-federation#enable-data-access-logs)。對非預期的身分，以及聯邦信任或權限的變更發出警示。

要準備好在作業遭入侵時，停止簽發新憑證並限制已簽發的憑證。僅移除信任關係，並不保證現有工作階段會停止運作。請遵循供應商的事件處理程序，例如[撤銷 AWS 角色工作階段權限](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_revoke-sessions.html)，並考量政策傳播的延遲。

## 參考資料

- [GitHub：OpenID Connect 參考](https://docs.github.com/en/actions/reference/security/oidc)
- [Google Cloud：搭配部署管線的工作負載身分聯邦](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
- [AWS：為 OpenID Connect 聯邦建立角色](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html)
