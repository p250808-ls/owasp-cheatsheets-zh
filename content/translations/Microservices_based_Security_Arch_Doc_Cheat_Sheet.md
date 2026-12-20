# 微服務架構安全文件 Cheat Sheet

## 簡介

微服務架構（microservice architecture）越來越常被用來設計與實作雲端及地端基礎設施上的應用系統。在應用程式的設計與實作階段，有許多安全挑戰需要處理。為了處理其中某些安全挑戰，有必要蒐集應用程式架構中與安全相關的資訊。
本文的目標是提出一個具體的做法建議，用來蒐集微服務架構的資訊，以保護應用程式。

## 背景

在保護以微服務架構為基礎的應用程式時，安全架構師／工程師通常會面對下列問題（大多在 [OWASP Application Security Verification Standard Project](https://github.com/OWASP/ASVS) 的 ASVS 4.0.3 章節 [V1「架構、設計與威脅建模需求」](https://github.com/OWASP/ASVS/blob/v4.0.3_release/4.0/en/0x10-V1-Architecture.md#v1-architecture-design-and-threat-modeling) 中提及）：

1. 威脅建模與最小權限原則的落實：
    - 微服務至少需要哪些範圍（scope）或 API 金鑰，才能存取其他微服務的 API？
    - 微服務至少需要哪些授權（grant），才能存取資料庫或訊息佇列？
2. 資料外洩分析：
    - 哪些儲存體或訊息佇列包含敏感資料？
    - 微服務是否從特定資料庫或訊息佇列讀取／寫入資料？
    - 某個微服務會呼叫哪些微服務？微服務之間傳遞了哪些資料？
3. 攻擊面分析：
    - 安全測試時需要測試哪些微服務端點？

在多數情況下，現有的應用程式架構文件並不適合用來回答這些問題。以下各節將提出可以蒐集哪些與架構安全相關的資訊，以回答上述問題。

## 目標

本 Cheat Sheet 的目標，是說明可以蒐集哪些與架構安全相關的資訊來回答上述問題，並提出具體的做法建議，用來蒐集微服務架構的資訊，以保護應用程式。

## 建議做法

### 蒐集各建構區塊的資訊

#### 識別並描述應用功能服務

應用功能服務實作一個或多個業務流程或功能（例如儲存客戶資料、儲存並顯示產品目錄）。請針對每個應用功能服務，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
| 服務名稱（ID） | 唯一的服務名稱或 ID |
| 簡短說明 | 該微服務所實作之業務流程或功能的簡短說明 |
| 原始碼儲存庫連結 | 指定服務原始碼儲存庫的連結 |
| 開發團隊 | 指定開發該微服務的開發團隊 |
| API 定義 | 如果微服務對外公開介面，請指定介面說明的連結（例如 OpenAPI 規格）。建議定義所使用的安全機制，例如定義呼叫特定端點所需的範圍（scope）或 API 金鑰（例如[參見](https://swagger.io/docs/specification/authentication/)）。 |
| 微服務架構說明 | 指定微服務架構圖與說明（若有）的連結 |
| 營運手冊連結 | 指定微服務營運手冊（runbook）的連結 |

#### 識別並描述基礎設施服務

基礎設施服務（包括遠端服務）可能實作驗證、授權、服務註冊與探索、安全監控、記錄（logging）等功能。請針對每個基礎設施服務，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
|服務名稱（ID） | 唯一的服務名稱或 ID |
|簡短說明 | 該服務所實作功能的簡短說明（例如驗證、授權、服務註冊與探索、記錄、安全監控、API 閘道）。 |
|原始碼儲存庫連結 | 指定服務原始碼儲存庫的連結（如適用） |
|服務文件連結 | 指定服務文件的連結，其中包含服務 API 定義、營運指引／營運手冊等。 |

#### 識別並描述資料儲存體

請針對每個資料儲存體，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
|儲存體名稱（ID） | 唯一的儲存體名稱或 ID |
|軟體類型 | 指定實作該資料儲存體的軟體（例如 PostgreSQL、Redis、Apache Cassandra）。 |

#### 識別並描述訊息佇列

訊息系統（例如 RabbitMQ 或 Apache Kafka）用來實作微服務之間的非同步通訊機制。請針對每個訊息佇列，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
|訊息佇列（ID） | 唯一的訊息佇列名稱或 ID |
|軟體類型 | 指定實作該訊息佇列的軟體（例如 RabbitMQ、Apache Kafka）。 |

#### 識別並描述資料資產

識別並描述系統微服務／服務所處理的資料資產。建議先識別從安全角度來看具有價值的資產（例如「使用者資訊」、「付款」）。請針對每個資產，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
| 資產名稱（ID） | 唯一的資產名稱或 ID |
| 保護等級 | 指定資產的保護等級（例如 PII、機密） |
| 補充資訊 | 加入說明性資訊 |

### 蒐集各建構區塊之間關係的資訊

#### 識別「服務對儲存體」的關係

請針對每個「服務對儲存體」的關係，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
| 服務名稱（ID） | 指定上述已定義的服務名稱（ID） |
| 儲存體名稱（ID） | 指定上述已定義的儲存體名稱（ID） |
| 存取類型 | 指定存取類型，例如「讀取」或「讀取／寫入」 |

#### 識別「服務對服務」的同步通訊

請針對每個「服務對服務」的同步通訊，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
| 呼叫端服務名稱（ID） | 指定上述已定義的呼叫端服務名稱（ID） |
| 被呼叫端服務名稱（ID） | 指定上述已定義的被呼叫端服務名稱（ID） |
| 使用的協定／框架| 指定通訊所用的協定／框架，例如 HTTP（REST、SOAP）、Apache Thrift、gRPC |
| 簡短說明 | 簡述通訊的目的（查詢資訊的請求，或改變狀態之業務功能的請求／命令），以及服務之間傳遞的資料（若可能，以上述已定義的資產來表述） |

#### 識別「服務對服務」的非同步通訊

請針對每個「服務對服務」的非同步通訊，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
| 發布者服務名稱（ID） | 指定上述已定義的發布者（publisher）服務名稱（ID） |
| 訂閱者服務名稱（ID） | 指定上述已定義的訂閱者（subscriber）服務名稱（ID） |
| 訊息佇列（ID） | 指定上述已定義的訊息佇列（ID） |
| 簡短說明 | 簡述通訊的目的（接收資訊，或改變狀態之業務功能的命令），以及服務之間傳遞的資料（若可能，以上述已定義的資產來表述） |

#### 識別「資產對儲存體」的關係

請針對每個「資產對儲存體」的關係，蒐集下列參數的資訊。

| 參數名稱 | 說明 |
| :--- | :--- |
| 資產名稱（ID） | 上述已定義的資產名稱（ID） |
| 儲存體名稱（ID） | 指定上述已定義的儲存體名稱（ID） |
| 儲存體類型 | 指定該資產的儲存體類型，例如「權威來源（golden source）」或「快取」 |

### 建立應用程式架構的圖形化呈現

建議以服務呼叫圖或資料流程圖的形式，建立應用程式架構（上述定義的建構區塊與關係）的圖形化呈現。為此可以使用專用的軟體工具（例如 Enterprise Architect）或 [DOT 語言](https://en.wikipedia.org/wiki/DOT_%28graph_description_language%29)。使用 DOT 語言的範例請見[此處](https://gist.github.com/vladgolubev/80c5523336ddec3859c0e90d9a070882)。

### 在安全軟體開發實務中運用所蒐集的資訊

所蒐集的資訊可用於執行應用程式安全實務，例如定義安全需求、威脅建模或安全測試。以下各節包含與保護應用程式架構相關的活動範例（及其對應的 OWASP 專案），以及運用上述所蒐集資訊來實作這些活動的提示。

#### 攻擊面分析

##### 實作提示

若要列舉安全測試時需要測試、威脅建模時需要分析的微服務端點，請分析下列章節所蒐集的資料：

- 識別並描述應用功能服務（參數「API 定義」）
- 識別並描述基礎設施服務（參數「服務文件連結」）

##### 對應的 OWASP 專案

- [OWASP ASVS 4.0.3, V1 "Architecture, Design and Threat Modeling", #1.1.2](https://github.com/OWASP/ASVS/blob/v4.0.3_release/4.0/en/0x10-V1-Architecture.md#v11-secure-software-development-lifecycle)（已於 ASVS 5.0 移除）
- [OWASP Attack Surface Analysis Cheat Sheet](https://github.com/OWASP/CheatSheetSeries/blob/master/cheatsheets/Attack_Surface_Analysis_Cheat_Sheet.md)

#### 資料外洩分析

##### 實作提示

若要分析可能的資料外洩，請分析下列章節所蒐集的資料：

- 識別並描述資料資產
- 識別「服務對儲存體」的關係
- 識別「服務對服務」的同步通訊
- 識別「服務對服務」的非同步通訊
- 識別「資產對儲存體」的關係

##### 對應的 OWASP 專案

- [OWASP ASVS 4.0.3, V1 "Architecture, Design and Threat Modeling", #1.1.2](https://github.com/OWASP/ASVS/blob/v4.0.3_release/4.0/en/0x10-V1-Architecture.md#v11-secure-software-development-lifecycle)（已於 ASVS 5.0 移除）
- [OWASP Top 10-2017 A3-Sensitive Data Exposure](https://owasp.org/www-project-top-ten/OWASP_Top_Ten_2017/Top_10-2017_A3-Sensitive_Data_Exposure)

#### 應用程式信任邊界、元件與重要資料流程的合理性說明

##### 實作提示

從下列章節的清單開始，審查應用程式的信任邊界、元件與重要資料流程：

- 識別並描述應用功能服務
- 識別並描述基礎設施服務
- 識別並描述資料儲存體
- 識別並描述訊息佇列
- 識別「服務對儲存體」的關係
- 識別「服務對服務」的同步通訊
- 識別「服務對服務」的非同步通訊

將這些清單作為[系統模型](Threat_Modeling_Cheat_Sheet.md#system-modeling)的輸入。標示出信任邊界以及跨越這些邊界的流程，並說明每一次跨越的合理性。記錄端點身分、驗證與授權的執行點，以及傳輸中資料的保護措施（參見 [NIST SP 800-204, sections 4.1 and 4.3](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204.pdf)）。請對照實際部署的設定與行為來檢查這些控制措施；光靠清單無法驗證這些措施是否確實被執行。

##### 對應的 OWASP 專案

- [OWASP ASVS 4.0.3, V1 "Architecture, Design and Threat Modeling", #1.1.4](https://github.com/OWASP/ASVS/blob/v4.0.3_release/4.0/en/0x10-V1-Architecture.md#v11-secure-software-development-lifecycle)（已於 ASVS 5.0 移除）

#### 應用程式高階架構的分析

##### 實作提示

若要驗證應用程式高階架構及所有連接之遠端服務的定義與安全分析，請分析下列章節所蒐集的資料：

- 識別並描述應用功能服務
- 識別並描述基礎設施服務
- 識別並描述資料儲存體
- 識別並描述訊息佇列

##### 對應的 OWASP 專案

- [OWASP ASVS 5.0, V13 "Configuration", #13.1.1](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x22-V13-Configuration.md#v131-configuration-documentation)（原為 4.0.3 #1.1.5）

#### 集中式安全控制措施的實作驗證

##### 實作提示

若要驗證是否已實作集中、簡單（設計精簡）、經過審查、安全且可重複使用的安全控制措施，以避免重複、缺漏、無效或不安全的控制措施，請分析「識別並描述基礎設施服務」一節所蒐集的資料。

##### 對應的 OWASP 專案

- [OWASP ASVS 4.0.3, V1 "Architecture, Design and Threat Modeling", #1.1.6](https://github.com/OWASP/ASVS/blob/v4.0.3_release/4.0/en/0x10-V1-Architecture.md#v11-secure-software-development-lifecycle)（已於 ASVS 5.0 移除）

#### 最小權限原則的落實

##### 實作提示

若要定義微服務所需的最小權限，請分析下列章節所蒐集的資料：

- 識別並描述應用功能服務（參數「API 定義」）
- 識別「服務對儲存體」的關係
- 識別「服務對服務」的同步通訊
- 識別「服務對服務」的非同步通訊

##### 對應的 OWASP 專案

- [OWASP ASVS 5.0, V8 "Authorization", #8.2.1](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x17-V8-Authorization.md#v82-general-authorization-design)（原為 4.0.3 #4.1.3）

#### 敏感資料的識別與分類

##### 實作提示

若要驗證所有敏感資料是否都已識別並分類到各個保護等級，請分析下列章節所蒐集的資料：

- 識別並描述資料資產
- 識別「資產對儲存體」的關係

##### 對應的 OWASP 專案

- [OWASP ASVS 5.0, V14 "Data Protection", #14.1.1](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x23-V14-Data-Protection.md#v141-data-protection-documentation)（原為 4.0.3 #1.8.1）

#### 應用程式元件的業務／安全功能驗證

##### 實作提示

若要驗證所有應用程式元件，是否已就其所提供的業務或安全功能加以定義並記錄文件，請分析下列章節所蒐集的資料（參數「簡短說明」）：

- 識別並描述應用功能服務
- 識別並描述基礎設施服務

##### 對應的 OWASP 專案

- [OWASP ASVS 4.0.3, V1 "Architecture, Design and Threat Modeling", #1.11.1](https://github.com/OWASP/ASVS/blob/v4.0.3_release/4.0/en/0x10-V1-Architecture.md#v111-business-logic-architecture)（已於 ASVS 5.0 移除）

## 參考資料

- [NIST SP 800-204: Security Strategies for Microservices-based Application Systems](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204.pdf)
- [OWASP ASVS 4.0.3: Architecture, Design and Threat Modeling](https://github.com/OWASP/ASVS/blob/v4.0.3_release/4.0/en/0x10-V1-Architecture.md#v1-architecture-design-and-threat-modeling)
