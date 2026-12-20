# 使用者隱私保護 Cheat Sheet

## 簡介

這份 OWASP Cheat Sheet 介紹網頁開發者可以運用的緩解方法，用來保護使用者免於各種可能破壞其隱私與匿名性的潛在威脅與侵害。本 Cheat Sheet 聚焦於使用者在使用線上服務時可能面臨的隱私與匿名性威脅，特別是在社群網路與通訊平台等情境中。

## 指引

### 強健的密碼學

任何處理使用者身分、私人資訊或通訊內容的線上平台，都必須使用強健的密碼學來保護。使用者的通訊在傳輸與儲存時都必須加密。使用者的機密（例如密碼）也必須使用強健、抗碰撞（collision-resistant）且工作因子（work factor）可遞增的雜湊演算法來保護，以大幅降低憑證外洩的風險，並提供適當的完整性控制。

為了保護傳輸中的資料，開發者必須使用並遵循 TLS/SSL 的最佳實務，例如經過驗證的憑證、受到適當保護的私密金鑰、只使用強健的加密套件、對使用者提供清楚且有資訊量的警告，以及足夠的金鑰長度。私人資料在儲存時必須使用長度足夠的金鑰加密，並處於嚴格的存取條件下，包括技術面與程序面。無論使用者憑證在儲存時是否已加密，都必須經過雜湊。

關於強健密碼學與最佳實務的詳細指南，請閱讀下列 OWASP 參考資料：

1. [Cryptographic Storage Cheat Sheet](Cryptographic_Storage_Cheat_Sheet.md)。
2. [Authentication Cheat Sheet](Authentication_Cheat_Sheet.md)。
3. [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。
4. [Guide to Cryptography](https://wiki.owasp.org/index.php/Guide_to_Cryptography)。
5. [Testing for TLS/SSL](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/09-Testing_for_Weak_Cryptography/01-Testing_for_Weak_Transport_Layer_Security/)。

### 支援 HTTP Strict Transport Security

HTTP Strict Transport Security（HSTS）是由伺服器設定的 HTTP 標頭，向使用者代理程式（user agent）表明只接受安全（HTTPS）連線，促使使用者代理程式把所有不安全的 HTTP 連結改為 HTTPS，並迫使遵循規範的使用者代理程式以失敗即安全（fail-safe）的方式，拒絕任何使用者不信任的 TLS/SSL 連線。

HSTS 在主流的使用者代理程式（例如 Mozilla Firefox 與 Google Chrome）上的支援程度中等。儘管如此，對於一直擔心遭到監視與中間人攻擊（Man in the Middle Attack）的使用者來說，它仍然非常有用。

如果對所有使用者強制啟用 HSTS 不切實際，網頁開發者至少應該讓使用者有選擇啟用它的權利，供想使用它的人使用。

關於 HSTS 的更多細節，請參閱：

1. [HTTP Strict Transport Security in Wikipedia](https://en.wikipedia.org/wiki/HTTP_Strict_Transport_Security)。
2. [IETF for HSTS RFC](https://tools.ietf.org/html/rfc6797)。
3. [OWASP Appsec Tutorial Series - Episode 4: Strict Transport Security](http://www.youtube.com/watch?v=zEV3HOuM_Vw)。

### 數位憑證固定（Certificate Pinning）

憑證固定會限制用戶端對某個主機所接受的憑證或公開金鑰。它可以防範錯誤簽發的憑證，但如果用戶端仍預期舊的固定值，憑證或金鑰輪替可能造成服務中斷。只有在少數情況下才考慮使用固定，例如你同時控制 App 與伺服器、並能安全更新固定值的原生行動 App。完整的決策準則請參閱 [Pinning Cheat Sheet](Pinning_Cheat_Sheet.md#when-do-you-perform-pinning)。

網站已無法再使用 HTTP Public Key Pinning（HPKP）在 Chrome 或 Firefox 中設定固定值。[Chrome 72 移除了 HPKP](https://developer.chrome.com/blog/chrome-72-deps-rems)，而 [Firefox 72 開始忽略 HPKP 標頭](https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/72#security)。例如，Chrome 會[對特定 Google 網站強制執行它自己的固定值](https://www.chromium.org/Home/chromium-security/education/tls/)。

關於 HTTPS 的部署指引，請參閱 [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。

### 恐慌模式（Panic Modes）

恐慌模式是指，受到威脅的使用者在直接受迫要交出帳號憑證時，可以轉而使用的模式。

讓使用者能夠建立恐慌模式，可以幫助他們度過這類威脅，特別是在世界上動盪的地區。遺憾的是，世界各地有許多使用者所面對的威脅類型，是大多數網頁開發者所不知道或沒有納入考量的。

恐慌模式的例子包括：處於危難的使用者可以在受威脅時刪除其資料、登入假的收件匣／帳號／系統，或觸發備份／上傳／隱藏敏感資料的機制。

應實作哪一種恐慌模式，會因應用程式類型而異。像 VeraCrypt 這類磁碟加密軟體，可能實作一種恐慌模式：當使用者輸入其脅迫密碼時，啟動一個假的系統磁碟分割區。

電子郵件供應商可能實作一種恐慌模式，隱藏預先定義的敏感郵件或聯絡人，只允許閱讀無害的郵件訊息（通常由使用者自行定義），同時避免恐慌模式取代真正的帳號。

關於恐慌模式的一項重要提醒是，它們必須不容易被發現，若可能的話最好完全無法被發現。身處受害者恐慌模式內的對手，必須沒有任何方法（或盡可能少的可能性）得知真相。這表示一旦進入恐慌模式，大多數非敏感的正常操作都必須允許繼續進行（例如收發電子郵件），並且必須能夠從原本的恐慌模式內再建立更多的恐慌模式（如果對手嘗試在受害者的恐慌模式上建立恐慌模式卻失敗了，對手就會知道自己已經身處恐慌模式中，並可能企圖傷害受害者）。

另一種解法是，防止使用者帳號內產生恐慌模式，轉而讓對手更難以偽造。例如，只能透過帶外（Out Of Band）方式建立，而且對手必須無從得知某個特定帳號已存在恐慌模式。

恐慌模式的實作必須始終以迷惑對手為目標，防止對手觸及受害者真正的帳號／敏感資料，並防止發現某個特定帳號已存在的任何恐慌模式。

關於 VeraCrypt 隱藏作業系統模式的更多細節，請參閱：

- [VeraCrypt Hidden Operating System](https://www.veracrypt.fr/en/Hidden%20Operating%20System.html)。

### 遠端工作階段失效

當使用者的設備遺失、遭竊或被沒收，或疑似遭到 cookie 竊取時，如果使用者能夠檢視目前的線上工作階段（session），並中斷／使任何可疑而殘留的工作階段失效，將會非常有幫助，特別是屬於遭竊或被沒收設備的工作階段。如果使用者懷疑其工作階段資訊在中間人攻擊中遭竊，遠端工作階段失效也有幫助。

關於工作階段管理的細節，請參閱：

- [OWASP Session Management Cheat Sheet](Session_Management_Cheat_Sheet.md)。

### 允許來自匿名網路的連線

像 Tor Project 這類匿名網路，為世界上動盪地區的使用者提供了擺脫監視、取得資訊或突破審查障礙的絕佳機會。在動盪地區的行動人士，往往使用這類網路來舉報不公義，或向世界其他地方傳送未經審查的資訊，特別是透過社群網路、影音串流網站與電子郵件供應商等媒介。

網頁開發者與網路管理員必須想盡一切辦法，讓使用者能夠從這類網路後方存取服務，而且任何針對這類匿名網路所訂定的政策，都需要就其對世界各地人們的影響，審慎地重新評估。

如果可能，應用程式開發者應嘗試整合這些匿名網路，或讓應用程式易於與之結合，例如支援 SOCKS 代理伺服器或整合函式庫（例如 Android 的 OnionKit）。

關於匿名網路及其所提供的使用者保護，更多資訊請參閱：

1. [The Tor Project](https://www.torproject.org)。
2. [I2P Network](http://www.i2p2.de)。
3. [OnionKit: Boost Network Security and Encryption in your Android Apps](https://github.com/guardianproject/OnionKit)。

### 防止 IP 位址洩漏

當保護使用者在考量範圍內時，防止使用者 IP 位址洩漏相當重要。任何代管外部第三方內容（例如大頭貼、簽名檔或照片附件）的應用程式，都必須考量讓使用者能夠阻止第三方內容在應用程式頁面中載入的好處。

例如，如果可以把第三方外部網域的圖片嵌入使用者的動態消息或時間軸，對手就可能把圖片放在自己的網域上，並觀察對該圖片的 HTTP 請求，藉此找出受害者的真實 IP 位址。

許多網頁應用程式需要使用者內容才能運作，這作為一種業務流程是完全可以接受的；不過，建議網頁開發者考慮讓使用者能選擇封鎖外部內容，作為預防措施。這主要適用於社群網路與論壇，但也可能適用於網頁電子郵件，因為 HTML 格式的郵件中可以嵌入圖片。

含有第三方圖片的 HTML 格式郵件也存在類似的問題，不過大多數電子郵件用戶端與供應商預設都會封鎖第三方內容的載入，為使用者提供更好的隱私與匿名性保護。

### 誠實與透明

如果網頁應用程式無法為使用者提供足夠的法律或政治保護，或無法防止日誌等敏感資訊被濫用或揭露，就必須以清楚、易懂的方式向使用者據實說明，讓使用者能夠就是否應該使用該特定服務，做出有根據的選擇。

在不違反法律的前提下，如果外部單位要求移除或調查使用者的資訊，應該通知使用者。

誠實對於在網頁應用程式與其使用者之間培養信任文化大有助益，也讓世界各地許多使用者能夠審慎權衡自己的選擇，避免對世界上各種處境迥異地區的使用者造成傷害。

關於安全記錄（logging）的更多見解，請參閱：

- [OWASP Logging Cheat Sheet](Logging_Cheat_Sheet.md)

## 參考資料

- [RFC 6973: Privacy Considerations for Internet Protocols](https://www.rfc-editor.org/info/rfc6973/)
- [RFC 6797: HTTP Strict Transport Security (HSTS)](https://www.rfc-editor.org/info/rfc6797/)
