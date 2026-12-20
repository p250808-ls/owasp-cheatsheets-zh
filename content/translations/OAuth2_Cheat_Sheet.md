# OAuth 2.0 協定 Cheatsheet

本 cheatsheet 說明 [OAuth 2.0](https://www.rfc-editor.org/rfc/rfc6749.html) 目前的最佳安全實務，內容源自其 RFC。OAuth 已成為 API 保護的標準，也是使用 OpenID Connect 進行聯合登入（federated login）的基礎。OpenID Connect 1.0 是建構在 OAuth 2.0 協定之上的簡單身分層。它讓用戶端能夠根據授權伺服器所執行的驗證來確認終端使用者的身分，並以可互通、類似 REST 的方式取得關於終端使用者的基本個人資料。

**注意：** OAuth 2.0 支援不同的權杖類型，以滿足各種安全與實作需求。**Bearer 權杖**（[RFC 6750](https://www.rfc-editor.org/rfc/rfc6750.html)）簡單且被廣泛採用。**持有證明（Proof of Possession，PoP）權杖**則透過權杖與用戶端之間的密碼學繫結，提供進階的安全性。適合哪一種權杖類型，取決於您應用程式的安全需求、威脅模型與實作限制。

## 術語

- **用戶端（Client）**：一般指代表資源擁有者並經其授權、發出受保護資源請求的應用程式。「用戶端」一詞並不暗示任何特定的實作特徵（例如應用程式是在伺服器、桌面或其他裝置上執行）。
- **授權伺服器（Authorization Server，AS）**：指在成功驗證資源擁有者並取得資源擁有者同意之後，向用戶端核發存取權杖的伺服器。
- **資源擁有者（Resource Owner，RO）**：指能夠授予受保護資源存取權的實體。當資源擁有者是個人時，稱為終端使用者。它也可以是組織或系統。
- **資源伺服器（Resource Server，RS）**：指託管受保護資源的伺服器，能夠使用存取權杖接受並回應受保護資源的請求。

- **存取權杖（Access Tokens）**：提供一種抽象化，以資源伺服器所能理解的單一權杖，取代不同的授權構件（例如使用者名稱與密碼、斷言）。這種抽象化讓核發短期有效的存取權杖成為可能，也讓資源伺服器不需要理解各式各樣的驗證機制。最常見的類型是 **bearer 權杖**（RFC 6750），它容易實作與整合，存取 API 只需要權杖值。由於任何持有 bearer 權杖的人都能使用它，bearer 權杖應限制受眾（audience），最好限定於單一資源伺服器，以限制權杖外洩的影響。
- **更新權杖（Refresh Tokens）** 是用來取得存取權杖的憑證。它們由授權伺服器核發給用戶端，用於在目前的存取權杖失效或過期時取得新的存取權杖，或取得範圍（scope）相同或更窄的額外存取權杖（存取權杖的有效期限可以更短、權限可以比資源擁有者所授權的更少）。更新權杖應使用傳送者限制（sender-constraining）機制（DPoP 或 mTLS）或更新權杖輪替（refresh token rotation）來保護。

- **持有證明（PoP）權杖**：透過 DPoP（RFC 9449）或繫結 mTLS 的存取權杖（RFC 8705）等機制，以密碼學方式繫結到用戶端的存取權杖或更新權杖。這些權杖繫結到用戶端所擁有的私密金鑰，用戶端必須證明自己持有這個私密金鑰，才能使用該權杖。這種做法在擔心權杖被攔截的情境下提供額外保護，但在金鑰管理與證明產生方面有額外的實作需求。

## OAuth 2.0 基本要點

1. 用戶端與授權伺服器不得公開會把使用者的瀏覽器轉送到從查詢參數取得之任意 URI 的 URL（「開放重新導向器」，open redirectors），因為這可能導致授權碼與存取權杖外洩。
2. 已確認授權伺服器支援 PKCE 的用戶端，可以依賴 PKCE 所提供的 CSRF 防護。在 OpenID Connect 流程中，「nonce」參數提供 CSRF 防護。否則，必須使用在「state」參數中攜帶、且安全地繫結到使用者代理程式（user agent）的一次性使用者 CSRF 權杖來防範 CSRF。
3. 當 OAuth 用戶端可能與多個授權伺服器互動時，用戶端應使用簽發者「iss」參數作為對策，或依據授權回應中的「iss」值（例如 OpenID 中 ID Token 的「iss」宣告）。
4. 當與多個授權伺服器互動的 OAuth 用戶端缺乏其他[混淆攻擊（mix-up）對策選項](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.4.2)時，用戶端可以改用不同的重新導向 URI 來識別授權端點與權杖端點。
5. 授權伺服器避免意外轉送或重新導向可能包含使用者憑證的請求。

## PKCE - 授權碼交換證明金鑰機制

使用授權碼授權（Authorization Code Grant）的 OAuth 2.0 公開用戶端（public client），容易受到授權碼攔截攻擊。授權碼交換證明金鑰（Proof Key for Code Exchange，PKCE，發音為「pixy」）是用來緩解授權碼攔截攻擊威脅的技術。

PKCE 最初的用途僅是為了保護原生應用程式，但後來它成為已廣泛部署的 OAuth 功能。它不僅能防範授權碼注入攻擊，也能保護為公開用戶端建立的授權碼，因為 PKCE 確保攻擊者在不知道 code_verifier 的情況下，無法在授權伺服器的權杖端點兌換被竊取的授權碼。

6. 用戶端使用 PKCE 流程，防止授權碼被注入（重放）到授權回應中。此外，用戶端也可以改用 OpenID Connect 的「nonce」參數以及 ID Token 中對應的宣告。PKCE challenge 或 OpenID Connect 的「nonce」必須是特定於交易的，並且安全地繫結到發起交易的用戶端與使用者代理程式。**注意：** PKCE 保護的是授權碼；請使用傳送者限制（sender-constrained）權杖來保護存取權杖與更新權杖。
7. 使用 PKCE 時，用戶端應使用不會在授權請求中暴露 PKCE verifier 的 PKCE code challenge 方法。否則，能讀取授權請求的攻擊者就能破壞 PKCE 提供的安全性。授權伺服器必須支援 PKCE。
8. 如果用戶端在授權請求中送出有效的 PKCE「code_challenge」參數，授權伺服器就在權杖端點強制要求正確使用「code_verifier」。
9. 授權伺服器透過確保只有在授權請求中存在「code_challenge」參數時，才接受包含「code_verifier」參數的權杖請求，來緩解 PKCE 降級攻擊（PKCE Downgrade Attacks）。

## 隱含授權（已棄用——請勿使用）

隱含授權（Implicit Grant，`response_type=token`）已被 [RFC 9700 §2.1.2](https://datatracker.ietf.org/doc/html/rfc9700#section-2.1.2) **棄用**，並從 OAuth 2.1 中移除。它會把存取權杖暴露在 URL 片段（fragment）中，這些片段可能被保留在[瀏覽器歷史紀錄](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.3.2)中，並可被[在回應頁面上執行的腳本](https://www.rfc-editor.org/rfc/rfc9110.html#section-17.11)存取；這些權杖無法做傳送者限制。主要的身分提供者已停用它，或將其標記為待移除。

10. 對所有用戶端類型（包括 SPA 與原生應用程式），用戶端**必須**使用搭配 PKCE 的授權碼授權（`response_type=code`）。使用隱含授權的既有應用程式必須遷移。混合式的 `code id_token` 回應類型，只有在授權端點需要 OpenID Connect ID Token 時才可使用；存取權杖仍必須透過權杖端點取得，絕不可透過前端通道（front channel）取得。

## 權杖重放防範

權杖安全是 OAuth 2.0 實作的關鍵層面。傳送者限制權杖會在權杖與用戶端之間建立繫結。持有證明（PoP）權杖是傳送者限制權杖的一種特定類型，透過用戶端所擁有的私密金鑰進行密碼學繫結。這項繫結要求用戶端在使用權杖時證明自己持有私密金鑰，在權杖使用層級加入用戶端驗證，增加一層安全性。

### PoP 機制比較

**DPoP（Demonstration of Proof of Possession - RFC 9449）：**

- 用戶端產生一組公開／私密金鑰對。授權伺服器將每個 DPoP 存取權杖繫結到這個公開金鑰。對於 JWT 存取權杖，授權伺服器依 [RFC 9449 第 6.1 節](https://www.rfc-editor.org/rfc/rfc9449.html#section-6.1)的規定，使用帶有 JWK 指紋（`jkt`）的 `cnf`（confirmation）宣告來表示該繫結。對於不透明（opaque）權杖，資源伺服器可以透過[權杖內省](https://www.rfc-editor.org/rfc/rfc9449.html#section-6.2)取得相同的繫結。對於每個 API 請求，用戶端會附上其私密金鑰的持有證明，形式為以該私密金鑰簽署、且包含存取權杖雜湊值的 JWT。資源伺服器同時驗證存取權杖與 DPoP 證明（包括權杖雜湊值），以確保請求來自合法的權杖持有者。請依據 [JWT 簽章指引](JSON_Web_Token_Cheat_Sheet.md#public-key-signatures)選擇 DPoP 證明的演算法。
- 它不需要雙向 TLS 驗證；證明透過 DPoP HTTP 標頭提供；適用於包括瀏覽器與行動應用程式在內的各種用戶端類型；每個請求需要額外的密碼學運算。

**雙向 TLS 憑證繫結存取權杖（RFC 8705）：**

- 用戶端在 TLS 交握期間使用 TLS 用戶端憑證進行驗證（雙向 TLS 驗證，mTLS）。授權伺服器透過 `cnf` 宣告，將存取權杖繫結到用戶端憑證的指紋。資源伺服器驗證 TLS 交握期間所出示的憑證，與繫結到存取權杖的憑證相符。
- 它運作於傳輸層；善用既有的 TLS 基礎建設；憑證管理可使用 PKI 或自簽憑證；驗證在建立連線時進行；不需要為每個請求產生證明。

### 何時使用 PoP 權杖

持有證明權杖在需要增強權杖安全特性的情境中特別有價值。可考慮在以下情況使用 PoP 權杖：

- 傳送者限制可限制外洩存取權杖被重放的 API。bearer 與 PoP 權杖都應[限制受眾](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.3)，最好限定於單一資源伺服器
- 處理敏感資料（金融、醫療、個人資訊等）的 API，額外的安全層會有幫助
- 高價值交易（付款、關鍵操作等），密碼學的用戶端繫結可增加保證
- 長效權杖，較長的有效期限需要額外的保護機制
- 涉及多個安全網域的跨組織存取（B2B 整合）
- 行動與原生應用程式，其用戶端環境可能存在額外的安全考量
- 權杖會跨越多個網路邊界的分散式架構

選擇權杖安全做法時，應考慮應用程式的安全需求、既有基礎建設、用戶端能力與營運資源。

11. 為了對權杖重放情境提供進階保護，授權伺服器與資源伺服器可以實作對存取權杖做傳送者限制的機制，例如 OAuth 2.0 的雙向 TLS（mTLS - RFC 8705）或持有證明展示（DPoP - RFC 9449）。這些機制透過對私密金鑰的持有證明，以密碼學方式把權杖繫結到特定用戶端。
12. 更新權杖採用傳送者限制（使用 DPoP 或 mTLS），或使用更新權杖輪替（核發新的更新權杖並立即使舊的失效，以偵測重放嘗試）。**注意：** 結合 PoP 限制的更新權杖與輪替，可提供縱深防禦。

## 存取權杖權限限制

13. 與存取權杖相關聯的權限，應限制在特定應用程式或使用情境所需的最小範圍。這可防止用戶端超出資源擁有者所授權的權限，也可防止使用者超出相應安全政策所授權的權限。權限限制也有助於降低存取權杖外洩的影響。**結合傳送者限制權杖以達到縱深防禦。**
14. 存取權杖限制於特定的資源伺服器（受眾限制），最好限定於單一資源伺服器。授權伺服器應將存取權杖與特定的資源伺服器相關聯，而每個資源伺服器有義務針對每個請求驗證，隨該請求送出的存取權杖是否是為這個特定的資源伺服器而使用。如果不是，資源伺服器必須拒絕處理該請求。用戶端與授權伺服器可以分別利用「scope」與「resource」參數，來決定它們想存取的資源伺服器。
15. 存取權杖限制於資源伺服器上或資源的特定資源與動作。授權伺服器應將存取權杖與相應的資源及動作相關聯，而每個資源伺服器有義務針對每個請求驗證，隨該請求送出的存取權杖是否是為了對特定資源執行該特定動作而使用。如果不是，資源伺服器必須拒絕處理該請求。用戶端與授權伺服器可以利用「scope」與「authorization_details」參數，來決定這些資源和／或動作。

## 資源擁有者密碼憑證授權

16. 不使用資源擁有者密碼憑證授權（Resource Owner password credentials grant）。此授權類型會不安全地把資源擁有者的憑證暴露給用戶端，增加應用程式的受攻擊面。

## 裝置授權與跨裝置流程

裝置授權（Device Authorization Grant，[RFC 8628](https://www.rfc-editor.org/rfc/rfc8628.html)）讓沒有瀏覽器或鍵盤的裝置（例如電視或命令列工具），在使用者於第二個裝置上以簡短的使用者代碼登入之後取得權杖。這兩個裝置之間沒有任何東西將它們綁在一起，因此攻擊者可以在自己的機器上啟動流程，並把代碼與真正的登入頁面傳送給受害者，待受害者登入後就能收到權杖。這種裝置代碼釣魚已被用於實際的攻擊行動，例如 [Storm-2372](https://www.microsoft.com/en-us/security/blog/2025/02/13/storm-2372-conducts-device-code-phishing-campaign/)。[RFC 10027](https://www.rfc-editor.org/rfc/rfc10027.html)（最佳現行實務，Best Current Practice，BCP 247）描述了這些攻擊，以及針對所有跨裝置流程的緩解措施。

17. 裝置授權只對確實受輸入限制的用戶端啟用，並對其他所有用戶端封鎖，例如透過條件式存取政策。這會縮小受攻擊面，但無法阻止透過仍被允許的用戶端進行的釣魚，因為攻擊者可以使用其中任何一個來啟動流程。在提供任何跨裝置流程之前，實作者應進行風險評估，並在其風險無法被充分緩解時避免使用該流程（[RFC 10027 第 2 節](https://www.rfc-editor.org/rfc/rfc10027.html#section-2)）。
18. 使用者代碼的存活時間短且有速率限制，並具有足夠的熵（entropy），使得在這些限制內無法進行暴力破解（[RFC 8628 第 5.1 節](https://www.rfc-editor.org/rfc/rfc8628.html#section-5.1)），例如從 20 個字元的字元集 `BCDFGHJKLMNPQRSTVWXZ` 中取 8 個字元（[RFC 8628 第 6.1 節](https://www.rfc-editor.org/rfc/rfc8628.html#section-6.1)），並嚴格限制嘗試次數。每個代碼只能使用一次，或至多使用幾次（[RFC 10027 第 6.1.3 節](https://www.rfc-editor.org/rfc/rfc10027.html#section-6.1.3)）。其存活時間要長到足以讓使用者切換裝置，但又要短到足以限制透過電子郵件或簡訊傳送的代碼。短存活時間無法阻止攻擊者在與受害者即時互動時啟動新的流程（[RFC 8628 第 5.4 節](https://www.rfc-editor.org/rfc/rfc8628.html#section-5.4)）。
19. 驗證頁面會告訴使用者他們正在授權一個裝置，顯示用戶端與裝置的詳細資訊，並要求使用者確認該裝置在他們手上（[RFC 8628 第 5.4 節](https://www.rfc-editor.org/rfc/rfc8628.html#section-5.4)）。使用 `verification_uri_complete` 時，使用者不再需要輸入代碼，所以頁面會顯示代碼，並要求使用者檢查它與裝置上顯示的代碼相符。這些提示能降低風險，但當攻擊者把真正的連結與相符的代碼一併傳送給受害者時，並不能防止裝置代碼釣魚。
20. 透過跨裝置流程核發的權杖，其 scope 僅限於用戶端所需（[RFC 10027 第 6.1.9 節](https://www.rfc-editor.org/rfc/rfc10027.html#section-6.1.9)），且存活時間短，包括更新權杖（[RFC 10027 第 6.1.10 節](https://www.rfc-editor.org/rfc/rfc10027.html#section-6.1.10)）。這能降低攻擊成功的影響，但無法防止攻擊。傳送者限制權杖（請參閱[權杖重放防範](#token-replay-prevention)）同樣無法防止，因為攻擊者在自己的裝置上持有金鑰；它們只能阻止權杖被移轉到另一個裝置（[RFC 10027 第 6.1.12 節](https://www.rfc-editor.org/rfc/rfc10027.html#section-6.1.12)）。
21. 在可行的情況下，流程要確認兩個裝置彼此靠近，這會讓用在別處啟動的代碼對遠端受害者進行釣魚變得更困難（[RFC 10027 第 6.1.1 節](https://www.rfc-editor.org/rfc/rfc10027.html#section-6.1.1)）。這有多大幫助，取決於如何確認鄰近性：僅比較 IP 位址或地理位置，並不能證明裝置在實體上靠近。請依據 [RFC 10027 第 6.2 節](https://www.rfc-editor.org/rfc/rfc10027.html#section-6.2)的指引選擇協定。

## 用戶端驗證

22. 授權伺服器在可能的情況下使用用戶端驗證。建議使用非對稱（基於公開金鑰）的用戶端驗證方法，例如 mTLS 或「private_key_jwt」（OpenID Connect）。使用非對稱的用戶端驗證方法時，授權伺服器不需要儲存敏感的對稱金鑰，使這些方法對多種攻擊更為穩健。對於 `private_key_jwt`，請遵循 [JWT 簽章指引](JSON_Web_Token_Cheat_Sheet.md#public-key-signatures)。對於 mTLS，請遵循 [TLS 憑證遷移指引](Transport_Layer_Security_Cheat_Sheet.md#use-strong-keys-and-protect-them)。

## 其他建議

23. 授權伺服器不允許用戶端影響其「client_id」或「sub」值，或任何其他可能與真正資源擁有者混淆的宣告。建議使用端對端 TLS。
24. 授權回應不透過未加密的網路連線傳輸。授權伺服器不得允許使用「http」協定（scheme）的重新導向 URI，但使用迴路介面重新導向（Loopback Interface Redirection）的原生用戶端除外。

## 參考資料

- [RFC 9700: Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/rfc/rfc9700.html)
- [RFC 9449: OAuth 2.0 Demonstrating Proof of Possession (DPoP)](https://www.rfc-editor.org/rfc/rfc9449.html)
- [RFC 8705: OAuth 2.0 Mutual-TLS Client Authentication and Certificate-Bound Access Tokens](https://www.rfc-editor.org/rfc/rfc8705.html)
- [RFC 8628: OAuth 2.0 Device Authorization Grant](https://www.rfc-editor.org/rfc/rfc8628.html)
- [RFC 10027: Best Current Practice for Security of Cross-Device Flows](https://www.rfc-editor.org/rfc/rfc10027.html)
