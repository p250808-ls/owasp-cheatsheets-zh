# 雲端機密管理 Cheat Sheet

## 簡介

雲端供應商提供受管理的機密（secrets）服務，例如 [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)、[Google Cloud Secret Manager](https://cloud.google.com/secret-manager/docs) 與 [Azure Key Vault](https://learn.microsoft.com/en-us/azure/key-vault/general/overview)，這些服務與平台的身分與存取管理（IAM）及稽核日誌整合。本 cheat sheet 涵蓋雲端機密的四個主題：

- 選擇機密管理服務
- 信封加密與用戶端加密
- 身分與存取管理（IAM）
- API 限制

關於機密生命週期、輪替、稽核與事件應變的一般指引，請參考 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)。關於管線（pipeline）機密，請參考 [CI/CD Security Cheat Sheet](CI_CD_Security_Cheat_Sheet.md)。

## 選擇機密管理服務

在雲端環境中選擇機密管理方案時，應優先採用專用的機密管理服務，而非通用的組態儲存區。需要評估並要求的主要能力：

- **細緻的存取控制**：支援細粒度、最小權限的 IAM 政策，其範圍限定於個別機密或機密版本，而非整個帳號的存取權。
- **自動輪替支援**：原生的生命週期掛鉤（hook）或與自動化函式整合，以定期及依需求輪替憑證，並支援分階段或雙憑證的輪替模式，以將服務中斷降到最低。適用時優先採用供應商原生的輪替。若需要自訂輪替函式，應確保該函式的特權執行角色只能由該輪替函式來擔任（assume）。
- **強大的靜態與傳輸中加密**：所有 API 通訊都強制使用 TLS，並提供穩固的靜態加密，包括在政策要求由組織掌控根金鑰時，支援客戶管理金鑰（customer-managed keys，CMK）。
- **集中式稽核日誌**：完整記錄機密的建立、讀取、修改與存取嘗試，並與組織的稽核軌跡及告警整合。
- **版本追蹤與復原能力**：支援機密版本管理，以便安全地部署與輪替憑證，並提供回滾與復原選項，以防止意外的資料遺失。

### 雲端供應商原生服務

主要雲端供應商都提供原生的受管理機密服務，設計上可直接與其平台的身分與存取管理（IAM）及集中式稽核日誌基礎設施整合。主要在單一雲端供應商內運作時，使用這些原生服務，相較於自行營運自管的 vault 實例，有助於降低營運複雜度。然而，原生服務在功能集、加密模型與自動化支援上各有不同。團隊應依自身的安全與營運需求評估各供應商的產品，並區分專用的機密管理工具與可能缺乏內建輪替或預設加密的通用組態儲存區：

- **Amazon Web Services（AWS）**：[AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) 提供專用的機密儲存、細粒度的 IAM 範圍限定，以及自動輪替（請見 [AWS Secrets Manager 最佳實務](https://docs.aws.amazon.com/secretsmanager/latest/userguide/best-practices.html)），與用於一般組態的 [AWS Systems Manager Parameter Store](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html) 形成對比。
- **Google Cloud Platform（GCP）**：[Google Cloud Secret Manager](https://cloud.google.com/secret-manager/docs) 提供集中式的機密管理，具備以 IAM 為基礎的存取控制與版本管理（請見 [Google Cloud Secret Manager 最佳實務](https://cloud.google.com/secret-manager/docs/best-practices)）。
- **Microsoft Azure**：[Azure Key Vault](https://learn.microsoft.com/en-us/azure/key-vault/general/overview) 提供集中式的機密、金鑰與憑證儲存，並整合 Azure 角色型存取控制（RBAC）（請見 [Azure Key Vault 最佳實務](https://learn.microsoft.com/en-us/azure/key-vault/general/best-practices)）。

### 硬體安全模組（HSM）

[硬體安全模組（Hardware Security Module，HSM）](https://docs.aws.amazon.com/cloudhsm/latest/userguide/introduction.html)是經過強化、具防竄改能力的實體裝置，設計用於安全地產生、儲存與管理密碼學金鑰，並執行密碼學運算。HSM 保護的是密碼學金鑰，而不是管理應用程式憑證的生命週期、存取租用（leasing）或自動化機密輪替；它們是機密管理服務的補充，而非取代。密碼學模組驗證（例如聯邦資訊處理標準（FIPS）140 驗證）與專屬的單一租戶保管，是不同的需求。例如，AWS Key Management Service（KMS）在其[標準金鑰儲存區](https://docs.aws.amazon.com/kms/latest/developerguide/key-store-overview.html)中使用經 FIPS 140 驗證的 HSM。AWS KMS 的[自訂金鑰儲存區](https://docs.aws.amazon.com/kms/latest/developerguide/key-store-overview.html)支援對專屬 HSM 控制的需求，但會帶來額外的營運複雜度。只有在明確的法規、合約或安全政策要求單一租戶的硬體保管或直接掌控密碼學網域時，才有必要使用專屬 HSM，因為與標準金鑰儲存區相比，專屬 HSM 設備會帶來大量的管理、叢集與災難復原負擔。

### 機密運算與安全區（Enclave）

機密運算（confidential computing）與安全區（enclave）技術提供硬體隔離的執行環境，以在處理期間保護記憶體中的機密。隔離邊界與威脅模型因平台架構而異：某些由硬體強制執行的記憶體加密模型能將工作負載與主機管理者及相鄰租戶隔離，而其他安全區模型則依賴平台的虛擬機器監視器（hypervisor）來進行分割與隔離。在密碼學證明（attestation）通過驗證之前，絕不要將機密或解密金鑰釋出到隔離環境。依賴方或金鑰管理系統必須依照核准的評估政策，以密碼學方式驗證已核准工作負載之身分與組態的證據，並確保該證據是新鮮的。以隨機數（nonce）為基礎的新鮮度驗證有助於防止重放攻擊。關於區分證明者（attester）、驗證者（verifier）與依賴方（relying party）的架構模式，請見 [RFC 9334, Section 2.3: Confidential Data Protection](https://datatracker.ietf.org/doc/html/rfc9334#section-2.3)。

### 其他雲端、多雲與雲端無關

跨多個雲端供應商管理機密，會帶來獨特的營運與安全挑戰：各自不同的 API、不一致的存取控制模型、不一致的輪替機制，以及跨供應商分散的稽核日誌。

為了因應這些挑戰並避免被供應商綁定（vendor lock-in），可考慮採用能在你所有雲端環境（以及地端）運作的雲端無關機密管理方案。集中式、雲端無關的方案讓你可以：

- 依最小權限原則，在不同平台上標準化安全政策與存取控制。
- 在各環境中一致地自動輪替金鑰與機密，而不必為各供應商維護不同的流程。
- 集中稽核日誌與監控，以偵測所有雲端上的機密外洩或異常存取模式。

目前有開放原始碼與商業方案可供選擇。一些例子如下：

- [CyberArk Conjur](https://www.conjur.org/)
- [HashiCorp Vault](https://www.vaultproject.io/)
- [Pulumi ESC](https://www.pulumi.com/esc/)

## 信封加密與用戶端加密

本節說明機密如何加密，以及你如何在雲端管理該加密所用的金鑰。

### 用戶端加密與伺服器端加密

機密的伺服器端加密，表示由雲端供應商負責儲存中機密的加密。機密因此在靜態時不會被洩露。靜態加密通常除了選擇用來加密的金鑰之外，不需要額外的工作（請見[自帶金鑰與雲端供應商金鑰](#bring-your-own-key-versus-cloud-provider-key)）。然而，當你把機密提交給另一個服務時，它就不再是加密的。它會在分享給預定的服務或人類使用者之前被解密。

應在生產者端加密機密，使只有預定的消費者能解密。如果兩端都支援後量子的 Open Pretty Good Privacy（OpenPGP），請使用 [RFC 9980](https://www.rfc-editor.org/rfc/rfc9980.html) 中的複合 ML-KEM 加密金鑰。如果任一端需要傳統的 OpenPGP，應假設被記錄的密文可能被保留以供日後解密，並透過受後量子保護的通道傳遞長效的機密。

### 自帶金鑰與雲端供應商金鑰

當你對靜態的機密加密時，問題在於：你要用哪把金鑰？你對雲端供應商的信任越低，就越會想自己管理。請記住，由你管理或匯入的金鑰仍然存在於供應商的金鑰管理服務中：在伺服器端加密下，由供應商的機密服務解密機密並處理明文。如果供應商不得看到某個機密，請使用[用戶端加密](#client-side-encryption-versus-server-side-encryption)，並讓解密金鑰由你在供應商之外掌控。

通常，你可以用機密管理服務所管理的金鑰來加密機密，或使用雲端供應商的金鑰管理方案來加密機密。雲端供應商之金鑰管理方案所提供的金鑰，若是由供應商管理，就由供應商控制其政策、輪替與生命週期；若是客戶管理（CMK），則由你控制。CMK 通常是在供應商的 KMS 或其支援的雲端 HSM 內部產生的。只有當你自行產生金鑰材料並匯入時，才算是「自帶金鑰」（bring your own key，BYOK），因此由 KMS 產生的 CMK 並不符合要求外部產生金鑰材料的政策。
然後你使用供應商管理的金鑰或你的 CMK，來加密機密管理方案的資料金鑰。資料金鑰接著再加密機密。透過管理 CMK，你就能掌控機密管理方案中的資料金鑰。

雖然所有供應商一般都能匯入你自己的金鑰材料（[AWS](https://docs.aws.amazon.com/kms/latest/developerguide/importing-keys.html)、[Azure](https://docs.microsoft.com/en-us/azure/key-vault/keys/byok-specification)、[GCP](https://cloud.google.com/kms/docs/key-import)），但除非你清楚自己在做什麼，且你的威脅模型與政策要求如此，否則由於其複雜度與使用上的困難，不建議採用此方案。

## 身分與存取管理（IAM）

IAM 同時適用於地端與雲端的設置：要有效管理機密，你需要設定合適的存取政策與角色。這項設置不只限於與機密相關的政策；它應包含強化整個 IAM 的設置，否則可能導致權限提升攻擊。請確保絕不允許開放的「傳遞角色」（pass role）權限（請見 [AWS iam:PassRole](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_passrole.html)）或不受限制的 IAM 建立權限，因為這些權限可以使用或建立能存取機密的憑證。其次，要嚴格控制什麼可以冒用服務帳號的身分（請見 [Google Cloud 服務帳號冒用](https://cloud.google.com/iam/docs/service-account-impersonation)與[使用服務帳號的最佳實務](https://cloud.google.com/iam/docs/best-practices-service-accounts)）：攻擊者利用你的伺服器漏洞時，能否取得你機器的角色？資料管線工具的服務角色能否輕易存取機密？請確保在你的威脅模型中納入每個雲端元件的 IAM（例如，問問自己：你如何能利用此元件做權限提升？）。

有效運用 IAM 主體的暫時性：例如，確保只有真正需要的特定角色與服務帳號可以存取機密。監控這些帳號，讓你能知道是誰或什麼用它們來存取機密。

其次，確保你限定了對機密的存取範圍：不應該單純允許任何人存取所有機密。在 GCP 與 AWS 中，你可以建立細粒度的存取政策，確保主體無法一次存取所有機密。對於 Azure Key Vault，請使用建議的 [Azure RBAC 權限模型](https://learn.microsoft.com/en-us/azure/key-vault/general/rbac-guide)與最小權限角色。Azure RBAC 支援在個別金鑰、機密與憑證的範圍進行角色指派，以因應有限的共享情境，但 Microsoft 建議以[每個應用程式與環境各用一個獨立的 vault](https://learn.microsoft.com/en-us/azure/key-vault/general/secure-key-vault) 作為主要的安全邊界。

## API 限制

雲端服務通常在特定期間內只能提供有限數量的 API 呼叫。當你碰到這些限制時，可能會對自己造成阻斷服務（DoS）。這些限制大多以帳號、專案或訂閱為單位，因此應分散工作負載，以相應地限制影響範圍。此外，有些服務可能支援資料金鑰快取，以避免對金鑰管理服務 API 造成負載（例如請見 [AWS 資料金鑰快取](https://docs.aws.amazon.com/encryption-sdk/latest/developer-guide/data-key-caching.html)）。有些服務可以利用內建的資料金鑰快取。[S3 就是一個例子](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-key.html)。

## 參考資料

- [AWS Secrets Manager: Best practices](https://docs.aws.amazon.com/secretsmanager/latest/userguide/best-practices.html)
- [Google Cloud Secret Manager: Best practices](https://cloud.google.com/secret-manager/docs/best-practices)
- [Azure Key Vault: Best practices](https://learn.microsoft.com/en-us/azure/key-vault/general/best-practices)
