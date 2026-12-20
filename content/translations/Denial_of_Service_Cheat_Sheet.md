# 阻斷服務（Denial of Service）Cheat Sheet

## 簡介

本 Cheat Sheet 描述在不同層級處理阻斷服務（DoS）攻擊的方法論。由於執行 DoS 攻擊的方式有很多種，它也作為進一步討論與分析的平台。

### 基本概念

由於防禦 DoS 的方法不可能是一步到位的解決方案，開發者與應用程式／基礎設施架構師必須謹慎地發展 DoS 解決方案。他們必須記住，「可用性」是 [CIA 三要素](https://whatis.techtarget.com/definition/Confidentiality-integrity-and-availability-CIA)的基本組成部分。

  請記住，若互通流程中運算系統的每個部分沒有正確運作，你的基礎設施就會受害。成功的 DoS 攻擊會妨礙系統中各個實例或物件的可用性，最終可能使整個系統無法存取。

**為了確保系統具備韌性並能抵抗 DoS 攻擊，我們強烈建議依據功能、架構與效能（亦即應用程式面、基礎設施面與網路面），對你清單中的元件進行徹底的分析。**

![DDOSFlow](../assets/Denial_of_Service_Cheat_Sheet_FlowDDOS.png)

這份 DoS 系統清查，應找出 DoS 攻擊可能造成問題的潛在位置，並標示出任何單點故障（single point of failure），範圍從程式撰寫上的錯誤到資源耗盡都有可能。它應該讓你清楚了解有哪些問題存在（例如瓶頸等）。**為了解決問題，對你的環境有紮實的理解，是發展合適防禦機制的必要條件**。這些機制可以與下列方向配合：

1. 擴展選項（**向上（up）** = 內部硬體元件，**向外（out）** = 完整元件的數量）。
2. 既有的概念／邏輯技術（例如套用冗餘措施、艙壁隔離（bulk-heading）等，這些可擴充你的內部能力）。
3. 適用於你情況的成本分析。

本文件採用 CERT-EU 的特定指引結構來分析這個主題，你可能需要依情況調整。這並非完整的做法，但它能協助你建立基礎區塊，用來建構符合你需求的反 DoS 概念。

### 分析 DoS 攻擊面

在本 Cheat Sheet 中，我們將使用 CERT-EU 所記載的 DDOS 分類來檢視 DoS 系統弱點。它使用七層 OSI 模型，並聚焦於三個主要的攻擊面，即應用程式（Application）、工作階段（Session）與網路（Network）。

#### 1) 潛在 DoS 弱點概觀

重要的是要了解，在設計具備 DoS 韌性的解決方案時，這三種攻擊類別都需要納入考量：

 **應用程式攻擊**著重於透過耗盡資源，或在功能上使其無法使用，讓應用程式變得不可用。

 **工作階段（或協定）攻擊**著重於消耗伺服器資源，或是防火牆、負載平衡器等中介設備的資源。

 **網路（或容量型）攻擊**著重於使網路資源的頻寬飽和。

請注意，OSI 模型的第 1 層與第 2 層不包含在這個分類中，因此我們現在來討論這兩層，以及 DoS 如何應用於它們。

**實體層（physical layer）**由網路的網路硬體傳輸技術組成。它是網路中較高層功能之邏輯資料結構底下的基礎層。涉及實體層的典型 DoS 情境包含系統毀壞、阻礙與故障。例如，一位喬治亞的年長女性切斷了一條地下電纜，導致整個亞美尼亞失去網際網路連線。

**資料層（data layer）**是在廣域網路（WAN）中相鄰網路節點之間，或同一區域網路（LAN）網段上的節點之間傳輸資料的協定層。典型的 DoS 情境有 MAC 氾濫（針對交換器的 MAC 表）與 ARP 投毒。

在 **MAC 氾濫攻擊**中，交換器會被大量來源 MAC 位址各不相同的封包灌爆。這種攻擊的目標，是耗盡交換器用來儲存 MAC 與實體連接埠對照表（MAC 表）的有限記憶體，導致合法的 MAC 位址被清除，並迫使交換器進入故障轉移模式，變成像集線器（hub）一樣運作。一旦發生這種情況，所有資料都會被轉發到所有連接埠，造成資料外洩。

[本文件未來新增內容：與 DoS 相關的影響，以及簡明的補救文件]

在 **ARP 投毒攻擊**中，惡意行為者會在線路上發送偽造的 ARP（位址解析協定）訊息。如果攻擊者的 MAC 位址被連結到網路上某個合法裝置的 IP 位址，攻擊者就能攔截、修改或阻止原本要送給受害 IP 位址的資料。ARP 協定專屬於區域網路，並可能對有線通訊造成 DoS。

可以使用封包過濾技術來檢查傳輸中的封包，以識別並封鎖有問題的 ARP 封包。另一種做法是使用靜態 ARP 表，但事實證明它們難以維護。

## 應用程式攻擊

**應用層攻擊通常透過耗盡系統資源，或在功能上使其無法使用，讓應用程式變得不可用。**這些攻擊不需要消耗網路頻寬就能奏效。相反地，它們對應用程式伺服器施加營運上的壓力，使伺服器變得不可用、無法使用或失去功能。所有利用 OSI 第 7 層協定堆疊弱點的攻擊，通常都歸類為應用程式攻擊。它們是最難識別與緩解的。

[本文件未來新增內容：依類別列出所有攻擊。由於我們無法將補救措施與攻擊向量一對一對應，因此在討論行動要點之前，需要先把它們列出來。]

**慢速 HTTP 攻擊會非常緩慢且零碎地傳送 HTTP 請求，一次一個。在 HTTP 請求完整送達之前，伺服器會一直讓資源停滯，等待缺少的傳入資料。**到了某個時刻，伺服器會達到並行連線池的上限，造成 DoS。從攻擊者的角度來看，慢速 HTTP 攻擊執行成本低廉，因為只需要極少的資源。

### 軟體設計概念

- **先使用資源成本低的驗證**：我們希望盡快降低對這些資源的衝擊。成本較高（CPU、記憶體與頻寬）的驗證應該在之後才執行。
- **採用優雅降級（graceful degradation）**：這是在應用程式設計階段為了限制 DoS 衝擊而應遵循的核心概念。當系統或應用程式的某些部分損壞時，你需要繼續維持某種程度的功能。DoS 的主要問題之一，是它會導致整個系統突然且猛烈地終止應用程式。容錯的設計讓系統或應用程式在部分元件失效時，能夠繼續其預期的運作（可能在降低的層級上），而不是完全失效。
- **避免單點故障**：偵測並防止單點故障（SPOF）是抵抗 DoS 攻擊的關鍵。大多數 DoS 攻擊都假設系統存在 SPOF，會因系統被壓垮而失效。我們建議你採用無狀態（stateless）元件、使用冗餘系統、建立艙壁（bulkhead）以阻止故障在基礎設施中擴散，並確保在外部服務失效時系統仍能存活。[預防方式](https://www.baeldung.com/cs/distributed-systems-prevent-single-point-failure)
- **避免高度消耗 CPU 的操作**：發生 DoS 攻擊時，傾向使用大量 CPU 資源的操作可能嚴重拖累系統效能，並成為故障點。我們強烈建議你檢視程式碼的效能問題，包括你所使用的語言本身固有的問題。請參閱 [Java](https://www.theserverside.com/answer/How-to-fix-high-Java-CPU-usage-problems) [JVM-IBM](https://www.ibm.com/docs/en/baw/23.x?topic=issues-best-practices-high-jvm-cpu-utilization) 與 [Microsoft-IIS](https://learn.microsoft.com/en-us/troubleshoot/developer/webapps/iis/health-diagnostic-performance/troubleshoot-high-cpu-in-iis-app-pool)
- **處理例外**：發生 DoS 攻擊時，應用程式很可能會擲出例外，因此你的系統必須能優雅地處理它們。同樣地，DoS 攻擊假設被壓垮的系統無法以讓系統繼續運作的方式擲出例外。我們建議你檢視程式碼，確保例外都被妥善處理。請參閱 [Large-Scale-Systems](https://raygun.com/blog/errors-and-exceptions/) [Java](https://www.theserverside.com/blog/Coffee-Talk-Java-News-Stories-and-Opinions/Java-Exception-handling-best-practices) 與 [Java](https://www.digitalocean.com/community/tutorials/exception-handling-in-java)
- **防範溢位與下溢**：由於緩衝區溢位與下溢經常導致漏洞，學習如何防範它們是關鍵。[OWASP](https://owasp.org/www-community/vulnerabilities/Buffer_Overflow) [Overflow-Underflow-C](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/BufferOverflows.html) [Overflow](https://www.freecodecamp.org/news/buffer-overflow-attacks/)
- **執行緒**：避免需要等待大型任務完成才能繼續的操作。在這些情況下，非同步操作很有用。
- 找出耗用資源的頁面並事先規劃。

### 工作階段

- **依據閒置時間與最終逾時，限制伺服器端的工作階段時間**：（資源耗盡）雖然工作階段逾時大多是在工作階段安全與防止工作階段劫持的脈絡下被討論，它同時也是防止資源耗盡的重要措施。
- **限制綁定於工作階段的資訊儲存**：與工作階段相連的資料越少，使用者工作階段對網頁伺服器效能的負擔就越小。

### 輸入驗證

- **限制檔案上傳的大小與副檔名**：這個策略可以防止對檔案儲存空間，或將上傳檔案當作輸入的其他網頁應用程式功能（例如影像縮放、PDF 產生等）發動 DoS（資源耗盡）- [檢查清單](https://owasp.org/www-community/vulnerabilities/Unrestricted_File_Upload)。
- **限制請求總大小**：讓消耗資源型的 DoS 攻擊更難成功。（資源耗盡）
- **避免依輸入配置資源**：同樣是為了讓消耗資源型的 DoS 攻擊更難成功。（資源耗盡）
- **避免依輸入決定函式與執行緒的互動**：使用者輸入可能影響某個函式需要執行的次數，或 CPU 消耗的強度。依賴（未經過濾的）使用者輸入來配置資源，可能透過資源耗盡造成 DoS 情境。（資源耗盡）
- **避免可能發生災難性回溯的正規表示式**：在採用回溯的引擎上，具有巢狀或重疊量詞的模式（例如 `^(a+)+$`）在某些輸入下可能耗費指數級時間，因此單一的短請求就能讓一個 CPU 核心持續忙碌（[ReDoS](https://community.owasp.org/attacks/Regular_expression_Denial_of_Service_-_ReDoS)）。在可行時，優先選擇比對時間與輸入長度呈線性關係的引擎，例如 [RE2](https://github.com/google/re2)、[Go 的 `regexp`](https://pkg.go.dev/regexp) 或 [.NET 的 `RegexOptions.NonBacktracking`](https://learn.microsoft.com/en-us/dotnet/standard/base-types/backtracking-in-regular-expressions)。否則，請設定比對逾時（例如 .NET 的[逾時間隔](https://learn.microsoft.com/en-us/dotnet/standard/base-types/backtracking-in-regular-expressions#specify-a-time-out-interval)），並在比對前限制輸入長度。另請參閱[輸入驗證 Cheat Sheet](Input_Validation_Cheat_Sheet.md#regular-expressions-regex)。（資源耗盡）
- **以輸入為基礎的謎題**（如驗證碼 captcha 或簡單的數學題）經常被用來「保護」網頁表單。經典的例子是，張貼請求後會寄出電子郵件的網頁表單。驗證碼可以防止信箱被惡意攻擊者或垃圾郵件機器人灌爆。**謎題對於防範功能濫用有其作用，但這類技術無助於防禦 DoS 攻擊。**

### 存取控制

- **將驗證作為開放功能的手段**：最小權限原則在防止 DoS 攻擊方面可以扮演關鍵角色，方法是拒絕攻擊者以 DoS 技術存取可能造成損害的功能。
- **使用者鎖定**是攻擊者可以利用應用程式安全機制，透過濫用登入失敗而造成 DoS 的一種情境。

## 網路攻擊

關於網路攻擊的更多資訊，請參閱：

[Juniper](https://www.juniper.net/documentation/us/en/software/junos/denial-of-service/topics/topic-map/security-network-dos-attack.html)
[eSecurityPlanet](https://www.esecurityplanet.com/networks/types-of-ddos-attacks/)

[本 Cheat Sheet 未來新增內容：討論使網路頻寬飽和的攻擊。本質上屬於容量型。放大技術讓這些攻擊更有效。列出攻擊：NTP 放大、DNS 放大、UDP 氾濫、TCP 氾濫]

### 網路設計概念

- **避免單點故障**：見上文。
- **快取（Caching）**：資料被儲存起來，使未來對該資料的請求能被更快提供的概念。透過快取提供的資料越多，應用程式對頻寬耗盡就越有韌性。
- **將靜態資源託管在不同網域**，可以減少網頁應用程式上的 HTTP 請求數量。圖片與 JavaScript 是典型從不同網域載入的檔案。

### 速率限制

速率限制是控制往來於伺服器或元件的流量速率的程序。它可以在基礎設施層級以及應用程式層級實作。速率限制可以依據（有問題的）IP、IP 封鎖清單、地理位置等。

- **定義最低傳入資料速率**，並搭配請求讀取逾時，以緩解慢速 HTTP 攻擊；範例請參閱 [Apache 的最低速率與逾時控制](https://httpd.apache.org/docs/current/mod/mod_reqtimeout.html#requestreadtimeout)。最低速率設得太高，可能拒絕合法的慢速客戶端；設得太低，則會削弱對慢速傳送者的防護。請檢視記錄，以建立真實流量速率的基準線。
- **定義絕對的連線逾時**
- **定義最大傳入資料速率上限**，然後丟棄所有超過該速率的連線。
- **定義總頻寬大小上限**，以防止頻寬耗盡
- **定義負載上限**，指定在任何時間點可存取任何特定資源的使用者數量。

### ISP 層級的補救措施

- **使用邊緣路由器過濾無效的來源位址**，依據 RFC 2267，過濾以繞過封鎖清單為目的的 IP 偽造攻擊。
- **事先檢查你的 ISP 服務在 DDOS 方面的能力**（支援多個網際網路接入點、足夠的頻寬（xx-xxx Gbit/s），以及在應用層級進行流量分析與防禦的專用硬體）

### 全域層級的補救措施：商業雲端過濾服務

- 針對較大型的攻擊，請考慮 DDoS 過濾服務。請依你的可用性需求，[評估供應商的緩解容量與涵蓋範圍](https://www.cisa.gov/sites/default/files/2023-09/TLP%20CLEAR%20-DDOS%20Mitigations%20Guidance_508c.pdf)；不要假設存在固定的攻擊規模上限。
- **過濾服務**支援不同機制，以過濾惡意或不合規的流量
- **遵守相關的資料保護／隱私法規** - 許多供應商會將流量經由美國／英國路由

## 參考資料

- [CERT-EU：DDoS 概觀與事件回應指南](https://cert.europa.eu/static/WhitePapers/CERT-EU-SWP_14_09_DDoS_final.pdf)
- [Juniper：網路 DoS 攻擊](https://www.juniper.net/documentation/us/en/software/junos/denial-of-service/topics/topic-map/security-network-dos-attack.html)
