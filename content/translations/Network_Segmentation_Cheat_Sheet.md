# 網路分段 Cheat Sheet

## 簡介

網路分段（Network segmentation）是現代服務多層縱深防禦的核心。若攻擊者無法實施下列攻擊，分段就能拖慢他的腳步：

- SQL 注入，請參閱 [SQL 注入防護 Cheat Sheet](SQL_Injection_Prevention_Cheat_Sheet.md)；
- 入侵具有較高權限的員工工作站；
- 入侵組織邊界內的另一台伺服器；
- 透過入侵 LDAP 目錄、DNS 伺服器，以及其他公司內部服務和對網際網路公開的網站，進而入侵目標服務。

本 Cheat Sheet 的主要目的，是說明網路分段的基礎，透過建立安全且盡可能隔離的服務網路架構，有效對抗攻擊。

分段可以避免下列情況：

- 即使攻擊者在公開的網頁伺服器（NginX、Apache、Internet Information Service）上執行了任意指令，也無法直接存取資料庫；
- 即使攻擊者未經授權取得資料庫伺服器的存取權，也無法連到網際網路上的 CnC（命令與控制）伺服器。

## 內容

- 示意符號；
- 三層式網路架構；
- 服務間互動；
- 網路安全政策；
- 實用連結。

## 示意符號

網路圖中使用的元素：

![Schematic symbols](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_Schematic_symbols.drawio.png)

穿越矩形的邊界，代表穿越防火牆：
![Traffic passes through two firewalls](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_firewall_1.drawio.png)

上圖中，流量穿過了兩道防火牆，名稱分別為 FW1 與 FW2

![Traffic passes through one firewall](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_firewall_2.drawio.png)

上圖中，流量穿過一道防火牆，其後方有兩個 VLAN

之後的圖不再畫出防火牆圖示，以免圖面過於雜亂

## 三層式網路架構

預設情況下，所開發的資訊系統至少應由三個元件（**安全區域**）組成：

1. [FRONTEND](Network_Segmentation_Cheat_Sheet.md#frontend)；
2. [MIDDLEWARE](Network_Segmentation_Cheat_Sheet.md#middleware)；
3. [BACKEND](Network_Segmentation_Cheat_Sheet.md#backend)。

### FRONTEND

FRONTEND（前端）是一組網段，包含下列網路元素：

- 負載平衡器；
- 應用層防火牆；
- 網頁伺服器；
- 網頁快取。

![FRONTEND](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_FRONTEND.drawio.png)

### MIDDLEWARE

MIDDLEWARE（中介層）是一組用來容納下列網路元素的網段：

- 實作資訊系統邏輯的網頁應用程式（處理來自客戶端、公司其他服務與外部服務的請求；執行請求）；
- 授權服務；
- 分析服務；
- 訊息佇列；
- 串流處理平台。

![MIDDLEWARE](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_MIDDLEWARE.drawio.png)

### BACKEND

BACKEND（後端）是一組用來容納下列網路元素的網段：

- SQL 資料庫；
- LDAP 目錄（網域控制站）；
- 密碼學金鑰的儲存；
- 檔案伺服器。

![BACKEND](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_BACKEND.drawio.png)

### 三層式網路架構範例

![BACKEND](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_TIER_Example.drawio.png)
下列範例顯示某組織的區域網路，該組織名為「Сontoso」。

邊界防火牆包含 **FRONTEND** 安全區域的 2 個 VLAN：

- _DMZ Inbound_：用來代管可從網際網路存取之服務與應用程式的網段，必須以 WAF 保護；
- _DMZ Outgoing_：用來代管無法從網際網路存取、但能存取外部網路的服務的網段（防火牆中不含任何允許來自外部網路流量的規則）。

內部防火牆包含 4 個 VLAN：

- **MIDDLEWARE** 安全區域只包含一個名為 _APPLICATIONS_ 的 VLAN：這個網段用來代管彼此互動（服務間通訊）並與其他服務互動的資訊系統應用程式；
- **BACKEND** 安全區域包含：
    - _DATABASES_：用來區隔自動化系統中各種資料庫的網段；
    - _AD SERVICES_：用來代管各種 Active Directory 服務的網段，範例中僅顯示一台網域控制站 Contoso.com；
    - _LOGS_：用來代管日誌伺服器的網段，這些伺服器集中儲存自動化系統的應用程式日誌。

## 服務間互動

通常公司的某些資訊系統會彼此互動，因此必須為這類互動定義防火牆政策。
基本允許的互動以下圖中的綠色箭頭表示：
![Interservice interaction](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_interservice.drawio.png)
上圖同時也顯示了從 FRONTEND 與 MIDDLEWARE 網段存取外部網路（例如網際網路）的允許情形。

從這張圖可得出：

1. 不同資訊系統的 FRONTEND 與 MIDDLEWARE 網段之間禁止互相存取；
2. 禁止從 MIDDLEWARE 網段存取另一個服務的 BACKEND 網段（禁止繞過應用程式伺服器而存取他人的資料庫）。

被禁止的存取以下圖中的紅色箭頭表示：
![Prohibited Interservice Communication](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_interservice_deny.drawio.png)

### 同一網路上有多個應用程式

如果你希望組織中的網路數量少一些、每個網路上代管較多應用程式，可以在這些網路上設置負載平衡器。此平衡器會將流量分配給網路上的各個應用程式。
在這種情況下，只需對這類網路開放一個連接埠，並依據例如 HTTP 請求參數來進行負載平衡。
這種分段的範例如下：
![Interservice Communication with balancing](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_interservice_balancer.drawio.png)

如你所見，每個網路只有一個傳入存取，存取是開放給該網路中的平衡器。不過在這種情況下，分段就不再發揮作用，不同網段之間應用程式的存取控制，是透過平衡器在 OSI 模型第 7 層執行的。

## 網路安全政策

組織必須定義一份「書面」政策，描述防火牆規則與基本允許的網路存取。
這份政策至少對下列人員有用：

- 網路管理員；
- 資安代表；
- IT 稽核人員；
- 資訊系統與軟體架構師；
- 開發人員；
- IT 管理員。

以類似的圖示來描述政策會很方便，資訊應盡可能簡潔明瞭地呈現。

### 個別政策條款的範例

網路政策中的範例，能協助同事快速理解哪些存取可能被允許、可以提出申請。

#### CI/CD 的權限

網路安全政策可以定義，例如軟體開發系統所允許的基本權限。以下範例說明這樣的政策可能的樣貌：
![CI-CD](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_repo.drawio.png)

#### 安全的日誌記錄

重要的是，當任何資訊系統遭入侵時，其日誌不會事後被攻擊者修改。為此可以這樣做：把日誌複製到獨立的伺服器，例如使用 syslog 協定，這樣攻擊者就無法修改日誌，因為 syslog 只允許在日誌中新增事件。
針對此活動的網路安全政策如下：
![Logging](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_logs.drawio.png)

在這個範例中，我們談的也包括可能包含安全事件的應用程式日誌，以及可能顯示攻擊跡象的其他潛在重要事件。

#### 監控系統的權限

假設某公司使用 Zabbix 作為 IT 監控系統，政策可能如下：
![Zabbix-Example](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Network_Segmentation_Cheat_Sheet_Monitoring.drawio.png)

## 實用連結

- 由 [sergiomarotco](https://github.com/sergiomarotco) 撰寫的完整網路分段 cheat sheet：[連結](https://github.com/sergiomarotco/Network-segmentation-cheat-sheet)。

## 參考資料

- [NIST SP 800-41 Rev. 1: Guidelines on Firewalls and Firewall Policy](https://csrc.nist.gov/pubs/sp/800/41/r1/final)
- [NIST SP 800-215: Guide to a Secure Enterprise Network Landscape](https://csrc.nist.gov/pubs/sp/800/215/final)
