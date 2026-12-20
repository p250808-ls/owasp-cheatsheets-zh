# 工作階段管理（Session Management）Cheat Sheet

## 簡介

**網頁驗證、工作階段管理與存取控制**：

網頁工作階段（session）是一連串與同一位使用者相關的網路 HTTP 請求與回應交易。現代且複雜的網頁應用程式，需要在多個請求期間保留每位使用者的資訊或狀態。因此，工作階段提供了建立變數的能力，例如存取權限與在地化設定，這些變數會套用到使用者在工作階段期間與網頁應用程式的每一次互動。

網頁應用程式可以在使用者第一個請求之後，就建立工作階段來追蹤匿名使用者。例如維持使用者的語言偏好。此外，網頁應用程式也會在使用者通過驗證後使用工作階段。這確保能在後續任何請求中識別使用者，並能套用安全存取控制、授權存取使用者的私人資料，以及提升應用程式的可用性。因此，現今的網頁應用程式可以提供驗證前與驗證後的工作階段功能。

一旦建立了已驗證的工作階段，工作階段 ID（或權杖）就暫時等同於應用程式所使用最強的驗證方法，例如使用者名稱與密碼、通關密語、一次性密碼（OTP）、用戶端數位憑證、智慧卡，或生物特徵（如指紋或視網膜）。請參閱 OWASP [Authentication Cheat Sheet](Authentication_Cheat_Sheet.md)。

HTTP 是無狀態的協定（[RFC 9110, Section 3.3](https://www.rfc-editor.org/rfc/rfc9110#section-3.3)），每一組請求與回應都與其他網頁互動相互獨立。因此，為了引入工作階段的概念，必須實作工作階段管理功能，連結網頁應用程式中通常都有的驗證與存取控制（或授權）模組：

![SessionDiagram](../assets/Session_Management_Cheat_Sheet_Diagram.png)

工作階段 ID 或權杖，將使用者驗證憑證（以使用者工作階段的形式）與使用者的 HTTP 流量，以及網頁應用程式所強制執行的適當存取控制綁定在一起。現代網頁應用程式中這三個元件（驗證、工作階段管理與存取控制）的複雜度，再加上其實作與綁定掌握在網頁開發人員手中（因為網頁開發框架並未提供這些模組之間嚴格的關係），使得實作安全的工作階段管理模組非常具有挑戰性。

工作階段 ID 的洩漏、擷取、預測、暴力破解或固定（fixation），會導致工作階段劫持（或稱 sidejacking）攻擊，使攻擊者能在網頁應用程式中完全冒充受害使用者。攻擊者可以進行兩種類型的工作階段劫持攻擊：針對性攻擊與一般性攻擊。在針對性攻擊中，攻擊者的目標是冒充特定（或具特權）的網頁應用程式受害使用者。在一般性攻擊中，攻擊者的目標則是冒充（或取得存取權成為）網頁應用程式中任何有效或合法的使用者。

## 工作階段 ID 的屬性

為了保持已驗證的狀態並追蹤使用者在網頁應用程式內的進度，應用程式會提供使用者一個**工作階段識別碼**（工作階段 ID 或權杖），它在工作階段建立時被指派，並在工作階段期間由使用者與網頁應用程式共用與交換（在每個 HTTP 請求中傳送）。工作階段 ID 是一組 `name=value` 配對。

為了實作安全的工作階段 ID，識別碼（ID 或權杖）的產生必須符合下列屬性。

### 工作階段 ID 名稱指紋辨識

工作階段 ID 所使用的名稱不應過於具描述性，也不應提供有關 ID 用途與意義的不必要細節。

最常見的網頁應用程式開發框架所使用的工作階段 ID 名稱[很容易被辨識出指紋](https://wiki.owasp.org/index.php/Category:OWASP_Cookies_Database)，例如 `PHPSESSID`（PHP）、`JSESSIONID`（J2EE）、`CFID` 與 `CFTOKEN`（ColdFusion）、`ASP.NET_SessionId`（ASP .NET）等。因此，工作階段 ID 名稱可能洩漏網頁應用程式所使用的技術與程式語言。

建議將網頁開發框架預設的工作階段 ID 名稱，改為通用的名稱，例如 `id`。

### 工作階段 ID 熵

工作階段識別碼必須至少具備 `64 位元` 的熵（entropy），以防止暴力破解式的工作階段猜測攻擊。熵是指一個值的隨機性或不可預測性的程度。每增加一個熵的「位元」，可能的結果數量就加倍，這表示具有 64 位元熵的工作階段 ID 可以有 `2^64` 個可能的值。

必須使用強大的 [CSPRNG](https://en.wikipedia.org/wiki/Cryptographically_secure_pseudorandom_number_generator)（密碼學安全的偽隨機數產生器，Cryptographically Secure Pseudorandom Number Generator）來產生工作階段 ID。這能確保產生的值在所有可能的值之間均勻分布。否則，攻擊者可能利用統計分析技術找出工作階段 ID 產生方式的規律，實質上降低熵，使攻擊者更容易猜測或預測有效的工作階段 ID。

**注意**：

- 攻擊者暴力破解出有效工作階段 ID 的預期時間，取決於熵的位元數、有效工作階段的數量、工作階段過期時間，以及攻擊者的猜測速率等因素。
- 如果網頁應用程式產生的工作階段 ID 具有 64 位元的熵，假設攻擊者每秒可以嘗試 10,000 次猜測，而應用程式中有 100,000 個同時有效的工作階段，攻擊者預期需要花費約 585 年才能成功猜到有效的工作階段 ID。
- 有關攻擊者暴力破解工作階段識別碼預期時間的進一步分析，請見[這裡](https://owasp.org/www-community/vulnerabilities/Insufficient_Session-ID_Length#estimating-attack-time)。

### 工作階段 ID 長度

如同前面*工作階段 ID 熵*一節所述，工作階段 ID 的主要安全需求，是至少包含 `64 位元` 的熵，以防止暴力破解式的猜測攻擊。雖然工作階段 ID 的長度很重要，但真正確保安全的是熵。工作階段 ID 必須夠長，才能編碼足夠的熵，防止攻擊者猜測有效工作階段 ID 的暴力破解攻擊。

不同的編碼方式，對於相同的熵量可能產生不同的長度。工作階段 ID 常以十六進位編碼表示。使用十六進位編碼時，工作階段 ID 必須至少有 16 個十六進位字元，才能達到所需的 64 位元熵。使用不同的編碼時（例如 Base64 或 [Microsoft 針對 ASP.NET 工作階段 ID 的編碼](https://docs.microsoft.com/en-us/dotnet/api/system.web.sessionstate.sessionidmanager?redirectedfrom=MSDN&view=netframework-4.7.2)），可能需要不同數量的字元來表示最低 64 位元的熵。

需要特別注意的是，如果工作階段 ID 的任何部分是固定或可預測的，有效熵就會降低，長度可能需要增加來補償。例如，如果 16 個字元的十六進位工作階段 ID 有一半是固定的，那麼只剩下其餘 8 個字元是隨機的，僅提供 32 位元的熵，這不足以提供強大的安全性。為了維持安全，請確保整個工作階段 ID 都是隨機產生且不可預測的，或在 ID 的部分內容不是隨機時增加整體長度。

**注意**：

- 有關工作階段 ID 長度與工作階段 ID 熵之間關係的更多資訊，請見[這裡](https://owasp.org/www-community/vulnerabilities/Insufficient_Session-ID_Length#session-id-length-and-entropy-relationship)。

### 工作階段 ID 內容（或值）

工作階段 ID 的內容（或值）必須是無意義的，以防止資訊洩漏攻擊，也就是攻擊者能夠解碼 ID 的內容，並擷取有關使用者、工作階段或網頁應用程式內部運作的細節。

在用戶端，工作階段 ID 必須只是一個識別碼，其值絕不可包含敏感資訊或個人可識別資訊（PII）。若要進一步閱讀有關 PII 的資訊，請參閱 [Wikipedia](https://en.wikipedia.org/wiki/Personally_identifiable_information) 或這篇[文章](https://www.idshield.com/blog/identity-theft/what-pii-and-why-should-i-care/)。

與工作階段 ID 相關的意義與業務或應用程式邏輯，必須儲存在伺服器端，具體來說是儲存在工作階段物件，或工作階段管理資料庫或儲存庫中。

儲存的資訊可以包括用戶端 IP 位址、User-Agent、電子郵件、使用者名稱、使用者 ID、角色、權限等級、存取權限、語言偏好、帳號 ID、目前狀態、上次登入、工作階段逾時，以及其他內部工作階段細節。如果工作階段物件與屬性包含敏感資訊（例如信用卡號碼），則必須妥善加密並保護工作階段管理儲存庫。

建議使用你的語言或框架所建立的工作階段 ID。如果你需要建立自己的 sessionID，請使用至少 128 位元大小的密碼學安全偽隨機數產生器（CSPRNG），並確保每個 sessionID 都是唯一的。

## 工作階段管理的實作

工作階段管理的實作，定義了使用者與網頁應用程式之間，用來共用並持續交換工作階段 ID 的交換機制。HTTP 提供多種機制，可在網頁應用程式中維持工作階段狀態，例如 cookie（標準 HTTP 標頭）、URL 參數（URL 重寫，[RFC 3986](https://www.rfc-editor.org/rfc/rfc3986)）、GET 請求上的 URL 引數、POST 請求上的本文引數（如隱藏表單欄位（HTML 表單）），或專有的 HTTP 標頭。

首選的工作階段 ID 交換機制，應允許定義進階的權杖屬性，例如權杖的過期日期與時間，或細緻的使用限制。這是為什麼 cookie（[RFC 6265](https://www.rfc-editor.org/rfc/rfc6265)，它淘汰了 RFC 2965，並棄用了 `Cookie2` 與 `Set-Cookie2` 標頭欄位）是使用最廣泛的工作階段 ID 交換機制之一的原因，它提供了其他方法所沒有的進階功能。

使用某些特定的工作階段 ID 交換機制（例如將 ID 包含在 URL 中的機制），可能會洩漏工作階段 ID（在網頁連結與日誌、網頁瀏覽器歷史紀錄與書籤、Referer 標頭或搜尋引擎中），也會助長其他攻擊，例如 ID 的操縱或[工作階段固定攻擊](https://www.acrossecurity.com/papers/session_fixation.pdf)。

### 內建的工作階段管理實作

J2EE、ASP .NET、PHP 等網頁開發框架，都提供自己的工作階段管理功能與相關實作。建議使用這些內建的框架，而不是從頭自行打造，因為它們已在全球的多種網頁環境中使用，並經過網頁應用程式安全與開發社群長期的測試。

然而請注意，這些框架過去也出現過弱點與缺陷，因此一律建議使用可用的最新版本（它可能已修正所有眾所周知的弱點），並依照本文件所述的建議，檢視並變更預設設定以增強其安全性。

工作階段管理機制用來暫時儲存工作階段 ID 的儲存功能或儲存庫，必須是安全的，保護工作階段 ID 免於本機或遠端的意外洩漏或未經授權的存取。

### 伺服器端的工作階段權杖儲存

在嚴格控管的工作階段儲存區中，原樣儲存隨機的工作階段權杖可能是可以接受的，但任何能讀取它的人都可以重複使用尚未過期的權杖。高熵可防止猜測，但無法保護已暴露的權杖。如果你的威脅模型包含儲存區的唯讀洩漏，請改為儲存單向的驗證值（verifier）。針對相對應的 OAuth 存取權杖資料庫威脅，[RFC 6819 建議使用權杖雜湊](https://www.rfc-editor.org/rfc/rfc6819.html#section-4.3.2)。

一種做法是[識別碼與機密驗證值分離](https://auth.pilcrowonpaper.com/sessions)。cookie 同時攜帶這兩個值；伺服器儲存公開的查詢識別碼，以及驗證值完整的 SHA-256 雜湊。每次請求時，依識別碼查詢工作階段，對所提供的驗證值進行雜湊，並使用恆定時間比較（constant-time comparison）與儲存的雜湊進行比對。絕不要只接受識別碼作為驗證通過的證明。建立與驗證工作階段時，請使用一致的驗證值表示方式。對於這些隨機的驗證值，快速雜湊就足夠了；不需要使用密碼雜湊演算法。

請使用至少具有 128 位元熵的 CSPRNG 來產生權杖，或在分離設計中產生機密驗證值；依照 [OAuth 對產生憑證的指引](https://www.rfc-editor.org/rfc/rfc6749.html#section-10.10)，建議使用 160 位元或更多。請獨立於識別碼來產生驗證值；公開的識別碼不計入驗證值的熵。

單向儲存可防止僅含驗證值雜湊的工作階段紀錄與備份遭到唯讀洩漏。它無法防止 cookie 被竊取、工作階段紀錄被修改，或應用程式遭入侵。請勿將原始驗證值與其雜湊一起持久儲存。

無論採用哪種設計，都要限制對工作階段儲存區的存取，並對靜態的備份與複本加密。請遵循[工作階段日誌保護](#logging-sessions-life-cycle-monitoring-creation-usage-and-destruction-of-session-ids)與[工作階段更新指引](#renew-the-session-id-after-any-privilege-level-change)。

### 「使用」與「接受」的工作階段 ID 交換機制

網頁應用程式應使用 cookie 來管理工作階段 ID 的交換。如果使用者透過不同的交換機制（例如 URL 參數）提交工作階段 ID，網頁應用程式應避免接受它，作為阻止工作階段固定的防禦策略的一部分。

**注意**：

- 即使網頁應用程式使用 cookie 作為其預設的工作階段 ID 交換機制，它也可能同時接受其他交換機制。
- 因此，必須透過徹底的測試，確認網頁應用程式在處理與管理工作階段 ID 時目前接受的所有不同機制，並將接受的工作階段 ID 追蹤機制限制為僅 cookie。
- 過去，有些網頁應用程式使用 URL 參數，甚至在滿足某些條件時（例如識別出不支援 cookie 的網頁用戶端，或因使用者隱私考量而不接受 cookie），從 cookie 改用 URL 參數（透過自動 URL 重寫）。

### 傳輸層安全性

為了保護工作階段 ID 的交換免於網路流量中的主動竊聽與被動洩漏，整個網頁工作階段（而不僅是交換使用者憑證的驗證過程）都必須使用加密的 HTTPS（TLS）連線。對於支援的用戶端，可以透過 [HTTP Strict Transport Security (HSTS)](HTTP_Strict_Transport_Security_Cheat_Sheet.md) 來緩解此問題。

此外，必須使用 `Secure` [cookie 屬性](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies#Secure_and_HttpOnly_cookies)，以確保工作階段 ID 只透過加密通道交換。使用加密的通訊通道，也能保護工作階段免於某些工作階段固定攻擊，也就是攻擊者能夠攔截並操縱網頁流量，在受害者的網頁瀏覽器上注入（或固定）工作階段 ID 的攻擊。

以下這組最佳作法，著重於保護工作階段 ID（特別是使用 cookie 時），並協助在網頁應用程式中整合 HTTPS：

- 不要讓同一個工作階段從 HTTP 切換到 HTTPS，或反過來，因為這會讓工作階段 ID 以明文透過網路洩漏。
    - 重新導向到 HTTPS 時，請確保 cookie 是在重新導向發生**之後**才設定或重新產生的。
- 不要在同一個頁面中，或從同一個網域，混合加密與未加密的內容（HTML 頁面、圖片、CSS、JavaScript 檔案等）。
- 可能的話，避免從同一個主機同時提供公開的未加密內容與私密的加密內容。若需要不安全的內容，請考慮將其託管在另一個不安全的網域上。
- 實作 [HTTP Strict Transport Security (HSTS)](HTTP_Strict_Transport_Security_Cheat_Sheet.md) 以強制使用 HTTPS 連線。

有關安全實作 TLS 的更一般性指引，請參閱 OWASP [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。

需要強調的是，TLS 無法防範工作階段 ID 預測、暴力破解、用戶端竄改或固定；然而，它確實能有效防範攻擊者透過中間人攻擊攔截或竊取工作階段 ID。

## Cookie（瀏覽器 Cookie）

以 cookie 為基礎的工作階段 ID 交換機制，以 cookie 屬性的形式提供多種安全功能，可用來保護工作階段 ID 的交換：

### Secure 屬性

`Secure` cookie 屬性指示網頁瀏覽器僅透過加密的 HTTPS（SSL/TLS）連線傳送 cookie。這項工作階段保護機制是必要的，以防止工作階段 ID 透過 MitM（中間人，Man-in-the-Middle）攻擊洩漏。它確保攻擊者無法直接從網頁瀏覽器流量中擷取工作階段 ID。

即使強制網頁應用程式的通訊只使用 HTTPS（即使網頁應用程式主機上的 TCP/80 連接埠，也就是 HTTP，已關閉），若沒有設定 `Secure` cookie，仍無法防止工作階段 ID 洩漏：網頁瀏覽器可能被欺騙而透過未加密的 HTTP 連線洩漏工作階段 ID。攻擊者可以攔截並操縱受害使用者的流量，並注入一個指向網頁應用程式的 HTTP 未加密參照，迫使網頁瀏覽器以明文送出工作階段 ID。

另請參閱：[SecureFlag](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies#Secure_and_HttpOnly_cookies)

### HttpOnly 屬性

`HttpOnly` cookie 屬性指示網頁瀏覽器不允許指令碼（例如 JavaScript 或 VBscript）透過 DOM 的 document.cookie 物件存取 cookie。這項工作階段 ID 保護是必要的，以防止透過 XSS 攻擊竊取工作階段 ID。然而，如果 XSS 攻擊與 CSRF 攻擊結合，傳送給網頁應用程式的請求會包含工作階段 cookie，因為瀏覽器在傳送請求時一律會包含 cookie。`HttpOnly` cookie 只保護 cookie 的機密性；攻擊者無法在 XSS 攻擊的情境之外，離線使用它。

請參閱 OWASP [XSS (Cross Site Scripting) Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)。

另請參閱：[HttpOnly](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies#Secure_and_HttpOnly_cookies)

### SameSite 屬性

`SameSite` 屬性控制瀏覽器是否隨跨站請求一併傳送 cookie。`SameSite=Strict` 排除跨站請求，而 `SameSite=Lax` 則允許使用安全 HTTP 方法的頂層跨站導覽。請將 `SameSite` 視為[針對 CSRF 的縱深防禦](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md#samesite-cookie-attribute)，而不是 CSRF 權杖的替代品。工作階段 cookie 必須明確設定 `SameSite=Strict`（首選）或 `SameSite=Lax`。絕不要在沒有 `Secure` 的情況下使用 `SameSite=None`，也不要依賴瀏覽器預設值，因為它會因瀏覽器與版本而異。

另請參閱：[SameSite](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie#samesitesamesite-value)

### Cookie 名稱前綴

使用 cookie 名稱前綴，在瀏覽器層級將 cookie 與安全屬性綁定（[RFC 6265bis §4.1.3](https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis)）：

- `__Host-` — cookie 必須以 `Secure` 設定、不得有 `Domain` 屬性，且必須使用 `Path=/`。可防止子網域偽造與 HTTPS 降級攻擊。**建議用於工作階段 ID。**
- `__Secure-` — cookie 必須以 `Secure` 設定。僅在需要子網域共用時使用。

範例：

```http
Set-Cookie: __Host-SessionID=<value>; Secure; HttpOnly; SameSite=Strict; Path=/
```

### Domain 與 Path 屬性

[`Domain` cookie 屬性](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#Directives)指示網頁瀏覽器僅將 cookie 傳送給指定的網域及所有子網域。如果沒有設定該屬性，預設 cookie 只會被傳送到來源伺服器。[`Path` cookie 屬性](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#Directives)指示網頁瀏覽器僅將 cookie 傳送給網頁應用程式內指定的目錄或子目錄（或路徑或資源）。如果沒有設定該屬性，預設 cookie 只會針對所請求並設定該 cookie 之資源的目錄（或路徑）傳送。

建議對這兩個屬性使用狹窄或受限的範圍。如此一來，不應設定 `Domain` 屬性（將 cookie 限制在來源伺服器），而 `Path` 屬性則應盡可能嚴格地設為使用該工作階段 ID 的網頁應用程式路徑。

將 `Domain` 屬性設為過於寬鬆的值（例如 `example.com`），會讓攻擊者能夠對屬於同一網域的不同主機與網頁應用程式之間的工作階段 ID 發動攻擊，這稱為跨子網域 cookie。例如，`www.example.com` 中的弱點可能讓攻擊者取得 `secure.example.com` 的工作階段 ID。

此外，建議不要在同一網域上混用不同安全等級的網頁應用程式。其中一個網頁應用程式中的弱點，可能讓攻擊者利用寬鬆的 `Domain` 屬性（如 `example.com`），為同一網域上不同的網頁應用程式設定工作階段 ID，這是可用於[工作階段固定攻擊](https://www.acrossecurity.com/papers/session_fixation.pdf)的技術。

雖然 `Path` 屬性允許在同一主機上使用不同路徑的不同網頁應用程式之間隔離工作階段 ID，但仍強烈建議不要在同一主機上執行不同的網頁應用程式（尤其是來自不同安全等級或範圍者）。這些應用程式可以使用其他方法（例如 `document.cookie` 物件）存取工作階段 ID。此外，任何網頁應用程式都可以為該主機上的任何路徑設定 cookie。

Cookie 容易受到 DNS 欺騙／劫持／投毒攻擊，攻擊者可以操縱 DNS 解析，迫使網頁瀏覽器洩漏特定主機或網域的工作階段 ID。

### Expire 與 Max-Age 屬性

以 cookie 為基礎的工作階段管理機制，可以使用兩種類型的 cookie：非持久性（或工作階段）cookie，以及持久性 cookie。如果 cookie 帶有 [`Max-Age`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#Directives)（優先於 `Expires`）或 [`Expires`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#Directives) 屬性，就會被視為持久性 cookie，並由網頁瀏覽器儲存在磁碟上，直到過期時間。

當驗證不需要跨瀏覽器工作階段持續存在時，請使用非持久性 cookie，但不要依賴關閉瀏覽器來結束已驗證的工作階段。具有[工作階段還原功能的瀏覽器，在關閉後可能保留工作階段 cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)。請在伺服器上強制執行[工作階段過期](#session-expiration)，並在使用者登出時使工作階段失效；單靠刪除 cookie，並不會使被竊取的工作階段 ID 副本失效。

- 確保敏感資訊不會被洩漏：不要讓它持久存在、將其加密，並且僅在需要的期間儲存
- 確保無法透過操縱 cookie 來進行未經授權的活動
- 確保設定 secure 旗標，以防止在網路上以不安全的方式意外傳輸
- 判斷應用程式程式碼中所有的狀態轉換是否都正確檢查 cookie，並強制使用它們
- 如果在 cookie 中持久存放敏感資料，應確保整個 cookie 都已加密
- 定義應用程式所使用的所有 cookie、它們的名稱，以及為什麼需要它們

## HTML5 Web Storage API（網頁儲存）

Web Hypertext Application Technology Working Group（WHATWG）將 HTML5 Web Storage API，也就是 `localStorage` 與 `sessionStorage`，描述為在用戶端儲存名稱－值配對的機制。
與 HTTP cookie 不同，`localStorage` 與 `sessionStorage` 的內容不會被瀏覽器自動隨請求或回應共用，而是用於在用戶端儲存資料。

### localStorage API（本機儲存）

> [!WARNING]
> 不要將驗證權杖、工作階段 ID、JWT、重新整理權杖（refresh token）或任何憑證儲存在 `localStorage` 或 `sessionStorage` 中。在該來源（origin）中執行的任何 JavaScript 都可以存取這些 API，因此單一 XSS 弱點就會洩漏每一個權杖。請使用 `HttpOnly; Secure; SameSite=Strict` cookie（首選）或 Backend-for-Frontend（BFF）模式。請參閱 [OAuth 2.0 for Browser-Based Apps](https://datatracker.ietf.org/doc/html/draft-ietf-oauth-browser-based-apps)。

#### 範圍

使用 `localStorage` API 儲存的資料，可由從同一來源載入的頁面存取，來源的定義是協定（`https://`）、主機（`example.com`）、連接埠（`443`）以及網域／領域（`example.com`）。
這提供與在 cookie 上使用 `secure` 旗標相似的資料存取方式，意即從 `https` 儲存的資料無法透過 `http` 取得。由於可能有來自不同視窗／執行緒的並行存取，使用 `localStorage` 儲存的資料可能受到共用存取問題（例如競爭條件）的影響，應被視為非鎖定的（[Web Storage API Spec](https://html.spec.whatwg.org/multipage/webstorage.html#the-localstorage-attribute)）。

#### 持續時間

使用 `localStorage` API 儲存的資料，會跨瀏覽工作階段持續存在，延長了其他系統使用者可能存取到它的時間範圍。

#### 離線存取

標準並不要求 `localStorage` 資料必須靜態加密（encrypted-at-rest），這意味著可能可以直接從磁碟存取這些資料。

#### 使用情境

WHATWG 建議將 `localStorage` 用於需要跨視窗或分頁、跨多個工作階段存取的資料，以及基於效能考量可能需要儲存大量（數 MB）資料的情況。

### sessionStorage API（工作階段儲存）

#### 範圍

`sessionStorage` API 將資料儲存在呼叫它的視窗情境內，這意味著分頁 1 無法存取從分頁 2 儲存的資料。
此外，與 `localStorage` API 一樣，使用 `sessionStorage` API 儲存的資料，可由從同一來源載入的頁面存取，來源的定義是協定（`https://`）、主機（`example.com`）、連接埠（`443`）以及網域／領域（`example.com`）。
這提供與在 cookie 上使用 `secure` 旗標相似的資料存取方式，意即從 `https` 儲存的資料無法透過 `http` 取得。

#### 持續時間

`sessionStorage` API 僅在目前瀏覽工作階段期間儲存資料。分頁一關閉，該資料就無法再被取得。但如果瀏覽器分頁被重複使用或保持開啟，這不一定能防止存取。資料也可能在記憶體中持續存在，直到發生垃圾回收事件。

#### 離線存取

標準並不要求 `sessionStorage` 資料必須靜態加密（encrypted-at-rest），這意味著可能可以直接從磁碟存取這些資料。

#### 使用情境

WHATWG 建議將 `sessionStorage` 用於與工作流程的單一實例相關的資料，例如訂票的詳細資訊，但在其他分頁中可能同時進行多個工作流程的情況。與視窗／分頁綁定的特性，可避免資料在不同分頁的工作流程之間外洩。

### 參考資料

- [Web Storage API（網頁儲存 API）](https://developer.mozilla.org/en-US/docs/Web/API/Web_Storage_API/Using_the_Web_Storage_API)
- [LocalStorage API（本機儲存）](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage)
- [SessionStorage API（工作階段儲存）](https://developer.mozilla.org/en-US/docs/Web/API/Window/sessionStorage)
- [WHATWG Web Storage 規格](https://html.spec.whatwg.org/multipage/webstorage.html#webstorage)

## Web Workers（網頁背景執行緒）

Web Workers 在獨立的全域情境中執行 JavaScript。主視窗與 worker 透過 [`postMessage()`](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers#sending_messages_to_and_from_a_dedicated_worker) 以訊息進行通訊。

### 使用情境

當不需要在頁面重新整理後仍保留機密時，worker 可以將機密保存在記憶體中。若要將機密與主視窗隔離，請在 worker 內取得它、在那裡執行與機密相關的操作，且絕不將機密回傳給主視窗。

這種隔離可以減少對既有機密的直接存取，但並不能使應用程式免受 XSS 攻擊。惡意的頁面程式碼仍可以請求與機密相關的操作並讀取其結果。[OAuth 瀏覽器應用程式指引](https://www.rfc-editor.org/rfc/rfc10017.html#section-8.3)也說明，隔離既有的重新整理權杖，並不能防止惡意程式碼透過另一個授權流程取得新的權杖。

只有在瀏覽器端程式碼需要與機密相關的操作時，才使用 worker。請公開狹窄的訊息介面，並在伺服器上強制執行授權。Worker 隔離無法取代 XSS 防範或伺服器端的工作階段控制；當瀏覽器不需要處理權杖時，請優先使用 HttpOnly cookie 或由後端保管權杖。

## 工作階段 ID 生命週期

### 工作階段 ID 的產生與驗證：寬鬆與嚴格的工作階段管理

與工作階段固定弱點相關，網頁應用程式的工作階段管理機制有兩種類型：寬鬆（permissive）與嚴格（strict）。寬鬆機制允許網頁應用程式一開始就接受使用者設定的任何工作階段 ID 值為有效，並為其建立新的工作階段；而嚴格機制則強制網頁應用程式只接受先前由網頁應用程式自己產生的工作階段 ID 值。

如果可能，工作階段權杖應由網頁伺服器處理，或透過密碼學安全的隨機數產生器產生。

雖然目前最常使用的是嚴格機制（較安全），但 [PHP 預設為寬鬆](https://wiki.php.net/rfc/session-use-strict-mode)。開發人員必須確保網頁應用程式在某些情況下不會使用寬鬆機制。網頁應用程式絕不應接受它從未產生過的工作階段 ID，一旦收到這樣的 ID，應該產生並向使用者提供新的有效工作階段 ID。此外，這種情況應被偵測為可疑活動，並產生警示。

### 將工作階段 ID 當作任何其他使用者輸入來管理

工作階段 ID 必須被視為不受信任，如同網頁應用程式處理的任何其他使用者輸入，且必須被徹底地驗證與核實。依所使用的工作階段管理機制而定，工作階段 ID 會以 GET 或 POST 參數、在 URL 中，或在 HTTP 標頭（例如 cookie）中被接收。如果網頁應用程式在處理之前沒有驗證並過濾掉無效的工作階段 ID 值，這些值就可能被用來利用其他網頁弱點，例如在工作階段 ID 儲存於關聯式資料庫時的 SQL 注入，或在工作階段 ID 被儲存並由網頁應用程式隨後反射回來時的持久型 XSS。

### 在任何權限等級變更後更新工作階段 ID

在相關使用者工作階段內任何權限等級變更之後，網頁應用程式都必須更新或重新產生工作階段 ID。最常見且必須重新產生工作階段 ID 的情況，是在驗證過程中，因為使用者的權限等級從未驗證（或匿名）狀態，變成已驗證狀態，儘管在某些情況下仍未達到已授權狀態。需考慮的常見情境包括：密碼變更、權限變更，或在網頁應用程式內從一般使用者角色切換為管理員角色。對於網頁應用程式的所有敏感頁面，任何先前的工作階段 ID 都必須被忽略，對於受保護資源收到的每個新請求，只能指派目前的工作階段 ID，且舊的或先前的工作階段 ID 必須被銷毀。

最常見的網頁開發框架都提供更新工作階段 ID 的工作階段函式與方法，例如 `request.getSession(true)` 與 `HttpSession.invalidate()`（J2EE）、`Session.Abandon()` 與 `Response.Cookies.Add(new...)`（ASP .NET），或 `session_start()` 與 `session_regenerate_id(true)`（PHP）。

重新產生工作階段 ID 是防止[工作階段固定攻擊](https://www.acrossecurity.com/papers/session_fixation.pdf)所必需的：在這種攻擊中，攻擊者是在受害使用者的網頁瀏覽器上設定工作階段 ID，而不是像大多數其他基於工作階段的攻擊那樣蒐集受害者的工作階段 ID，且與使用 HTTP 或 HTTPS 無關。這項保護可減輕其他同樣可被用來發動工作階段固定攻擊的網頁弱點的影響，例如 HTTP 回應分割或 XSS（請見[這裡](https://media.blackhat.com/bh-eu-11/Raul_Siles/BlackHat_EU_2011_Siles_SAP_Session-Slides.pdf)與[這裡](https://media.blackhat.com/bh-eu-11/Raul_Siles/BlackHat_EU_2011_Siles_SAP_Session-WP.pdf)）。

一項補充建議是，在驗證前與驗證後使用不同的工作階段 ID 或權杖名稱（或一組工作階段 ID），使網頁應用程式能夠追蹤匿名使用者與已驗證使用者，而不會有在兩種狀態之間暴露或綁定使用者工作階段的風險。

### 風險事件後的重新驗證

在發生下列高風險事件後，網頁應用程式應要求重新驗證：

- 變更關鍵使用者資訊（例如密碼、電子郵件地址）
- 從新的或可疑的 IP 位址或裝置嘗試登入
- 帳號復原流程（例如密碼重設或偵測到帳號遭入侵）

有關在這些事件後實作重新驗證的最佳作法，請參閱 Authentication Cheat Sheet 中的[風險事件後的重新驗證](Authentication_Cheat_Sheet.md#re-authentication-after-risk-events)一節

### 其他資源

- [Why Frequent Reauthentication Can Be a UX Pitfall](https://tailscale.com/blog/frequent-reauth-security?lid=5wso20mx4knj)，作者為 Tailscale

### 使用多個 Cookie 時的考量

如果網頁應用程式使用 cookie 作為工作階段 ID 交換機制，且為某個工作階段設定了多個 cookie，網頁應用程式必須先驗證所有 cookie（並強制它們之間的關係），才能允許存取使用者工作階段。

網頁應用程式常會在驗證前透過 HTTP 設定一個使用者 cookie，以追蹤未驗證（或匿名）的使用者。一旦使用者在網頁應用程式中通過驗證，就會透過 HTTPS 設定一個新的驗證後安全 cookie，並建立這兩個 cookie 與使用者工作階段之間的綁定。如果網頁應用程式沒有對已驗證的工作階段驗證這兩個 cookie，攻擊者就可以利用驗證前未受保護的 cookie，取得已驗證使用者工作階段的存取權（請見[這裡](https://media.blackhat.com/bh-eu-11/Raul_Siles/BlackHat_EU_2011_Siles_SAP_Session-Slides.pdf)與[這裡](https://media.blackhat.com/bh-eu-11/Raul_Siles/BlackHat_EU_2011_Siles_SAP_Session-WP.pdf)）。

網頁應用程式應盡量避免在同一網頁應用程式內，對不同的路徑或網域範圍使用相同的 cookie 名稱，因為這會增加解決方案的複雜度，並可能引入範圍相關的問題。

## 工作階段過期

為了最小化攻擊者能對有效工作階段發動攻擊並劫持它們的時間，必須為每個工作階段設定過期逾時，確立工作階段維持有效的時間長度。網頁應用程式的工作階段過期不足，會增加其他基於工作階段攻擊的暴露程度，因為攻擊者要能重複使用有效的工作階段 ID 並劫持相關的工作階段，該工作階段必須仍然有效。

工作階段的間隔越短，攻擊者能使用有效工作階段 ID 的時間就越少。工作階段過期逾時值必須依網頁應用程式的目的與性質來設定，並在安全性與可用性之間取得平衡，讓使用者能舒適地在網頁應用程式內完成操作，而不會頻繁遇到工作階段過期。

閒置與絕對逾時值，都高度取決於網頁應用程式及其資料的重要程度。常見的閒置逾時範圍，對高價值應用程式為 2 到 5 分鐘，對低風險應用程式則為 15 到 30 分鐘。絕對逾時則取決於使用者通常使用應用程式的時間長度。如果應用程式是供上班族全天使用，適當的絕對逾時範圍可能是 4 到 8 小時。

這些範圍只是範例，不是限制。[NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b/aal/) 依驗證保證等級（authentication assurance level，AAL）設定了上限：

- **AAL1**：整體重新驗證逾時應不超過 30 天（SHOULD）。可以套用閒置逾時（MAY），但並非必需。
- **AAL2**：整體重新驗證逾時應不超過 24 小時，且閒置逾時應不超過 1 小時（SHOULD）。
- **AAL3**：整體重新驗證逾時必須不超過 12 小時（SHALL），且閒置逾時應不超過 15 分鐘（SHOULD）。

請記錄應用程式所使用的閒置與絕對逾時，以及任何超出這些界限之值的理由，這是 [ASVS 5.0 V7.1](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x16-V7-Session-Management.md#v71-session-management-documentation) 所要求的，並依 [ASVS 5.0 V7.3](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x16-V7-Session-Management.md#v73-session-timeout) 所述，在伺服器端強制執行這兩種逾時。

當工作階段過期時，網頁應用程式必須採取主動措施，在用戶端與伺服器兩端都使工作階段失效。從安全角度來看，後者是最相關且必要的。

對於大多數工作階段交換機制，在用戶端使工作階段 ID 失效的動作，是清除權杖值。例如，要使 cookie 失效，建議為工作階段 ID 提供空白（或無效）的值，並將 `Expires`（或 `Max-Age`）屬性設為過去的日期（在使用持久性 cookie 的情況下）：`Set-Cookie: id=; Expires=Friday, 17-May-03 18:45:00 GMT`

為了在伺服器端關閉並使工作階段失效，網頁應用程式在工作階段過期或使用者主動登出時，必須透過使用工作階段管理機制所提供的函式與方法採取主動措施，例如 `HttpSession.invalidate()`（J2EE）、`Session.Abandon()`（ASP .NET）或 `session_destroy()/unset()`（PHP）。

### 自動工作階段過期

#### 閒置逾時

所有工作階段都應實作閒置或不活動逾時。此逾時定義了在工作階段中沒有活動時，工作階段仍維持有效的時間長度，並在自網頁應用程式針對特定工作階段 ID 收到的最後一個 HTTP 請求起算、超過所定義的閒置期間時，關閉並使工作階段失效。

閒置逾時限制了攻擊者猜測並使用其他使用者有效工作階段 ID 的機會。然而，如果攻擊者能夠劫持某個工作階段，閒置逾時並不會限制攻擊者的行動，因為他們可以定期在該工作階段上產生活動，讓工作階段保持較長時間的有效。

工作階段逾時管理與過期必須在伺服器端強制執行。如果由用戶端來強制工作階段逾時，例如使用工作階段權杖或其他用戶端參數來追蹤時間參考（例如自登入時間起經過的分鐘數），攻擊者就可能操縱這些參數來延長工作階段的持續時間。

#### 絕對逾時

所有工作階段都應實作絕對逾時，無論工作階段是否有活動。此逾時定義了工作階段可以維持有效的最長時間，並在自網頁應用程式最初建立該工作階段起算、超過所定義的絕對期間時，關閉並使工作階段失效。工作階段失效之後，使用者會被迫在網頁應用程式中（重新）驗證，並建立新的工作階段。

絕對工作階段限制了攻擊者使用被劫持的工作階段並冒充受害使用者的時間。

#### 更新逾時

或者，網頁應用程式可以實作一個額外的更新逾時，在此逾時之後，工作階段 ID 會在使用者工作階段進行中自動更新，且與工作階段的活動情況無關，因此也與閒置逾時無關。

在工作階段最初建立後經過特定時間，網頁應用程式可以為使用者工作階段重新產生新的 ID，並嘗試在用戶端設定或更新它。先前的工作階段 ID 值仍會維持有效一段時間（作為安全間隔），直到用戶端得知新的 ID 並開始使用它。屆時，當用戶端在目前工作階段內切換到新的 ID 時，應用程式就會使先前的 ID 失效。

這種情境最小化了某個可能被攻擊者取得的工作階段 ID 值，被重複用來劫持使用者工作階段的時間，即使受害使用者的工作階段仍然有效。使用者工作階段在合法用戶端上保持存活與開啟，但其相關的工作階段 ID 值會在工作階段持續期間內，每當更新逾時到期時，被透明地定期更新。因此，更新逾時補充了閒置與絕對逾時，尤其是在絕對逾時值延長很久的情況下（例如應用程式需求是讓使用者工作階段長時間保持開啟）。

依實作而定，可能存在競爭條件：持有仍然有效之先前工作階段 ID 的攻擊者，在更新逾時剛到期後，搶在受害使用者之前發送請求，並先取得更新後的工作階段 ID 值。至少在這種情境下，受害使用者可能會察覺到攻擊，因為工作階段會因相關的工作階段 ID 不再有效而突然被終止。

### 手動工作階段過期

網頁應用程式應提供機制，讓具有安全意識的使用者在使用完網頁應用程式後，可以主動關閉他們的工作階段。

#### 登出按鈕

網頁應用程式必須提供一個可見且容易存取的登出（logoff、exit 或 close session）按鈕，放在網頁應用程式的標頭或選單中，並且可從每一個網頁應用程式的資源與頁面到達，讓使用者能隨時手動關閉工作階段。如同 *Session_Expiration* 一節所述，網頁應用程式至少必須在伺服器端使工作階段失效。

屬於同一個邏輯上已驗證工作階段的所有工作階段 ID 都必須一併撤銷。這包括透過連續或並行輪替（rotation）所發出的 ID，以及在相關寬限期內仍被接受的先前 ID。

一旦[該工作階段的登出](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x16-V7-Session-Management.md#v74-session-termination)完成，這些 ID 都不得再被接受用於已終止工作階段的驗證或更新。這也適用於登出期間已在進行中的更新或工作階段儲存操作所發出的 ID。應用程式也可以依更廣泛的登出政策，終止獨立驗證的工作階段。

**注意**：遺憾的是，並非所有網頁應用程式都讓使用者能夠關閉其目前的工作階段。因此，用戶端的增強功能可以幫助盡責的使用者勤勉地關閉工作階段，以保護他們的工作階段。

### 網頁內容快取與 Clear-Site-Data

即使在工作階段結束之後，工作階段期間交換的私人或敏感資料，仍可能透過網頁瀏覽器的快取被存取。請在敏感頁面的 HTTP 回應標頭中設定快取政策。不要將 HTML `<meta http-equiv>` 標籤視為等效的快取控制機制：[瀏覽器只支援特定的處理指令](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/http-equiv#value)，不支援的值可能被忽略。

對含有工作階段識別碼或敏感工作階段資料的回應，請使用 `Cache-Control: no-store`。與允許儲存但在重複使用前需要重新驗證的 `no-cache` 不同，[`no-store` 指示私有與共用的 HTTP 快取不要儲存請求或回應](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5)。這並非隱私保證：惡意或遭入侵的快取可能會忽略該指令。

除了防止日後被快取之外，應用程式還應確保在工作階段結束時，移除先前已儲存的敏感資料。這可以透過在登出或工作階段終止期間回傳 Clear-Site-Data 回應標頭（例如 `Clear-Site-Data: "cache", "cookies", "storage"`）來達成。這會指示瀏覽器刪除與該來源相關聯的已快取資源、cookie 及其他用戶端儲存，有助於確保徹底清除工作階段。

> **注意：** 有時會有人建議使用 `Cache-Control: no-cache="Set-Cookie, Set-Cookie2"` 指令來防止工作階段 ID 被快取。然而，這種語法並未被廣泛支援，且可能導致非預期的行為。請改用 `Cache-Control: no-store` 以獲得更強的保護。`Clear-Site-Data: "cache"` 可用來清除瀏覽器快取中某個網站的所有已儲存回應，因此請謹慎使用。請注意，這不會影響共用或中介的快取。
> **參考資料：** [MDN - Cache-Control](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cache-Control) 與 [MDN - Clear-Site-Data header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Clear-Site-Data)

## 風險事件後的重新驗證

為確保工作階段完整性與帳號保護，當偵測到特定的高風險事件時，應用程式應要求重新驗證。這些事件可能包括：

- 嘗試或已完成的密碼變更
- 從新的或可疑的 IP 位址或裝置登入
- 完成帳號復原或挑戰流程（例如帳號遭駭而鎖定的情境）

要求重新驗證有助於減輕工作階段劫持與未經授權的存取，尤其是在使用長期有效的工作階段或外部身分提供者時。

**建議作法：**

- 提示使用者輸入主要憑證（例如密碼）或強制使用 MFA
- 提供清楚的訊息，說明為何需要重新驗證

## 工作階段管理的額外用戶端防禦

網頁應用程式可以在前述工作階段管理防禦之外，搭配用戶端的額外對策。用戶端保護通常以 JavaScript 檢查與驗證的形式出現，並非萬無一失，熟練的攻擊者可以輕易擊破，但它們可以引入另一層防禦，入侵者必須設法繞過。

### 初始登入逾時

網頁應用程式可以在登入頁面中使用 JavaScript 程式碼，評估並測量自頁面載入且授予工作階段 ID 以來經過的時間。如果登入嘗試發生在特定時間之後，用戶端程式碼可以通知使用者登入的最長時間已過，並重新載入登入頁面，從而取得新的工作階段 ID。

這種額外的保護機制，試圖強制在驗證前更新工作階段 ID，避免先前使用過（或手動設定）的工作階段 ID，被下一位使用同一部電腦的受害者重複使用的情境，例如在工作階段固定攻擊中。

### 關閉瀏覽器時登出的限制

瀏覽器關閉事件無法可靠地強制登出。例如，[當從應用程式管理員關閉行動瀏覽器時，`beforeunload` 可能不會觸發](https://developer.mozilla.org/en-US/docs/Web/API/Window/beforeunload_event)。請使用[伺服器端的閒置與絕對逾時](#automatic-session-expiration)，以及明確的[登出動作](#logout-button)來使工作階段失效。用戶端的關閉處理常式可以作為這些控制的補充，但不得取代它們。

### 停用網頁瀏覽器跨分頁工作階段

網頁應用程式可以在使用者登入且工作階段建立後，使用 JavaScript 程式碼，在針對同一個網頁應用程式開啟新的網頁瀏覽器分頁或視窗時，強制使用者重新驗證。網頁應用程式不希望允許多個網頁瀏覽器分頁或視窗共用同一個工作階段。因此，應用程式嘗試強制網頁瀏覽器不要在它們之間同時共用相同的工作階段 ID。

**注意**：如果工作階段 ID 是透過 cookie 交換的，就無法實作此機制，因為 cookie 由所有網頁瀏覽器分頁／視窗共用。

### 自動用戶端登出

網頁應用程式可以在所有（或關鍵）頁面中使用 JavaScript 程式碼，在閒置逾時到期後自動登出用戶端工作階段，例如，將使用者重新導向到登出頁面（與前面提到的登出按鈕所使用的資源相同）。

以用戶端程式碼增強伺服器端閒置逾時功能的好處是，使用者可以看到工作階段因閒置而結束，甚至可以透過倒數計時器與警告訊息，事先得知工作階段即將過期。這種對使用者友善的做法，有助於避免在需要大量輸入資料的網頁中，因伺服器端工作階段悄悄過期而導致工作成果遺失。

## 工作階段攻擊偵測

### 工作階段 ID 猜測與暴力破解偵測

如果攻擊者試圖猜測或暴力破解有效的工作階段 ID，他們需要從單一（或一組）IP 位址，對目標網頁應用程式使用不同的工作階段 ID 發動多個連續請求。此外，如果攻擊者試圖分析工作階段 ID 的可預測性（例如使用統計分析），他們需要從單一（或一組）IP 位址對目標網頁應用程式發動多個連續請求，以蒐集新的有效工作階段 ID。

網頁應用程式必須能夠依據蒐集（或使用）不同工作階段 ID 的嘗試次數，偵測這兩種情境，並發出警示及／或封鎖違規的 IP 位址。

### 偵測工作階段 ID 異常

網頁應用程式應著重於偵測與工作階段 ID 相關的異常，例如其被操縱。OWASP [AppSensor Project](https://owasp.org/www-project-appsensor/) 提供了一個框架與方法論，以偵測點與回應動作的形式，在網頁應用程式內實作內建的入侵偵測功能，著重於偵測異常與非預期的行為。與其使用外部的保護層，有時業務邏輯的細節與進階的智慧只有在網頁應用程式內部才能取得，在那裡可以建立多個與工作階段相關的偵測點，例如現有的 cookie 被修改或刪除、新增 cookie、重複使用另一位使用者的工作階段 ID，或在工作階段進行中使用者的位置或 User-Agent 發生改變。

### 將工作階段 ID 綁定到其他使用者屬性

為了偵測（並在某些情境下防範）使用者的不當行為與工作階段劫持，強烈建議將工作階段 ID 綁定到其他使用者或用戶端屬性，例如用戶端 IP 位址、User-Agent，或基於用戶端的數位憑證。如果網頁應用程式在已建立的工作階段進行中，偵測到這些不同屬性之間有任何變化或異常，這是工作階段被操縱與劫持嘗試的很好指標，而這個簡單的事實可用來發出警示及／或終止可疑的工作階段。

雖然網頁應用程式無法倚賴這些屬性來可靠地防禦工作階段攻擊，但它們能顯著提升網頁應用程式的偵測（與保護）能力。然而，熟練的攻擊者可以繞過這些控制：透過共用同一網路（在 NAT 環境中很常見，如 Wi-Fi 熱點）重複使用指派給受害使用者的相同 IP 位址，或使用相同的對外網頁代理（在企業環境中很常見），或手動修改 User-Agent 使其與受害使用者的完全一樣。

### 記錄工作階段生命週期：監控工作階段 ID 的建立、使用與銷毀

網頁應用程式應透過納入有關工作階段完整生命週期的資訊，來增強其日誌記錄能力。特別是，建議記錄與工作階段相關的事件，例如工作階段 ID 的建立、更新與銷毀，以及其在登入與登出操作中使用的細節、工作階段內的權限等級變更、逾時到期、無效的工作階段活動（偵測到時），以及工作階段期間的關鍵業務操作。

請記錄時間戳記、來源 IP 位址、所請求的資源、事件類型、結果或錯誤代碼，以及在工作階段監控需要時的使用者 ID。只記錄經過挑選的標頭與參數欄位，並排除憑證與敏感值，請遵循 [Logging Cheat Sheet](Logging_Cheat_Sheet.md#data-to-exclude)。不要記錄原始的工作階段 ID；請使用下文所述的工作階段關聯方式。

像工作階段 ID 這類敏感資料不應被包含在日誌中，以保護工作階段日誌免於工作階段 ID 在本機或遠端的洩漏，或未經授權的存取。然而，必須記錄某種工作階段專屬的資訊，才能將日誌項目與特定工作階段做關聯。建議記錄工作階段 ID 的加鹽雜湊（salted-hash），而不是工作階段 ID 本身，以便在不暴露工作階段 ID 的情況下進行工作階段專屬的日誌關聯。

特別是，網頁應用程式必須徹底保護允許管理目前所有有效工作階段的管理介面。這些介面經常被支援人員用來解決與工作階段相關的問題，甚至是一般問題，方式是冒充使用者，並以使用者的角度查看網頁應用程式。

工作階段日誌成為網頁應用程式入侵偵測的主要資料來源之一，入侵防護系統也可以使用它，在偵測到（一個或多個）攻擊時自動終止工作階段及／或停用使用者帳號。如果實作了主動防護，這些防禦動作也必須被記錄。

### 同時的工作階段登入

是否允許同一位使用者從相同或不同的用戶端 IP 位址同時登入，是網頁應用程式的設計決策。如果網頁應用程式不想允許同時的工作階段登入，它必須在每次新的驗證事件之後採取有效措施，隱含地終止先前可用的工作階段，或（透過舊的、新的，或兩個工作階段）詢問使用者哪一個工作階段必須保持有效。

建議網頁應用程式新增使用者功能，讓使用者隨時能檢視有效工作階段的詳細資訊、監控並提醒使用者有關並行登入、提供讓使用者手動遠端終止工作階段的功能，並透過記錄 IP 位址、User-Agent、登入日期與時間、閒置時間等多項用戶端詳細資料，追蹤帳號活動歷史（記錄簿）。

## 工作階段管理的 WAF 保護

在某些情況下，網頁應用程式的原始碼無法取得或無法修改，或是實作上述多項安全建議與最佳作法所需的變更，意味著要完全重新設計網頁應用程式架構，因此無法在短期內輕易實作。

在這些情境下，或為了補充網頁應用程式的防禦，並以盡可能保持網頁應用程式安全為目標，建議使用外部保護，例如網頁應用程式防火牆（Web Application Firewall，WAF），它可以緩解前述的工作階段管理威脅。

網頁應用程式防火牆提供針對基於工作階段之攻擊的偵測與保護能力。一方面，WAF 要對 cookie 強制使用安全屬性（例如 `Secure` 與 `HttpOnly` 旗標）是輕而易舉的，只要對網頁應用程式所有設定新 cookie 的回應，在 `Set-Cookie` 標頭上套用基本的改寫規則即可。

另一方面，可以實作更進階的功能，讓 WAF 追蹤工作階段及相應的工作階段 ID，並套用各種保護：防範工作階段固定（偵測到權限變更時，在用戶端更新工作階段 ID）、強制黏性工作階段（透過驗證工作階段 ID 與其他用戶端屬性，如 IP 位址或 User-Agent 之間的關係），或管理工作階段過期（強制用戶端與網頁應用程式都結束該工作階段）。

開源的 ModSecurity WAF，加上 OWASP [Core Rule Set](https://owasp.org/www-project-modsecurity-core-rule-set/)，提供了偵測並套用安全 cookie 屬性、針對工作階段固定攻擊的對策，以及強制黏性工作階段的工作階段追蹤功能。

## 參考資料

- [NIST SP 800-63B-4：工作階段管理](https://pages.nist.gov/800-63-4/sp800-63b.html)
- [MDN：Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie)
