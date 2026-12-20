# Web 服務安全 Cheat Sheet

## 簡介

本文旨在提供保護 Web 服務並防範 Web 服務相關攻擊的指引。

請注意，由於不同框架在實作上有所差異，本 cheat sheet 維持在高階層次。

## 傳輸機密性

傳輸機密性可防範針對往返伺服器之 Web 服務通訊的竊聽與中間人攻擊。

**規則**：所有與包含敏感功能、已驗證工作階段或傳輸敏感資料的 Web 服務之間，以及這些 Web 服務之間的通訊，都必須使用設定良好的 [TLS](https://en.wikipedia.org/wiki/Transport_Layer_Security) 加密。即使訊息本身已加密，仍建議這麼做，因為 [TLS](https://en.wikipedia.org/wiki/Transport_Layer_Security) 除了流量機密性之外，還提供許多好處，包括完整性保護、重放攻擊（replay）防禦與伺服器驗證。關於如何正確執行，請參閱 [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。

## 伺服器驗證

**規則**：必須使用 TLS 讓服務提供者向服務消費者進行驗證。服務消費者應驗證伺服器憑證是由受信任的機構簽發、未過期、未被撤銷、與服務的網域名稱相符，且伺服器已證明它擁有與公開金鑰憑證相關聯的私密金鑰（透過正確簽署某些內容，或成功解密以相關聯公開金鑰加密的內容）。

## 使用者驗證

使用者驗證用來確認嘗試連線到服務的使用者或系統的身分。這類驗證通常是 Web 服務容器的功能。

**規則**：若使用基本驗證（Basic Authentication），必須透過 [TLS](https://en.wikipedia.org/wiki/Transport_Layer_Security) 進行，但不建議使用基本驗證，因為它會在 HTTP 標頭中以明文（base64 編碼）洩漏機密。

**規則**：使用 [Mutual-TLS](https://en.wikipedia.org/wiki/Transport_Layer_Security) 的用戶端憑證驗證是一種常見的驗證形式，在適當時建議採用。請參閱：[Authentication Cheat Sheet](Authentication_Cheat_Sheet.md)。

## 傳輸編碼

[SOAP](https://en.wikipedia.org/wiki/SOAP) 編碼樣式的用途，是將軟體物件間的資料轉換為 XML 格式，並可再轉換回來。

**規則**：用戶端與伺服器之間必須強制使用相同的編碼樣式。

## 訊息完整性

這是針對靜態資料（data at rest）。傳輸中資料的完整性可以輕易地由 [TLS](https://en.wikipedia.org/wiki/Transport_Layer_Security) 提供。

使用[公開金鑰密碼學](https://en.wikipedia.org/wiki/Public-key_cryptography)時，加密確實能保證機密性，但無法保證完整性，因為接收者的公開金鑰是公開的。基於相同理由，加密也無法確保傳送者的身分。

**規則**：對於 XML 資料，請使用 XML 數位簽章，以傳送者的私密金鑰提供訊息完整性。接收者可以使用傳送者的數位憑證（公開金鑰）來驗證這個簽章。

## 訊息機密性

要保持機密的資料元素，必須使用強加密演算法與足夠的金鑰長度來加密，以阻止暴力破解。

**規則**：包含敏感資料的訊息必須使用強加密演算法加密。這可以是傳輸加密或訊息加密。

**規則**：包含敏感資料且在接收後必須維持加密的靜態訊息，必須使用強資料加密，而不只是傳輸加密。

## 授權

Web 服務需要以與 Web 應用程式授權使用者相同的方式來授權 Web 服務用戶端。Web 服務需要確保用戶端獲授權，可對所請求的資料（細粒度）執行特定動作（粗粒度）。

**規則**：Web 服務應授權其用戶端是否有權使用相關方法。在驗證挑戰之後，Web 服務應檢查請求實體的權限，確認其是否有權存取所請求的資源。這應在每個請求上進行，並且對敏感資源（例如密碼變更、電子郵件等主要聯絡資訊、實體地址、付款或配送指示）加上挑戰回應式（challenge-response）的授權機制。

**規則**：確保只有 Web 服務管理員可以存取 Web 服務應用程式內的管理與維運功能。理想情況下，任何管理功能都應位於與被管理的 Web 服務完全分離的應用程式中，藉此將一般使用者與這些敏感功能完全隔開。

## 結構描述驗證

結構描述（schema）驗證會強制執行結構描述所定義的限制與語法。

**規則**：Web 服務必須依據其相關聯的 XML 結構描述定義（[XSD](https://www.w3schools.com/xml/schema_intro.asp)）驗證 [SOAP](https://en.wikipedia.org/wiki/SOAP) 酬載。

**規則**：為 [SOAP](https://en.wikipedia.org/wiki/SOAP) Web 服務定義的 [XSD](https://www.w3schools.com/xml/schema_intro.asp)，至少應定義每個允許傳入與傳出 Web 服務的參數之最大長度與字元集。

**規則**：為 [SOAP](https://en.wikipedia.org/wiki/SOAP) Web 服務定義的 [XSD](https://www.w3schools.com/xml/schema_intro.asp)，應為所有固定格式的參數（例如郵遞區號、電話號碼、清單值等）定義嚴格（理想上為允許清單）的驗證模式。

## 內容驗證

**規則**：和任何 Web 應用程式一樣，Web 服務在使用輸入前需要先驗證。對 XML 輸入的內容驗證應包括：

- 驗證是否有格式錯誤的 XML 實體。
- 防範 [XML Bomb 攻擊](https://en.wikipedia.org/wiki/Billion_laughs_attack)的驗證。
- 使用嚴格的允許清單（allowlist）驗證輸入。
- 防範[外部實體攻擊](https://owasp.org/www-community/vulnerabilities/XML_External_Entity_%28XXE%29_Processing)的驗證。

## 輸出編碼

Web 服務需要確保傳送給用戶端的輸出經過編碼，使其被當成資料而非腳本來處理。當 Web 服務的用戶端直接或透過 AJAX 物件間接使用輸出來呈現 HTML 頁面時，這一點變得相當重要。

**規則**：所有輸出編碼的規則皆適用，詳見 [Cross Site Scripting Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)。

## 病毒防護

[SOAP](https://en.wikipedia.org/wiki/SOAP) 提供將檔案與文件附加到 [SOAP](https://en.wikipedia.org/wiki/SOAP) 訊息的能力。這讓駭客有機會在這些 [SOAP](https://en.wikipedia.org/wiki/SOAP) 訊息中附加病毒與惡意程式。

**規則**：確保已安裝病毒掃描技術，且最好採用內嵌（inline）方式，讓檔案與附件在儲存到磁碟之前即可被檢查。

**規則**：確保病毒掃描技術定期更新至最新的病毒定義／規則。

## 訊息大小

與 Web 應用程式一樣，Web 服務也可能成為 DoS 攻擊的目標，攻擊者會自動向 Web 服務傳送數千個大型 [SOAP](https://en.wikipedia.org/wiki/SOAP) 訊息。這會使應用程式癱瘓而無法回應合法訊息，甚至可能將其完全擊垮。

**規則**：[SOAP](https://en.wikipedia.org/wiki/SOAP) 訊息大小應限制在適當的上限內。較大的上限（或完全沒有上限）會增加 DoS 攻擊成功的機率。

## 可用性

### 資源限制

在正常運作期間，Web 服務需要運算能力，例如 CPU 週期與記憶體。由於故障或遭受攻擊，Web 服務可能需要過多資源，導致主機系統不穩定。

**規則**：依據預期的服務速率限制 Web 服務可使用的 CPU 週期數，以維持系統穩定。

**規則**：限制 Web 服務可使用的記憶體量，以避免系統記憶體耗盡。在某些情況下，主機系統可能會開始終止行程以釋放記憶體。

**規則**：限制同時開啟的檔案、網路連線與已啟動行程的數量。

### 訊息吞吐量

吞吐量（throughput）代表在特定時間內所處理的 Web 服務請求數量。

**規則**：依據經過測試的服務容量以及每個操作的成本，強制執行請求速率與執行時間限制。對成本高的操作調整更嚴格的限制，並遵循 [OWASP 關於資源消耗的指引](https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/#how-to-prevent)。單靠最大化吞吐量無法防止資源耗盡。

### XML 阻斷服務防護

XML 阻斷服務可能是針對 Web 服務最嚴重的攻擊。因此 Web 服務必須提供以下驗證：

**規則**：驗證遞迴式酬載。

**規則**：驗證過大的酬載。

**規則**：防範 [XML 實體展開](XML_Security_Cheat_Sheet.md#xml-entity-expansion)。

**規則**：拒絕超過設定長度限制的 XML 元素名稱。SOAP action 識別碼與 XML 元素名稱是不同的東西；例如，[SOAP 1.2 Action feature](https://www.w3.org/TR/soap12-part2/#ActionFeature) 使用 URI 值來引導訊息的分派或路由。

這項防護應由您的 XML 剖析器／結構描述驗證器提供。為了確認，請建立測試案例，確保您的剖析器能抵抗這些類型的攻擊。

## 端點安全設定檔

**規則**：將 Web Services Interoperability（WS-I）Basic Profile 的符合性視為互通性需求，而非安全基準。其[安全性章節](https://docs.oasis-open.org/ws-brsp/BasicProfile/v1.2/BasicProfile-v1.2.html#_Toc392058316)允許在沒有安全對策的情況下仍視為符合的服務。請另外強制執行上述的傳輸安全、驗證、授權與資源限制。

## 參考資料

- [NIST SP 800-95: Guide to Secure Web Services](https://csrc.nist.gov/pubs/sp/800/95/final)
- [W3C XML Encryption Syntax and Processing Version 1.1](https://www.w3.org/TR/xmlenc-core1/)
