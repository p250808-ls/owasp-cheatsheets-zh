# SAML 安全 Cheat Sheet

## 簡介

**安**全**宣**告**標**記**語**言（**S**ecurity **A**ssertion **M**arkup **L**anguage，[SAML](https://en.wikipedia.org/wiki/Security_Assertion_Markup_Language)）是用於交換授權與驗證資訊的開放標準。*採用 Redirect/POST 綁定（bindings）的網頁瀏覽器 SAML/SSO 規範（Web Browser SAML/SSO Profile）*是最常見的 SSO 實作之一。本 cheatsheet 將主要聚焦在該規範。

## 驗證訊息的機密性與完整性

使用 TLS（最低 1.2，建議使用[搭配 `X25519MLKEM768` 的 TLS 1.3](Transport_Layer_Security_Cheat_Sheet.md#set-the-appropriate-diffie-hellman-groups)）在傳輸層保護訊息的機密性與完整性。更多資訊請參閱 [SAML Security（第 4.2.1 節）](https://docs.oasis-open.org/security/saml/v2.0/saml-sec-consider-2.0-os.pdf)。這個步驟有助於抵禦以下攻擊：

- 竊聽 7.1.1.1
- 竊取使用者驗證資訊 7.1.1.2
- 竊取持有者權杖（Bearer Token）7.1.1.3
- 訊息刪除 7.1.1.6
- 訊息修改 7.1.1.7
- 中間人攻擊 7.1.1.8

使用經過認證之金鑰進行數位簽署的訊息，是保證訊息完整性與驗證最常見的解決方案。更多資訊請參閱 [SAML Security（第 4.3 節）](https://docs.oasis-open.org/security/saml/v2.0/saml-sec-consider-2.0-os.pdf)。這個步驟有助於抵禦以下攻擊：

- 中間人攻擊 6.4.2
- 偽造宣告（Forged Assertion）6.4.3
- 訊息修改 7.1.1.7

宣告可以透過 XMLEnc 加密，以防止敏感屬性在傳輸後被洩漏。更多資訊請參閱 [SAML Security（第 4.2.2 節）](https://docs.oasis-open.org/security/saml/v2.0/saml-sec-consider-2.0-os.pdf)。這個步驟有助於抵禦以下攻擊：

- 竊取使用者驗證資訊 7.1.1.2

## 驗證協定的使用方式

這是安全缺口常見的領域，真實案例請參閱 [Google SSO 漏洞](https://www.kb.cert.org/vuls/id/612636/)。他們的 SSO 規範容易受到來自惡意 SP（服務提供者，Service Provider）的中間人攻擊。

SSO 網頁瀏覽器規範最容易受到來自受信任夥伴的攻擊。這個特定的安全缺陷之所以暴露，是因為 SAML Response 並未包含安全訊息交換所需的所有資料元素。遵循 [SAML Profile](https://docs.oasis-open.org/security/saml/v2.0/saml-profiles-2.0-os.pdf) 對於 AuthnRequest（4.1.4.1）與 Response（4.1.4.2）的使用要求，有助於抵禦這種攻擊。

*AVANTSSAR* 團隊建議應要求以下資料元素：

- **AuthnRequest(ID, SP)：** `AuthnRequest` 必須包含 `ID` 與 `SP`。其中 `ID` 是唯一識別該請求的字串，`SP` 則識別發起該請求的 `Service Provider`。此外，請求的 `ID` 屬性必須在回應中回傳（`InResponseTo="<requestId>"`）。`InResponseTo` 有助於保證回應來自受信任之 IdP 的真實性。這是讓 Google 的 SSO 有漏洞的缺少屬性之一。
- **Response(ID, SP, IdP, {AA} K -1/IdP)：** Response 必須包含所有這些元素。其中 `ID` 是唯一識別該回應的字串。`SP` 識別該回應的接收者。`IdP` 識別授權該回應的身分提供者。`{AA} K -1/IdP` 是以 `IdP` 的私鑰進行數位簽署的宣告。
- **AuthAssert(ID, C, IdP, SP)：** Response 中必須存在一個驗證宣告（authentication assertion）。它必須包含 `ID`、用戶端 `(C)`、身分提供者 `(IdP)` 與服務提供者 `(SP)` 的識別碼。

### 驗證簽章

2012 年有一篇文章描述了 SAML 實作中因 XML 簽章包裝（XML Signature Wrapping）攻擊而產生的漏洞，見 [On Breaking SAML: Be Whoever You Want to Be](https://www.usenix.org/system/files/conference/usenixsecurity12/sec12-final91-8-23-12.pdf)。

針對這個問題提出了以下建議（[Secure SAML validation to prevent XML signature wrapping attacks](https://arxiv.org/pdf/1401.7483v1.pdf)）：

- 無一例外，在將 XML 文件用於任何與安全相關的用途之前，一律先對它執行 schema 驗證：
    - 一律使用本機、受信任的 schema 副本進行驗證。
    - 絕不允許從第三方位置自動下載 schema。
    - 如果可能，檢查 schema 並執行 schema 強化，以停用可能的萬用字元型別或寬鬆的處理敘述。
- 安全地驗證數位簽章：
    - 如果你預期只有一把簽署金鑰，請使用 `StaticKeySelector`。直接從身分提供者取得該金鑰、將它存在本機檔案中，並忽略文件中的任何 `KeyInfo` 元素。
    - 如果你預期有多把簽署金鑰，請使用 `X509KeySelector`（JKS 變體）。直接從身分提供者取得這些金鑰、將它們存在本機 JKS 中，並忽略文件中的任何 `KeyInfo` 元素。
- 避免簽章包裝攻擊。
    - 在未事先驗證的情況下，絕不要使用 `getElementsByTagName` 來選取 XML 文件中與安全相關的元素。
    - 除非使用經過強化的 schema 進行驗證，否則一律使用絕對的 XPath 運算式來選取元素。

## 驗證協定處理規則

這是另一個常見的安全缺口領域，單純是因為需要斷言的步驟數量龐大。

處理 SAML response 是一項昂貴的操作，但所有步驟都必須驗證：

- 驗證 AuthnRequest 的處理規則。所有 AuthnRequest 處理規則請參閱 [SAML Core](https://docs.oasis-open.org/security/saml/v2.0/saml-core-2.0-os.pdf)（3.4.1.4）。這個步驟有助於抵禦以下攻擊：
    - 中間人攻擊（6.4.2）
- 驗證 Response 的處理規則。所有 Response 處理規則請參閱 [SAML Profiles](https://docs.oasis-open.org/security/saml/v2.0/saml-profiles-2.0-os.pdf)（4.1.4.3）。這個步驟有助於抵禦以下攻擊：
    - 被竊取的宣告（Stolen Assertion）（6.4.1）
    - 中間人攻擊（6.4.2）
    - 偽造宣告（6.4.3）
    - 瀏覽器狀態暴露（Browser State Exposure）（6.4.4）

## 驗證綁定的實作

- 對於 HTTP Redirect Binding，請參閱 [SAML Binding](https://docs.oasis-open.org/security/saml/v2.0/saml-bindings-2.0-os.pdf)（3.4）。若要查看編碼範例，可以參考 [Google 的參考實作](https://developers.google.com/google-apps/sso/saml_reference_implementation_web)中的 RequestUtil.java。
- 對於 HTTP POST Binding，請參閱 [SAML Binding](https://docs.oasis-open.org/security/saml/v2.0/saml-bindings-2.0-os.pdf)（3.5）。快取方面的考量也非常重要。如果 SAML 協定訊息被快取，之後就可能被用於被竊取的宣告（6.4.1）或重放（Replay）（6.4.5）攻擊。

## 驗證安全對策

重新檢視 [SAML Security](https://docs.oasis-open.org/security/saml/v2.0/saml-sec-consider-2.0-os.pdf) 文件中存在的每一項安全威脅，並確認你已針對你的特定實作中可能存在的威脅採取了適當的對策。

應考慮的額外對策包括：

- 在適當時優先使用 IP 過濾。例如，如果 Google 為每個受信任的夥伴提供獨立的端點，並為每個端點設定 IP 過濾器，這項對策就能防止 Google 最初的安全缺陷。這個步驟有助於抵禦以下攻擊：
    - 被竊取的宣告（6.4.1）
    - 中間人攻擊（6.4.2）
- 優先在 SAML Response 上使用較短的有效期。這個步驟有助於抵禦以下攻擊：
    - 被竊取的宣告（6.4.1）
    - 瀏覽器狀態暴露（6.4.4）
- 優先在 SAML Response 上使用 OneTimeUse。這個步驟有助於抵禦以下攻擊：
    - 瀏覽器狀態暴露（6.4.4）
    - 重放（6.4.5）

需要架構圖嗎？[SAML 技術概覽](https://www.oasis-open.org/committees/download.php/11511/sstc-saml-tech-overview-2.0-draft-03.pdf)包含最完整的圖表。對於採用 Redirect/POST 綁定的 Web Browser SSO Profile，請參閱第 4.1.3 節。事實上，在所有 SAML 文件中，從高層次的角度來看，技術概覽是最有價值的。

## 服務提供者對於未經請求的回應（即 IdP 發起的 SSO）之考量

由於缺乏**登入 [CSRF](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md#possible-csrf-vulnerabilities-in-login-forms)** 防護，未經請求的回應（Unsolicited Response）在設計上本質就比較不安全。這項限制的產生，是因為服務提供者（SP）沒有機會建立登入前的工作階段，或驗證該驗證請求確實是由使用者有意發起的。  

雖然這個設計並未使 IdP 發起的 SSO 特別容易受到中間人（MITM）攻擊，因為如果傳輸安全遭到破壞，這些風險同樣適用於 SP 發起的流程，但它確實移除了登入意圖驗證的一個重要層次。  

儘管有這些疑慮，IdP 發起的 SSO 為了向下相容（特別是 SAML 1.1）仍受到支援。如果必須啟用它，下列步驟（除了上述那些之外）應有助於保護這個流程：

- 遵循 [SAML Profiles（第 4.1.5 節）](https://docs.oasis-open.org/security/saml/v2.0/saml-profiles-2.0-os.pdf)中提到的驗證流程。這個步驟有助於抵禦以下攻擊：
    - 重放（6.1.2）
    - 訊息插入（Message Insertion）（6.1.3）
- 如果 `RelayState` 參數的約定是一個 URL，請確保該 URL 經過驗證，且明確位於允許清單上。這個步驟有助於抵禦以下攻擊：
    - [開放式重新導向（Open Redirect）](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)
- 在 response 或 assertion 層級實作適當的重放偵測。這有助於抵禦以下攻擊：
    - 重放（6.1.2）

## 身分提供者與服務提供者的考量

SAML 協定很少是攻擊者首選的攻擊向量，不過有 cheatsheet 來確保它的穩健性仍然很重要。各個端點更常成為攻擊目標，因此實務上 SAML 權杖是如何產生、又是如何被使用，兩者都很重要。

### X.509 憑證的考量

通常，身分提供者（IdP）與服務提供者（SP）之間的安全關聯，是在 SP 明確選擇信任 IdP 的 X.509 簽署憑證時建立的。這個過程究竟如何發生，會對整體安全態勢有很大的影響。憑證如何產生、憑證的內容是什麼，以及憑證對應的私鑰如何被保護，都對安全態勢有重大影響。例如，如果攻擊者能夠使用 IdP 的簽署金鑰，他們就能鑄造出包含他們想要的任何宣告的 SAML response。

在許多情況下，手動設定該關聯的方法類似於[憑證釘選（Certificate Pinning）](https://cheatsheetseries.owasp.org/cheatsheets/Pinning_Cheat_Sheet.html)，這並不理想。視 IdP 與 SP 的軟體，或各種設計上的考量而定，這可能無法避免。

請記住，憑證的簽章類型可能與 XML 文件的簽署類型不同。憑證對應的私鑰是唯一能用來簽署 XML 文件的金鑰，但簽署演算法則由 IdP 自行決定。最常被支援的簽署演算法是 rsa-sha256。

#### SAML 參與方與組織

最常見的 SAML 使用情境是企業對企業（B2B）。這表示雙方有不同的安全政策、做法與風險容忍度。本指引主要聚焦在 B2B 的使用情境。然而，以 SAML 為基礎的聯合（federation）或 SSO 也常用於組織內部。在這種情況下，第三方 CA 一詞並不適用。該 CA 很可能是依公司標準建立與營運的，它對 SAML 系統所構成的風險不多也不少。第三方 CA 一詞是指由第三方營運的私有 CA。

#### 憑證使用情境

在 SAML 系統中，憑證實際上有 5 種不同的使用情境。雖然本文件主要談的是 IdP 的 SAML 簽署憑證，但這些安全考量適用於所有四張與 SAML 相關的憑證。第五張憑證，也就是 IdP 的 TLS 伺服器憑證，並不比任何其他伺服器憑證更特別或更不特別。

##### IdP SAML 簽署

這是 SP 用來驗證 IdP 之 SAML response 的憑證。IdP 以該憑證對應的私鑰簽署 response。這通常是最重要的憑證與私鑰，因為它保護了傳送給 SP 的身分宣告。

##### IdP SAML 加密

這種情況較少使用，用於 SP 想要保護傳送給 IdP 的 SAML 請求，不僅防止竄改，還要防止資訊洩漏。SAML 請求中不應有敏感資訊，因此較少使用。如果使用，該憑證與私鑰必須與 SAML 簽署憑證不同。

##### SP 簽署

最佳實務是（雖然不是必要）SP 與 IdP 不允許 IdP 發起的 SSO。這表示呼叫者在 SP 啟動他們的 SAML 流程，由此產生一個要給 IdP 的已簽署 SAML 請求。

##### SP 加密

盡可能將敏感屬性排除在前端通道（front-channel）的宣告之外。IdP 使用 SP 的加密憑證來保護宣告，但觀察者可以保留以傳統方式加密的宣告，供日後解密。如果 SP 需要必須保密多年的屬性，請透過受[採用混合式金鑰交換的 TLS 1.3](Transport_Layer_Security_Cheat_Sheet.md#set-the-appropriate-diffie-hellman-groups) 保護、經過驗證的後端通道（back channel）來釋出這些屬性。簽署與加密請使用不同的 SP 金鑰與憑證。

#### 憑證內容

在 SAML 簽署與加密的情境中，X.509 憑證最常被單純當作包裝（wrapper），用來存放用於驗證簽章的公開金鑰，或為 SAML 加密包裝對稱金鑰。儘管如此，憑證可以包含能進一步強化安全的屬性。

OWASP 建議 IdP 與 SP 轉而採用下文提到的 EKU、KU 與金鑰有效期。這些確實能強化安全，並讓驗證方能進一步保護自己。它們也有助於展示對 PKI 規範的遵循。

##### 金鑰與簽署演算法

請分別為 IdP 與每個 SP 盤點憑證主體金鑰、簽發者的簽章演算法、XML Signature 方法與 XML Encryption 方法。單靠後量子的憑證格式，並不會升級宣告的簽署或加密。

透過經過驗證的中繼資料（metadata）輪替簽署金鑰。在與每個夥伴測試替換用金鑰之後，從驗證者的信任中移除已淘汰的 P-256 金鑰。請追蹤你的 SAML 函式庫對可互通的後量子 XML 演算法的支援情況。XML 安全中 ML-DSA、SLH-DSA 與 ML-KEM 的識別碼[已在一份個人 Internet-Draft 中被提出](https://datatracker.ietf.org/doc/draft-eastlake-rfc9231bis-xmlsec-uris/)，尚未標準化。

###### 金鑰

淘汰 P-256 簽署金鑰，並替換任何用於 [XML Encryption 金鑰協議](https://www.w3.org/TR/xmlenc-core1/#sec-ECDH-ES)的 P-256 金鑰。對於傳統簽署，在雙方都支援的情況下使用 P-384 或 P-521，或使用至少 2048 位元且搭配 SHA-256 或更強雜湊的 RSA。依據 [NIST IR 8547 表 2 與表 4](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf)，RSA 與 ECC 公開金鑰演算法在 2030 年之後棄用，並在 2035 年之後不允許使用。請遵循 [PQC 遷移指引](Post_Quantum_Cryptography_Cheat_Sheet.md#stage-2-prioritize-migration-work)。

例如，[Microsoft Entra 聯合規範](https://learn.microsoft.com/en-us/entra/identity/hybrid/connect/how-to-connect-fed-saml-idp#signature-block-requirements)指定宣告簽章使用 RSA。

###### 簽署演算法

使用公開金鑰密碼學簽署資料時，資料會先以所選的演算法雜湊，然後再以私鑰簽署該雜湊值。

IdP 不應使用 SHA-1 作為憑證簽署的雜湊。SHA-256 是最低門檻。話雖如此，如果可能，改用 SHA-384 或 SHA-512 等較大的雜湊演算法，表示你能讓服務更能面向未來。在此語境中，我們談的是憑證的簽署演算法，而不是用來簽署 SAML response XML 的演算法。

##### 憑證有效期

X.509 憑證包含 [`notBefore` 與 `notAfter` 有效期限日期](https://www.rfc-editor.org/rfc/rfc5280.html#section-4.1.2.5)。請在到期前就規劃憑證的更換，而不是忽略有效期間。請依據簽署金鑰的保護方式、用途與威脅模型，選擇其使用期間；請參閱[密碼使用期間與輪替](Key_Management_Cheat_Sheet.md#cryptoperiods-and-rotation)。[NIST SP 800-57 Part 1 Rev. 5 第 5.3.4 節](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-57pt1r5.pdf#page=50)區分了憑證有效期與金鑰使用期間：以相同的公開金鑰更新憑證，並不會輪替私鑰，也不會重新開始其使用期間。

##### 延伸金鑰用途（EKU）與金鑰用途（KU）

[EKU](https://www.rfc-editor.org/rfc/rfc5280#section-4.2.1.12) 描述憑證所預定的特定使用情境。這類使用情境有伺服器驗證、用戶端驗證與程式碼簽署，而這些都不適用於 SAML 簽署。目前沒有被廣泛接受、用於 SAML 簽署的 EKU，但 [RFC 9336](https://www.rfc-editor.org/rfc/rfc9336.txt) 定義了一個理想的 EKU，即 id-kp-documentSigning (1.3.6.1.5.5.7.3.36)。IdP 與 SP 可以考慮以這個 EKU 作為標準。

[KU](https://www.rfc-editor.org/rfc/rfc5280#section-4.2.1.3) 描述私鑰所預定的底層密碼學操作，例如 digitalSignature、nonRepudiation、keyEncipherment 等。IdP 與 SP 可以考慮要求 digitalSignature，並進一步不允許具有其他 KU 的憑證，因為憑證應該只用於一種使用情境。例如，IdP 的 TLS 伺服器憑證絕不能同時是 SAML 簽署憑證。

##### CRL 發布點（CRL Distribution Point，CDP）

[憑證撤銷清單（CRL）發布點](https://www.rfc-editor.org/rfc/rfc5280#section-4.2.1.13)是 CA 表示不應再被信任的憑證清單。它們最常透過 HTTP 傳遞，CRL 的 URL 通常內嵌在每張由 CA 簽發的憑證中。[CRL](https://www.rfc-editor.org/rfc/rfc5280#appendix-C.4) 由 CA 簽署，因此針對 HTTP 的中間人攻擊無法損害清單的完整性，頂多只能竄改它，使之失效。也就是說，攻擊者無法更改它。只有由 CA 簽署的憑證才能有 CRL。如果 SAML 憑證列有 CRL，驗證方應能連到它，且該方應[驗證](https://www.rfc-editor.org/rfc/rfc5280#section-6.3)它。

考慮到私鑰遭洩漏時的風險等級，以及 IdP 對 SP 的關係規模較小，SAML 系統中的各方應建立計畫並備有聯絡人清單，以便在事件發生時通知並快速輪替憑證。許多 SAML 產品與函式庫不支援撤銷檢查，而僅僅撤銷憑證卻沒有協調好的替換，就表示會發生中斷。

##### 線上憑證狀態協定（Online Certificate Status Protocol，OCSP）

[OCSP](https://datatracker.ietf.org/doc/html/rfc6960) 是另一種檢查憑證是否被撤銷的方式。OCSP URL 與 CRL 一樣內嵌在憑證中，並應可透過 HTTP 連到。回應是經過簽署的，因此 MITM 攻擊不會造成完整性問題。OCSP 越來越不受青睞，因為這種交換會造成隱私疑慮。呼叫者的 IP 位址可被看到，所使用的憑證也會被揭露。這對 SAML 而言較不構成問題，因為它並不會洩漏目的地網站，整體使用量也已下降。如果憑證鏈中任何一張憑證上有 OCSP URL，就應使用它來檢查該憑證是否被撤銷。

#### 憑證階層

SAML 簽署憑證可以由三者之一簽署。憑證可以是自簽、由公開 CA 簽署，或由私有 CA 簽署。各有優缺點，不過鑑於目前 WebPKI（公開）與私有 PKI 的狀況，在對憑證的交換採取適當預防措施時，使用自簽的 SAML 憑證顯然是最佳選擇。

##### 憑證簽發者

所有 X.509 憑證都是由一個稱為[簽發者（Issuer）](https://www.rfc-editor.org/rfc/rfc5280#section-4.1.2.4)的權威單位使用私鑰簽署的。這可能是 CA，或在自簽憑證的情況下，是憑證對應的私鑰。在由 CA 簽署的憑證的情況下，簽署者也可能有一張有簽發者的憑證，依此類推。這稱為鏈（chain）或路徑（path），並且應終止於根 CA（根據定義它是自簽的）。應檢查簽發者。如果簽發者是 CA，它的屬性，例如 EKU、KU 與 CRL，也可以被驗證。這應該對[路徑](https://datatracker.ietf.org/doc/html/rfc5280#section-3.2)中的每一張憑證一路進行到根。

##### 公開憑證授權單位（CA）簽署

使用這種憑證類型時，由公開 CA 依據其規則與 [CA Browser Forum](https://cabforum.org/)（CABF）的規則簽發憑證。這些公開的根 CA 會被打包進主要瀏覽器供應商維護的信任存放區（trust store）。網路上大多數事物都信任它們，因為有人確保信任存放區處於它們該在的狀態。

當 IdP 輪替其 SAML 簽署憑證時，每個 SP 都必須同時更新它對該憑證的明確信任。只有少數 SP 時，這可能就很有挑戰性；若有許多 SP，幾乎不可能。這種痛苦導致人們使用有效期盡可能長的 SAML 簽署憑證。這過去在公開 CA 是兩年，後來是 398 天。WebPKI 標準與 CABF 的重點在於 TLS 的伺服器憑證。近期與持續進行的憑證有效期變更，使得由公開 CA 簽發的憑證越來越沒有吸引力。這是因為 CABF 有一條路徑，要讓公開 CA 簽發的憑證只持續 [47 天](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/)。由於 IdP 必須取得憑證、在合理的時間內公告變更，然後再執行變更，這將意味著 IdP 與 SP 會處於永無止境的憑證更新狀態。

值得注意的是，CABF 對 SAML 憑證的使用或取得並沒有治理權，來自其成員 CA 的憑證才是被廣泛認為的公開 CA。也就是說，它們被瀏覽器、作業系統與各種開發框架廣泛信任。

使用由公開 CA 簽署的憑證可以進行撤銷檢查，這能提高安全性，但如果憑證交換沒有受到保護，這可能導致虛假的安全感。

##### 私有 CA 簽署

由於大多數 IdP 與 SP 把 X.509 憑證視為明確的信任，因此可以使用私有 CA 與 PKI。私有 CA 如何設計、建置與營運差異極大，而且要把 CA 營運好，最終成本非常高昂。為了信任第三方的 CA，必須清楚了解該 CA 的生命週期。有兩種稽核類型可以涵蓋這一點，除了建置與營運 CA 之外，兩者的成本都非常高昂。如果你依賴第三方 CA，它們應通過 [WebTrust](http://www.webtrust.org/)、[ETSI](http://www.etsi.org/technologies-clusters/technologies/security/certification-authorities-and-other-certification-service-providers) 或 [SOC 2 Type II](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2) 的稽核。

若處理不當，信任第三方 CA 可能導致意外的過度信任，影響 TLS 與程式碼簽署等事項。如果你選擇信任第三方 CA，請確保它們只被信任用於 IdP 簽章驗證的流程。

由私有 CA 簽發的簽署憑證，其期間不得超出簽署金鑰經核准的使用期間。對由 CA 簽發與自簽的簽署憑證，套用[相同的有效期與輪替政策](#certificate-lifetime)。

##### 自簽

由於大多數 SAML 安全關聯具有明確性，自簽憑證非常適合這個使用情境。憑證的內容與有效期不受簽發 CA（無論是公開或私有）之政策或流程的限制。由於輪替 SAML 憑證可能很痛苦且耗費人力，因此在安全的前提下將憑證有效期設得盡可能長是關鍵。由於 CA 著重於 TLS 的威脅模型，很少有 CA 允許足夠長的有效期。

###### 建立自簽的 SAML 憑證

如果你使用硬體安全模組（HSM），請遵循供應商的說明。此流程使用 openssl。範例使用了過於通用的辨別名稱（distinguished name）。你的通用名稱（Common Name，CN）應該有意義且具體。

1. 產生私鑰：
openssl genrsa -out private.key 2048
或
openssl ecparam -genkey -name secp384r1 -out private.key

2. 建立設定檔（例如 cert.cnf）：

\[req\]
distinguished_name = req_distinguished_name
x509_extensions = v3_ca
prompt = no

\[req_distinguished_name\]
C = US
ST = California
L = San Francisco
O = MyOrganization
OU = MyUnit
CN = SAML Signing

\[v3_ca\]
basicConstraints = CA:FALSE
keyUsage = digitalSignature
extendedKeyUsage = 1.3.6.1.5.5.7.3.36

3. 產生自簽憑證：
openssl req -x509 -new -nodes -key private.key -sha384 -days 365 -out certificate.crt -config cert.cnf -extensions v3_ca

#### 憑證中繼資料 URL

許多 IdP 會發布一個中繼資料 URL，其中包含基本的設定資訊，包括 SAML 簽署憑證。許多 SP 可以使用來自 IdP 的資料，近乎即時地更新簽署憑證資訊。使用這些選項是理想的。當必須使用釘選時，這個模型完全符合[憑證與公開金鑰釘選（Certificate and Public Key Pinning）](https://owasp.org/www-community/controls/Certificate_and_Public_Key_Pinning)的意圖。

中繼資料 URL 應使用 TLS 保護，其伺服器憑證來自被廣泛信任的 WebPKI CA，並符合 [Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html#certificates) 中的指引。

IdP 與 SP 關係的理想狀態，是使用中繼資料 URL，無論使用的是哪一種憑證類型。如果不使用中繼資料 URL，就必須非常小心，確保攻擊者無法說服 SP 信任錯誤的憑證。避免用電子郵件寄送憑證。相反地，就像中繼資料 URL 一樣，透過設定正確的 TLS 來提供它們。

#### 簽署金鑰的保護

SAML 簽署金鑰是首要的安全資產，也是[攻擊者的目標](https://www.microsoft.com/en-us/security/blog/2023/07/14/analysis-of-storm-0558-techniques-for-unauthorized-email-access/)。在建立金鑰，以及視需要將它們複製到 IdP 叢集的節點時，應非常謹慎。以檔案為基礎的金鑰對於能存取的攻擊者而言，要外洩易如反掌。IdP 營運者應強烈考慮使用硬體安全模組（HSM）來保護私鑰。[HSM](https://en.wikipedia.org/wiki/Hardware_security_module) 讓應用程式可以使用金鑰，而金鑰既不能被匯出，也不能被複製。它們有機制可以安全地把金鑰複製到備援的 HSM，而不會讓金鑰暴露在 HSM 之外。高品質的 HSM 應通過 [FIPS 140-2](https://csrc.nist.gov/pubs/fips/140-2/upd2/final) 或 [FIPS 140-3](https://csrc.nist.gov/pubs/fips/140-3/final) 的評級。

### 身分提供者（IdP）的考量

- 驗證 X.509 憑證的演算法相容性、加密強度、出口限制與上述內容
- 驗證用於產生 SAML 權杖的強驗證選項
- IDP 驗證（由哪個 IDP 鑄造權杖）
- 與通用的網際網路時間來源同步
- 定義身分驗證的保證等級（levels of assurance）
- 對於身分宣告，優先使用非對稱識別碼，而非個人可識別資訊（例如社會安全號碼等）
- 簽署每個個別的 Assertion，或整個 Response 元素

### 服務提供者（SP）的考量

- 驗證使用者的工作階段狀態
- 在使用 SAML 權杖時設定授權情境的粒度（你是使用群組、角色，還是屬性）
- 確保每個 Assertion 或整個 Response 元素都已簽署
- [驗證簽章](#validate-signatures)
- 驗證是否由獲授權的 IdP 簽署
- 如果有 CRL/OCSP，則針對它們驗證 IDP 憑證是否已被撤銷
- 驗證 `<samlp:Response>` 上的 `Destination` 屬性與 SP 預期的 Assertion Consumer Service（ACS）URL 完全相符（[SAML Core 2.0 §3.2.2.1](https://docs.oasis-open.org/security/saml/v2.0/saml-core-2.0-os.pdf)）。拒絕缺少 `Destination` 或兩者不相符的 response，這可防止跨 SP 的宣告重放。
- 驗證 `<saml:Audience>` 與 SP 的 EntityID 相符
- 驗證 NotBefore 與 NotOnOrAfter
- 驗證 Recipient 屬性、`InResponseTo` 與 `<saml:SubjectConfirmationData>`（`Recipient`、`NotOnOrAfter`、`InResponseTo`）
- 針對為該夥伴設定的受信任金鑰與允許的 XML Signature 方法，驗證每個簽章。拒絕已淘汰的金鑰，包括 P-256。拒絕基於 SHA-1 的演算法（`http://www.w3.org/2000/09/xmldsig#rsa-sha1`、`...#hmac-sha1`）與 `<ds:DigestMethod Algorithm="...sha1">`。NIST SP 800-131A Rev. 2 不允許在數位簽章中使用 SHA-1。
- 驗證 XML 簽章的 `<ds:Reference URI>` 解析到已簽署的 Assertion 或 Response，且用於驗證的確切宣告受該已驗證的簽章所保護。[SAML Core 第 5.3 與 5.4 節](https://docs.oasis-open.org/security/saml/v2.0/saml-core-2.0-os.pdf)定義了簽章繼承與參照；[已核准的勘誤 E93](https://docs.oasis-open.org/security/saml/v2.0/errata05/os/saml-v2.0-errata05-os.html#__RefHeading__10669_188893729) 允許在瀏覽器 SSO 規範中使用 Response 簽章。拒絕位於已驗證之簽署內容以外的宣告，並遵循[簽章包裝防禦](#validate-signatures)。
- 定義 SAML 登出的準則
- 只透過 TLS 等安全的傳輸方式交換宣告
- 定義工作階段管理的準則
- 盡可能驗證從 SAML 票證宣告取得的使用者身分。

## 輸入驗證

SAML 是安全協定，並不表示輸入驗證就不再需要。

- 確保所有 SAML 提供者／消費者都進行適當的[輸入驗證](Input_Validation_Cheat_Sheet.md)。

## 密碼學

依賴密碼學演算法的解決方案，需要跟上密碼分析的最新發展。

- 確保鏈中所有 SAML 元素都使用[強加密](Cryptographic_Storage_Cheat_Sheet.md#algorithms)
- 考慮停止支援[不安全的 XMLEnc 演算法](https://www.w3.org/TR/xmlenc-core1/#sec-RSA-1_5)

## 參考資料

- [OASIS: Security and Privacy Considerations for SAML 2.0](https://docs.oasis-open.org/security/saml/v2.0/saml-sec-consider-2.0-os.pdf)
- [OASIS: Assertions and Protocols for SAML 2.0](https://docs.oasis-open.org/security/saml/v2.0/saml-core-2.0-os.pdf)
- [OASIS: Profiles for SAML 2.0](https://docs.oasis-open.org/security/saml/v2.0/saml-profiles-2.0-os.pdf)
