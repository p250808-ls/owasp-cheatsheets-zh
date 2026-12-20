# 基礎架構即程式碼（IaC）安全 Cheat Sheet

<!---
Copyright 2021 Nokia
Licensed under the Creative Commons Attribution-ShareAlike 3.0 Unported License
SPDX-License-Identifier: CC-BY-SA-3.0
--->

## 簡介

基礎架構即程式碼（Infrastructure as Code，IaC），又稱軟體定義基礎架構，讓基礎架構元件能以程式碼的形式定義，因而可以更快速且一致地設定與部署，並能在各環境間重複進行相同的部署。

### 安全最佳實務

以下是可輕鬆整合進軟體開發生命週期的 IaC 安全最佳實務：

### 開發與散布

- IDE 外掛：善用整合開發環境（IDE）中的標準安全外掛，有助於及早發現潛在風險，並大幅縮短日後在開發週期中處理問題的時間。TFLint、Checkov、Docker Linter、docker-vulnerability-extension、Security Scan、Contrast Security 等外掛，都有助於 IaC 的安全評估。
- 威脅建模：在開發週期的早期就建立威脅模型，確保能充分掌握程式碼中高風險、高流量的部分，並能彈性地將安全納入整個流程，以確保資產受到安全管理。
- 管理機密：機密（secrets）是指機敏的資料與資訊，例如驗證所需的應用程式權杖、密碼與 SSH（Secure Shell）金鑰。問題不在於機密本身，而在於儲存的位置。若使用單純的文字檔或 Git 之類的原始碼管理系統（SCM），機密很容易外洩。可使用 truffleHog、git-secrets、GitGuardian 等開源工具，偵測這類不安全的機密管理方式。詳見 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)。
- 版本控制：版本控制是追蹤與管理軟體程式碼變更的做法。請確保 IaC 的所有變更都記錄了適當的資訊，以便日後進行還原。重點在於，要將這些變更與它們所支援的功能一起提交，而不是分開提交。功能所需的基礎架構，應屬於該功能的分支或合併請求（merge request）的一部分。通常以 Git 作為原始碼版本控制系統。
- 最小權限原則：依最小權限原則定義存取管理政策，優先處理以下項目：

    - 定義誰有權、誰無權建立／更新／執行／刪除腳本與清單（inventory）。
    - 將獲授權的 IaC 使用者之權限，限縮在執行任務所必需的範圍。IaC 腳本應確保授予其所建立的各種資源之權限，僅限於資源完成工作所需。

- 靜態分析：單獨分析程式碼，找出僅與 IaC 本身相關的風險、錯誤設定與合規缺失。可使用 kubescan、Snyk、Coverity 等工具對 IaC 進行靜態分析。
- 開源相依性檢查：分析作業系統套件、函式庫等開源相依項目，找出潛在風險。可使用 BlackDuck、Snyk、WhiteSource Bolt for GitHub 等工具，對 IaC 進行開源相依性分析。
- 容器映像檔掃描：映像檔掃描是指分析容器映像檔的內容與建置過程，以偵測安全問題、漏洞或潛在風險。可使用 Dagda、Clair、Trivy、Anchore 等開源工具進行容器映像檔分析。
CI/CD pipeline 與整合報告：在 CI/CD pipeline 中提供安全檢查，可對每一次程式碼變更進行分析，免除人工介入，並能保留合規的歷史紀錄。搭配整合報告，這些整合能加快開發安全 IaC 程式碼庫的速度。可使用 Jenkins 等開源工具建置 CI/CD pipeline，並由 DefectDojo 與 OWASP Glue 協助將各項檢查串連起來，在單一儀表板中呈現檢查結果。
- [構件簽章](Software_Supply_Chain_Security_Cheat_Sheet.md#enforce-code-signing)：在建置時對構件進行數位簽章，並在使用前驗證已簽章的資料，可保護構件在建置與執行之間不被竄改，從而確保構件的完整性與來源。TUF 等開源工具有助於構件的數位簽章。

### 部署

- 清單管理：
    - 啟用：每當部署資源時，確保該資源已被標記、追蹤，並記錄為清單管理的一部分。
    - 停用：每當啟動資源刪除時，確保底層設定被清除、資料被安全刪除，且資源已從執行環境與清單管理中完全移除。
    - 標記：妥善標記雲端資產至關重要。在 IaC 操作過程中，未標記的資產最容易變成幽靈資源（ghost resources），使人難以偵測、視覺化，也難以在雲端環境中取得可觀測性，並可能影響整體安全態勢而造成漂移（drift）。這些幽靈資源會增加帳單成本、使維護變得困難，並影響可靠性。唯一的解決之道，就是謹慎標記並監控未標記的資源。
- 動態分析：動態分析有助於評估現有環境，以及與之互通或運行其上的服務，進而找出因互通性而產生的潛在風險。可使用 ZAP、Burp、GVM 等開源工具進行動態分析。

### 執行階段

- 基礎架構不可變性（immutability）：不可變基礎架構的概念，是依照一組精確的規格建置基礎架構元件，不允許偏離，也不允許變更。若規格需要變更，就依更新後的需求佈建一整套全新的基礎架構，並將先前的基礎架構視為過時而停止服務。
- 日誌：保留紀錄是留意風險的關鍵。佈建基礎架構時應啟用日誌，包括安全日誌與稽核日誌，它們有助於評估與敏感資產相關的安全風險，也有助於分析事件的根本原因並找出潛在威脅。可使用 ELK 等開源工具進行日誌分析。
- 監控：持續監控有助於留意任何安全與合規違規，協助辨識攻擊，並在發生此類事件時發出警報。部分解決方案還採用 AI 等新技術，以及早發現潛在威脅。可使用 Prometheus、Grafana 等開源工具監控雲端基礎架構。
- 執行階段威脅偵測：實作執行階段威脅偵測方案，有助於辨識非預期的應用程式行為，並在執行階段針對威脅發出警報。可使用 Falco 等開源工具進行執行階段威脅偵測。Contrast（Contrast Community Edition）等應用程式，還能在執行階段偵測針對應用程式的 OWASP Top 10 攻擊，並協助阻擋，以保護並確保應用程式安全。

## 參考資料

- [Terraform: Manage sensitive data in your configuration](https://developer.hashicorp.com/terraform/language/manage-sensitive-data)
- [NIST SP 800-218: Secure Software Development Framework](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-218.pdf)
