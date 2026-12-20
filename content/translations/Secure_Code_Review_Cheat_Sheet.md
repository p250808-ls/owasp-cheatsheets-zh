# Secure Code Review Cheat Sheet

## 簡介

**安全程式碼審查（Secure Code Review）** 是以人工方式檢視原始碼，找出自動化工具經常遺漏的安全漏洞的過程。它包括分析應用程式邏輯、資料流與實作細節，以偵測需要人類專業與情境理解才能發現的安全缺陷。

**人工程式碼審查（Manual Code Review）** 是自動化安全測試工具（SAST/DAST）的補充，著重於人類分析最具價值的領域，包括業務邏輯驗證、複雜的安全實作，以及特定情境的漏洞。雖然自動化工具可以透過標示潛在的問題區域來提供協助，但核心分析仍仰賴人類的判斷與領域專業。

**以安全為焦點的審查（Security-Focused Review）** 與功能性程式碼審查不同，它特別針對安全問題，例如輸入驗證、驗證機制、授權控制、密碼學實作與潛在的攻擊向量。

### 審查類型

**基準審查（Baseline Review）** 會全面檢視整個程式碼庫。適用於：

- 新的應用程式或重大版本
- 納入舊有系統
- 合規要求
- 事件後分析

**差異審查（Diff-Based Review）** 只聚焦於程式碼變更。適用於：

- Pull request 與 commit
- 日常開發工作流程
- 功能完成
- 持續的安全驗證

本 Cheat Sheet 提供進行有效人工安全程式碼審查的實用指引，同時強調基準審查與增量審查兩種方法論。

## 審查方法論

### 準備工作

**適用於所有審查：**

- 了解應用程式架構與業務需求
- 蒐集[威脅模型](Threat_Modeling_Cheat_Sheet.md)與先前的安全發現
- 找出關鍵資產與高風險函式
- 檢視安全需求與文件

**基準審查的額外項目：**

- 描繪完整的[應用程式邊界與相依性](Attack_Surface_Analysis_Cheat_Sheet.md)
- 分析整體的安全架構
- 檢視安全事件歷史
- 稽核所有第三方函式庫

**差異審查的額外項目：**

- 找出被修改的檔案與受影響的元件
- 評估對現有安全控制措施的影響
- 了解變更的目的
- 優先處理高風險的修改

### 審查流程

**基準審查步驟：**

1. 檢視架構中的安全反模式
2. 進入點分析與輸入驗證
3. 驗證與授權的確認
4. 資料流追蹤
5. 業務邏輯分析
6. 密碼學實作審查
7. 錯誤處理確認
8. 組態與部署審查

**差異審查步驟：**

1. 分析對現有安全控制措施的影響
2. 找出新的攻擊向量
3. 驗證被修改的信任邊界上的安全性
4. 檢查新的整合
5. 確保沒有安全性退化
6. 套用相關的安全模式

## 常見漏洞模式

對於請求偽造與重新導向的檢查，也請參考 [CSRF Prevention](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)、[SSRF Prevention](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md) 與 [Unvalidated Redirects and Forwards](Unvalidated_Redirects_and_Forwards_Cheat_Sheet.md) Cheat Sheet。

### 輸入驗證漏洞

檢查是否缺少伺服器端驗證、不當的清理，以及薄弱的輸入過濾。更多資訊請參閱 [Input Validation Cheat Sheet](Input_Validation_Cheat_Sheet.md) 與 [Mass Assignment Cheat Sheet](Mass_Assignment_Cheat_Sheet.md)。

### 注入漏洞

**SQL 注入：**

尋找資料庫查詢中的字串串接與不安全的查詢建構。更多資訊請參閱 [SQL Injection Prevention Cheat Sheet](SQL_Injection_Prevention_Cheat_Sheet.md)。

**跨站腳本攻擊（XSS）：**

檢視輸出編碼、DOM 操作與使用者輸入的呈現。更多資訊請參閱 [Cross Site Scripting Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)。

**路徑遍歷（Path Traversal）：**

檢查不安全的檔案路徑建構與目錄遍歷漏洞。更多資訊請參閱 [File Upload Cheat Sheet](File_Upload_Cheat_Sheet.md)。

**命令注入：**

找出直接以使用者輸入執行命令，以及不安全的系統呼叫。更多資訊請參閱 [OS Command Injection Defense Cheat Sheet](OS_Command_Injection_Defense_Cheat_Sheet.md)。

**NoSQL 注入：**

檢查 NoSQL 查詢的建構與參數繫結。更多資訊請參閱 [NoSQL Security Cheat Sheet](NoSQL_Security_Cheat_Sheet.md)。

### 驗證與工作階段管理漏洞

檢視驗證機制、工作階段權杖的產生，以及使用者憑證的處理。更多資訊請參閱 [Authentication Cheat Sheet](Authentication_Cheat_Sheet.md) 與 [Session Management Cheat Sheet](Session_Management_Cheat_Sheet.md)。

### 存取控制漏洞

檢查授權檢查、角色型存取控制，以及權限提升的防範。更多資訊請參閱 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md)。

### 反序列化漏洞

**不安全的反序列化：**

檢查對不受信任資料的不安全反序列化，以及物件注入漏洞。更多資訊請參閱 [Deserialization Cheat Sheet](Deserialization_Cheat_Sheet.md)。

**XML 外部實體（XXE）：**

檢視 XML 解析設定與外部實體處理。更多資訊請參閱 [XML External Entity Prevention Cheat Sheet](XML_External_Entity_Prevention_Cheat_Sheet.md)。

### 密碼學實作缺陷

檢查加密演算法、金鑰管理與密碼學實作。更多資訊請參閱 [Cryptographic Storage Cheat Sheet](Cryptographic_Storage_Cheat_Sheet.md)。

## 審查技巧

### 程式碼模式分析

聚焦於高風險的程式碼模式：

- 輸入處理與驗證函式
- 資料庫查詢建構與 ORM 的使用
- 檔案操作與路徑處理
- 驗證與工作階段管理邏輯
- 授權與存取控制檢查
- 密碼學運算與金鑰管理
- 錯誤處理與日誌機制
- 組態載入與環境變數

### 資料流分析

追蹤資料在應用程式中的流動：

1. **找出來源**：使用者輸入、檔案上傳、API 呼叫、資料庫讀取、環境變數
2. **追隨處理過程**：驗證、轉換、業務邏輯、快取
3. **檢查匯點（sink）**：資料庫查詢、檔案寫入、輸出呈現、日誌記錄、外部 API
4. **驗證邊界**：在信任邊界處進行輸入驗證與輸出編碼
5. **信任區域**：驗證在每一次跨越信任邊界時的安全控制措施
6. **資料分類**：確保敏感資料獲得適當的保護

### 以威脅為基礎的審查

讓審查與常見的攻擊模式一致：

- **OWASP Top 10**：聚焦於常見的網頁應用程式風險
- **STRIDE 模型**：偽冒（Spoofing）、竄改（Tampering）、否認（Repudiation）、資訊洩漏（Information Disclosure）、阻斷服務（DoS）、權限提升（Elevation）
- **攻擊樹（Attack Trees）**：描繪穿越應用程式的潛在攻擊路徑
- **濫用案例（Abuse Cases）**：考量功能可能如何被攻擊者濫用
- **安全控制措施**：驗證縱深防禦的實作

### 業務邏輯審查

使用 [Abuse Case Cheat Sheet](Abuse_Case_Cheat_Sheet.md) 來找出濫用情境。

分析應用程式工作流程中的：

- 狀態管理與狀態轉換驗證
- 競爭條件（race condition）與並行問題
- 交易完整性與回復機制
- 資源限制與配額執行
- 每個工作流程步驟的授權
- 工作流程繞過的機會

## 審查檢查清單

### 輸入驗證

- [ ] **伺服器端驗證**：不論用戶端是否有檢查，所有輸入都在伺服器端驗證
- [ ] **允許清單驗證**：輸入驗證使用允許清單而非封鎖清單
- [ ] **輸出編碼**：依情境使用適當的編碼（HTML、JavaScript、CSS、URL）
- [ ] **檔案上傳安全**：以內容為基礎的驗證、大小限制、安全的儲存
- [ ] **SQL 注入防範**：使用[參數化查詢或安全實作的預存程序](SQL_Injection_Prevention_Cheat_Sheet.md#primary-defenses)，使用者可控制的資料值以參數傳遞，而不是串接到 SQL 中
- [ ] **長度限制**：強制執行輸入長度限制
- [ ] **字元處理**：正確處理特殊字元與 Unicode
- [ ] **錯誤訊息**：錯誤回應中不洩漏敏感資訊

### 驗證與工作階段管理

- [ ] **密碼安全**：使用強式雜湊演算法與加鹽（salt）（更多資訊請參閱 [Password Storage Cheat Sheet](Password_Storage_Cheat_Sheet.md)）
- [ ] **帳號保護**：具備適當門檻的鎖定機制
- [ ] **工作階段管理**：安全的權杖產生（≥128 位元熵）
- [ ] **工作階段生命週期**：在登出／逾時時正確使其失效
- [ ] **重新驗證**：敏感操作需要重新驗證
- [ ] **多因素驗證**：對高風險帳號實作（更多資訊請參閱 [Multifactor Authentication Cheat Sheet](Multifactor_Authentication_Cheat_Sheet.md)）
- [ ] **密碼重設**：安全且有時效的重設機制（更多資訊請參閱 [Forgot Password Cheat Sheet](Forgot_Password_Cheat_Sheet.md)）
- [ ] **工作階段安全**：HttpOnly、Secure、SameSite 的 cookie 屬性
- [ ] **並行工作階段**：適當的限制與監控

### 授權

- [ ] **伺服器端強制執行**：所有存取控制都在伺服器端強制執行
- [ ] **失效安全的預設值**：預設拒絕的存取政策
- [ ] **IDOR 防範**：對資源存取進行適當的授權（參閱 [Insecure Direct Object Reference Prevention Cheat Sheet](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)）
- [ ] **函式層級控制**：管理功能受到妥善保護
- [ ] **角色驗證**：角色指派無法被操弄
- [ ] **權限提升**：防止水平與垂直的權限提升
- [ ] **集中式決策**：存取控制邏輯集中化
- [ ] **驗證後檢查**：在驗證之後再確認授權

### 密碼學

- [ ] **演算法選擇**：檢查是否使用經驗證的 AES 加密、完整性雜湊使用 SHA-256 或更強者（密碼請參閱 [Password Storage](Password_Storage_Cheat_Sheet.md)）、金鑰建立使用 ML-KEM，以及新的長效簽章使用 ML-DSA 或 SLH-DSA。對於傳統的 RSA 或 ECC（P-384 或 P-521），要求提供有文件記載的遷移計畫。請參閱 [PQC 遷移指引](Post_Quantum_Cryptography_Cheat_Sheet.md)。
- [ ] **金鑰管理**：適當的金鑰產生、儲存與輪替（更多資訊請參閱 [Key Management Cheat Sheet](Key_Management_Cheat_Sheet.md)）
- [ ] **憑證驗證**：包含主機名稱驗證在內的適當驗證
- [ ] **隨機數產生**：密碼學安全的隨機數產生
- [ ] **資料保護**：靜態與傳輸中的加密
- [ ] **IV/Nonce 處理**：遵循所選模式對初始化向量（IV）與 nonce 的要求。例如，[密文區塊鏈結（CBC）需要不可預測的 IV](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38a.pdf#page=27)，而 [Galois/Counter Mode（GCM）要求在每把金鑰下的 IV 具唯一性](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38d.pdf#page=26)，並允許以確定性方式產生
- [ ] **函式庫維護**：使用最新的密碼學函式庫
- [ ] **旁路防護**：考量計時及其他旁路（side-channel）攻擊

### 業務邏輯

- [ ] **工作流程完整性**：在多步驟流程中進行適當的狀態驗證
- [ ] **競爭條件防範**：並行操作中的同步機制
- [ ] **交易原子性**：適當的回復與一致性機制
- [ ] **資源限制**：已實作速率限制與資源配額（參閱 [Denial of Service Cheat Sheet](Denial_of_Service_Cheat_Sheet.md)）
- [ ] **業務規則執行**：無法透過直接存取 API 來繞過規則

### 組態與部署

- [ ] **安全的預設值**：以安全為重的預設組態
- [ ] **環境分離**：環境之間有適當的隔離
- [ ] **密碼與金鑰管理**：沒有寫死的密碼與金鑰，具備適當的密碼與金鑰儲存與輪替（更多資訊請參閱 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)）
- [ ] **錯誤處理**：優雅的錯誤處理而不洩漏資訊（更多資訊請參閱 [Error Handling Cheat Sheet](Error_Handling_Cheat_Sheet.md)）
- [ ] **日誌安全**：敏感資料不被記錄，具備適當的日誌保護（更多資訊請參閱 [Logging Cheat Sheet](Logging_Cheat_Sheet.md)）
- [ ] **安全標頭**：已設定適當的 HTTP 安全標頭（更多資訊請參閱 [HTTP Headers Cheat Sheet](HTTP_Headers_Cheat_Sheet.md)）
- [ ] **TLS 設定**：強式的加密套件與協定版本（更多資訊請參閱 [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)）
- [ ] **相依套件管理**：使用沒有已知漏洞的最新函式庫（更多資訊請參閱 [Vulnerable Dependency Management Cheat Sheet](Vulnerable_Dependency_Management_Cheat_Sheet.md)）

### 安全監控

- [ ] **安全事件**：記錄驗證失敗與授權違規
- [ ] **異常偵測**：監控不尋常的模式與行為
- [ ] **稽核軌跡**：對敏感操作有完整的稽核日誌
- [ ] **即時警示**：關鍵安全事件觸發即時通知
- [ ] **日誌完整性**：日誌受到保護，免於竄改與未授權的存取
- [ ] **事件回應**：處理安全事件的明確程序

## 工具與技巧

### 程式碼編輯器

使用具備安全擴充功能的編輯器：

- 搭配 ESLint、SonarLint 的 Visual Studio Code
- 搭配 SpotBugs、SonarLint 的 IntelliJ IDEA
- 搭配安全外掛的 Eclipse
- 搭配安全 linter 的 Vim/Neovim

### 命令列模式偵測

```bash
# Find hardcoded secrets
grep -ri "password\s*=\|api_key\s*=\|secret\s*=" source/

# Find unsafe functions
grep -r "eval(\|exec(\|innerHTML\|document\.write" source/

# Find potential injections
grep -r "SELECT.*+\|executeQuery.*+" source/
```

### 人工審查的重點領域

**人類專業的優勢：**

- **業務邏輯缺陷**：需要領域理解的複雜工作流程與狀態管理問題
- **特定情境的漏洞**：取決於應用程式專屬業務規則的安全問題
- **授權邏輯**：複雜的權限模型與存取控制實作
- **競爭條件**：並行操作中以時序為基礎的漏洞
- **密碼學誤用**：密碼學原語與協定的正確實作
- **架構安全**：高層級的設計缺陷與安全反模式

**人工分析技巧：**

- **程式碼路徑追蹤**：沿著複雜業務邏輯中的執行路徑追蹤
- **狀態分析**：理解應用程式的狀態轉換與驗證
- **信任邊界描繪**：找出並分析安全控制點
- **整合威脅建模**：將威脅模型套用到特定的程式碼實作
- **攻擊情境模擬**：在腦中模擬穿越程式碼的攻擊路徑

### 自動化工具整合

**支援人工審查：**

- **SAST 工具分流（triage）**：使用自動化的發現結果，排定人工審查區域的優先順序
- **相依套件掃描**：找出需要人工評估的有漏洞函式庫
- **程式碼品質指標**：將人工心力集中在複雜或經常變動的程式碼
- **模式偵測**：使用工具標示潛在的安全反模式，供人類分析

**工具整合策略：**

- **審查前掃描**：在人工審查之前執行自動化工具，以找出明顯的問題
- **互補分析**：利用工具的發現引導更深入的人工調查
- **誤報過濾**：運用人類判斷來驗證自動化的發現
- **涵蓋缺口**：將人工審查聚焦在自動化工具無法有效分析的領域

**安全指標：**

- **人工審查涵蓋率**：由人類審查的關鍵程式碼路徑所占百分比
- **發現品質**：有效安全問題與全部發現的比率
- **審查效率**：花在人工審查的時間與所交付的安全價值之比較
- **趨勢分析**：安全態勢隨時間的改善

### 文件範本

**發現報告範本：**

```text
Title: [Vulnerability Type] in [Component]
Severity: [Critical/High/Medium/Low]
CWE: [CWE Number and Name]
Location: [File:Line or Function]
Description: [Detailed explanation of the vulnerability]
Impact: [Security implications and potential attack scenarios]
Reproduction: [Steps to reproduce or proof of concept]
Recommendation: [Specific fix guidance with code examples]
References: [CWE links, OWASP references, vendor documentation]
Status: [Open/In Progress/Fixed/Accepted Risk]
Assignee: [Developer responsible for fix]
Due Date: [Target fix date]
```

**審查摘要範本：**

```text
Review Summary
==============
Application: [Application Name]
Version: [Version/Commit Hash]
Reviewer(s): [Names]
Review Date: [Date]
Scope: [Files/Components Reviewed]

Findings Summary:
- Critical: [Count]
- High: [Count] 
- Medium: [Count]
- Low: [Count]
- Informational: [Count]

Key Recommendations:
1. [Priority recommendation]
2. [Priority recommendation]
3. [Priority recommendation]

Overall Risk Assessment: [Low/Medium/High/Critical]
```

## 與 SDLC 整合

### 審查時機

#### 基準審查整合

- **專案啟動**：對現有程式碼庫進行全面的安全評估
- **重大版本**：在重要版本發布之前進行完整的安全審查
- **架構變更**：發生根本性的設計變更時進行完整審查
- **合規週期**：為滿足法規要求而定期進行的全面審查
- **安全事件**：在資安外洩或重大漏洞之後進行徹底審查
- **納入舊有系統**：將既有應用程式納入安全開發實務時進行初始安全評估

#### 差異審查整合

- **Pull Request**：在標準 PR 流程中，對程式碼變更進行以安全為焦點的審查
- **Pre-commit Hook**：對開發人員的 commit 進行輕量的安全檢查
- **功能完成**：對已完成的使用者故事或功能進行安全審查
- **Sprint 審查**：定期評估 sprint 交付成果的安全影響
- **Hotfix 審查**：快速評估緊急修補的安全性
- **持續整合**：依據程式碼變更自動觸發安全審查

#### 混合式做法

- **以風險為基礎的排程**：對高風險元件結合基準審查，對例行變更採用差異審查
- **增量基準更新**：在多個開發週期中逐步擴大基準審查的涵蓋範圍
- **以觸發為基礎的審查**：當發現重大安全疑慮時，從差異審查升級為基準審查

關於 CI/CD 整合與自動化安全測試，更多資訊請參閱 [CI CD Security Cheat Sheet](CI_CD_Security_Cheat_Sheet.md)。

### 團隊協作

**角色：**

- **安全審查人員**：進行分析並提供指引
- **開發人員**：實作修正並遵循安全編碼實務
- **資安倡議者（Security champion）**：銜接安全團隊與開發團隊

**最佳實務：**

- 使用標準化的檢查清單與範本
- 維護常見問題的知識庫
- 追蹤審查成效的指標
- 提供定期的資安訓練
- 與既有的開發工作流程整合

## 進階技巧

### 競爭條件分析

聚焦於檢查時間與使用時間（Time-of-Check vs Time-of-Use，TOCTOU）漏洞，並確保操作具有原子性。

### 業務邏輯分析

分析工作流程中的：

- 狀態轉換與驗證
- 繞過步驟或驗證的機會
- 在每個工作流程步驟的適當驗證
- 失敗時的回復機制與清理
- 並行存取下的行為
- 邊界條件與錯誤情境

### 安全架構審查

檢視架構模式，以確保一致的安全執行與適當的 API 安全控制措施；請參閱 [Secure Product Design Cheat Sheet](Secure_Product_Design_Cheat_Sheet.md)。

### 記憶體安全

檢視緩衝區管理、整數溢位防護與資源限制。

## 參考資料

- [OWASP Code Review Guide, Version 2](https://raw.githubusercontent.com/OWASP/www-project-code-review-guide/master/assets/OWASP_Code_Review_Guide_v2.pdf)
- [NIST SP 800-218: Secure Software Development Framework (SSDF) Version 1.1](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf)
