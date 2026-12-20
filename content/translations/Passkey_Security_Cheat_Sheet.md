# Passkey 安全 Cheat Sheet

## 簡介

Passkey 是[可探索的 WebAuthn 公開金鑰憑證](https://www.w3.org/TR/webauthn-3/#client-side-discoverable-public-key-credential-source)，用於無密碼驗證，且不需要將共用祕密傳送給應用程式。網頁應用程式透過 WebAuthn 使用 passkey。驗證器（authenticator）保管私密金鑰，依賴方（relying party）則儲存公開金鑰。Passkey 的作用範圍限於某個依賴方識別碼（RP ID），在流程（ceremony）與伺服器端驗證都正確實作時，這提供了抗釣魚的能力。

本 Cheat Sheet 適用於建構 passkey 註冊、驗證、憑證管理與帳號復原之 WebAuthn 依賴方端的開發人員。其範圍包括與[平台及漫遊驗證器](https://www.w3.org/TR/webauthn-3/#sctn-authenticator-taxonomy)搭配使用的 passkey，包括支援可探索憑證的安全金鑰，以及同步式與裝置綁定式的 passkey。[舊版 FIDO U2F/CTAP1 第二因素憑證](https://www.w3.org/TR/webauthn-3/#sctn-backwards-compatibility-with-fido-u2f)不在本 passkey 範圍內。主要建議如下：

- 使用持續維護的 WebAuthn 伺服器函式庫，並在伺服器上驗證流程中每一個必要欄位。
- 將註冊綁定到預期的帳號，並要求在變更 passkey 之前先進行近期的驗證。
- 將使用者在場（user presence，UP）與使用者驗證（user verification，UV）視為不同的安全屬性。
- 設計憑證管理與復原時，要像設計驗證一樣謹慎。
- 支援多個驗證器，這樣遺失其中一個裝置時，才不會被迫採用薄弱的復原途徑。

## 了解安全模型

### 元件與術語

- **依賴方（relying party，RP）** 是註冊並驗證使用者的應用程式。
- **用戶端（client）** 是呼叫 WebAuthn API 的瀏覽器或其他軟體。
- **驗證器（authenticator）** 建立憑證並簽署驗證斷言。它可以內建在裝置中，也可以是獨立的漫遊驗證器。
- [**WebAuthn/FIDO2 協定**](https://www.w3.org/TR/webauthn-3/#sctn-intro)涵蓋 RP、用戶端與驗證器。WebAuthn 是供 RP 使用、面向網頁的 API，而 CTAP 負責用戶端與漫遊驗證器之間的通訊。
- **Passkey** 是用於無密碼驗證的可探索 WebAuthn 憑證。它可以由平台或漫遊驗證器持有，也可以是裝置綁定式，或由憑證提供者在裝置之間同步。
- **憑證 ID（credential ID）** 向 RP 識別某個憑證。對應的私密金鑰仍由驗證器控制。
- **使用者代號（user handle）** 是由 RP 產生、代表某個帳號的不透明識別碼。它不是使用者名稱或電子郵件地址。
- **使用者在場（UP）** 表示有人與驗證器互動。
- **使用者驗證（UV）** 表示驗證器在本機驗證了使用者，例如透過 PIN 或生物辨識。

不要將 UP 與 UV 視為等同。當預期 passkey 必須滿足多因素或其他高保證度的驗證政策時，請要求 UV。Passkey 並不會因為驗證器支援 UV 就自動成為多因素；RP 必須[要求 UV 並驗證回傳的 UV 旗標](https://www.w3.org/TR/webauthn-3/#user-verification)。

### 安全屬性與限制

[WebAuthn 憑證的範圍限於某個 RP](https://www.w3.org/TR/webauthn-3/#sctn-rp-benefits)，且簽署的回應包含該 RP ID 的雜湊。用戶端資料也會將回應綁定到網頁來源與流程挑戰（challenge）。因此，正確的驗證能讓 RP 獲得抗釣魚、驗證者名稱綁定與抗重放的能力。

這些屬性並不保護帳號生命週期的每個部分。Passkey 本身無法防止：

- 已被入侵的已驗證工作階段加入由攻擊者控制的 passkey。
- 不安全的復原流程繞過 passkey 驗證。
- 伺服器端的憑證記錄被關聯到錯誤的帳號。
- 應用程式程式碼、授權或工作階段管理的漏洞。
- 用於同步 passkey 的裝置、驗證器或帳號遭到入侵。

請將[驗證 Cheat Sheet](Authentication_Cheat_Sheet.md)、[工作階段管理 Cheat Sheet](Session_Management_Cheat_Sheet.md)與[交易授權 Cheat Sheet](Transaction_Authorization_Cheat_Sheet.md)中的控制措施套用到周邊的應用程式。

### 謹慎選擇 RP ID

RP ID 決定憑證可以在何處使用。請使用涵蓋預期應用程式、範圍最小且穩定的網域。不要只為了與不相關的子網域共用憑證，就使用可註冊的上層網域。WebAuthn 規格討論了 [RP ID 與來源關係的安全影響](https://www.w3.org/TR/webauthn-3/#sctn-validating-origin)；RP ID 範圍內任一來源遭到入侵，都可能影響該 RP 部署的安全。

伺服器在註冊與驗證期間，必須使用相同的預期 RP ID。維護一份明確的允許來源清單，在適用時包含協定、主機與連接埠。不要從不受信任的請求標頭建構預期的來源。

原生應用程式的來源依平台而異。[Apple 的原生 passkey API 回報的是 HTTPS 來源](https://developer.apple.com/forums/thread/719003)，由 `https://` 與 RP ID 組成，並對照應用程式的 Associated Domains 進行驗證。Android 應用程式回報的來源是類似 `android:apk-key-hash:<hash>` 的字串，由應用程式簽署憑證衍生而來，而兩個平台都依據你託管的關聯檔案來決定應用程式是否可以使用你的 RP ID：Android 上是 [`/.well-known/assetlinks.json`](https://developer.android.com/identity/credential-manager/prerequisites)，Apple 平台上則是 [`/.well-known/apple-app-site-association`](https://developer.apple.com/documentation/xcode/supporting-associated-domains) 中的 `webcredentials` 項目（請參閱 [RP ID 與應用程式來源概觀](https://web.dev/articles/webauthn-rp-id)）。伺服器必須[將每個預期的來源與其允許清單比對](https://developer.android.com/identity/passkeys/create-passkeys)，且清單中須為明確的項目，絕不能是樣式（pattern）。請將這兩個關聯檔案視為 RP 攻擊面的一部分，並採用與來源允許清單相同的變更控管。過於寬鬆的關聯可能授權非預期的應用程式使用 RP 範圍的憑證。寬鬆的伺服器來源允許清單會削弱回應驗證；但它本身並不會繞過平台的應用程式關聯檢查，也不會讓應用程式取得使用者的 passkey。

[WebAuthn 僅限於安全情境（secure context）](https://www.w3.org/TR/webauthn-3/#sctn-api)。請透過 HTTPS 提供註冊、驗證與憑證管理頁面，並保護它們免於腳本注入。除非是經過刻意且審查過的設計，並使用[所需的 Permissions Policy 與來源驗證](https://www.w3.org/TR/webauthn-3/#sctn-iframe-guidance)，否則避免在嵌入的框架中使用跨來源 WebAuthn。

### 使用持續維護的函式庫

不要自行實作 CBOR 解析、COSE 金鑰處理、證明（attestation）驗證或斷言（assertion）驗證。請使用實作了 W3C 依賴方驗證步驟、且持續維護的伺服器端 WebAuthn 函式庫。保持其更新，並在自動化測試中納入成功與失敗的註冊及驗證流程。

函式庫並不會自動讓帳號工作流程變得安全。應用程式仍須負責簽發與消耗挑戰、選擇預期的 RP ID 與來源、將流程綁定到正確的工作階段與帳號、強制執行 UV 政策，以及管理憑證的生命週期事件。

## 安全的 Passkey 註冊

### 建立已授權的帳號情境

註冊會將新的驗證器附加到帳號，必須視為敏感的帳號變更。

- 對現有帳號，要求近期已驗證的工作階段，並在新增 passkey 之前重新驗證使用者。不要只依賴持有長效的工作階段 cookie。
- 對新帳號，將流程綁定到已驗證的帳號建立交易。不要讓用戶端提供的帳號識別碼選擇到不同的帳號。
- 如[跨站請求偽造防範 Cheat Sheet](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)所述，保護註冊的啟動與完成端點免於跨站請求偽造。
- 套用速率限制，並記錄失敗與成功的註冊嘗試。

### 產生並綁定註冊選項

使用密碼學安全的隨機數產生器產生註冊挑戰。WebAuthn 的安全考量要求[至少 16 個隨機位元組](https://www.w3.org/TR/webauthn-3/#sctn-cryptographic-challenges)；請讓它迅速到期，且只接受一次。儲存伺服器端狀態，將挑戰綁定到：

- 註冊流程的類型。
- 已驗證的工作階段與預期的帳號。
- 預期的 RP ID 與來源政策。
- 預期的使用者驗證與證明政策。
- 到期時間。

不要把為驗證簽發的挑戰當作註冊挑戰接受，也不要把為某個帳號簽發的挑戰用於另一個帳號的流程。無論流程成功還是以終結性的方式失敗，都要讓該挑戰失效。

遵循 WebAuthn 的[使用者代號隱私指引](https://www.w3.org/TR/webauthn-3/#sctn-user-handle-privacy)，產生穩定、不透明、且不包含使用者名稱、電子郵件地址或其他個人識別資訊的使用者代號。使用者代號必須在 RP 內識別唯一的帳號，且不得重新指派給另一個帳號。

可能的話，將帳號現有的憑證 ID 納入 `excludeCredentials`。這能透過避免重複註冊來改善使用者體驗，但伺服器仍須強制憑證的唯一性。

讓 RP 的註冊演算法清單（`pubKeyCredParams`）保持可設定，並依偏好排序。當用戶端、驗證器與驗證者都支援時，優先提供 ML-DSA（ML-DSA-44、-65 與 -87 的 [COSE 識別碼](https://www.iana.org/assignments/cose/cose.xhtml)分別為 -48、-49 與 -50）。對傳統憑證，優先使用 ES384（-35）。用戶端與驗證器會盡力遵守這個順序。

如果 RP 接受 RS256（-257）憑證，請要求 RSA 模數至少 2048 位元，這與 [NIST FIPS 186-5 第 5.1 節](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.186-5.pdf)及 [RFC 8812 第 2 節](https://www.rfc-editor.org/rfc/rfc8812.html#section-2)一致。

在使用者有經過測試的替代方案時，不要提供 P-256 或 EdDSA。請參閱[淘汰 P-256 與 EdDSA 憑證](#retire-p-256-and-eddsa-credentials)。

### 淘汰 P-256 與 EdDSA 憑證

本系列[將 P-256 視為已被破解，並棄用 EdDSA](Post_Quantum_Cryptography_Cheat_Sheet.md#stage-2-prioritize-migration-work)。下列日期是專案政策。[NIST 2026 年 12 月 3 日的聲明](https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security)與針對國家安全系統的 [NSA 諮詢公告 PP-26-4956](https://www.aha.org/system/files/media/file/2026/12/national-security-agency-cybersecurity-advisory-immediate-actions-to-push-toward-post-quantum-december-2026.pdf)，是加速遷移的理由。

#### 遷移時程

- **立即生效：** 記錄每個已註冊憑證的簽章演算法，例如使用 [`getPublicKeyAlgorithm()`](https://www.w3.org/TR/webauthn-3/#dom-authenticatorattestationresponse-getpublickeyalgorithm)。追蹤有多少帳號只有使用即將淘汰演算法的 passkey。凡是使用者有經過測試的替代方案之處，停止對新的註冊提供 P-256 與 EdDSA。在驗證器與依賴方都支援的情況下，優先使用 ML-DSA（[1Password 的 ML-DSA passkey 發表](https://1password.com/blog/post-quantum-passkeys)說明了目前的平台限制）。P-384 是相容裝置上的過渡性傳統選項（[Yubico 依韌體版本列出 ES384 的支援情形](https://developers.yubico.com/WebAuthn/WebAuthn_Developer_Guide/Algorithms.html)）。
- **2027 年 6 月 30 日前：** Passkey 提供者應推出受支援的替代方案。依賴方應從預設的註冊選項中移除 P-256 與 EdDSA。完成由組織管理驗證器的管理員之遷移。
- **2027 年 12 月 31 日前：** 在受管理的部署中，停止接受 P-256 與 EdDSA 的登入。對面向大眾的服務採用相同的淘汰日期，並允許範圍狹窄的例外。每個例外都需要指名的負責人、書面的風險接受，以及到期日。

#### 註冊與復原

變更網站的註冊設定只會影響新的憑證，因為演算法是[在憑證建立時就固定的](https://www.w3.org/TR/webauthn-3/#dom-publickeycredentialparameters-alg)。每個現有的 passkey 都需要在網站上註冊一個替代的 passkey。在遷移期間，提示使用者註冊替代的 passkey，驗證以該特定憑證進行的全新登入，然後撤銷舊的憑證。依照 [NIST SP 800-63B-4 的帳號復原](https://pages.nist.gov/800-63-4/sp800-63b.html#recovery)，測試錯過期限使用者（包括休眠帳號）的[復原](#account-recovery-and-bootstrap)流程。

註冊政策應根據使用者是否能取得相容的驗證器。新推出的公開網站仍要服務擁有現有硬體的人。[Seedkeeper 的文件](https://docs.seedkeeper.io/docs/developers/device-capabilities)指出其 PRO 驗證器只支援 ES256，而當驗證器不支援[網站提供的任何演算法](https://www.w3.org/TR/webauthn-3/#dom-publickeycredentialcreationoptions-pubkeycredparams)時，WebAuthn 註冊就會失敗。

#### 演算法識別碼

WebAuthn [將下列每一組視為相同的演算法](https://www.w3.org/TR/webauthn-3/#dom-publickeycredentialcreationoptions-pubkeycredparams)，所以要對兩個識別碼都套用政策：

- 使用 SHA-256 的 P-256：ES256（`-7`）與 ESP256（`-9`）。
- Ed25519，本系列同樣棄用它：EdDSA（`-8`，WebAuthn 將其限制為 Ed25519）與 Ed25519（`-19`）。Ed25519 是獨立的曲線。如果你的函式庫支援，也要拒絕 Ed448（`-53`）。

如果適用的指引有所變更，或已證實受影響演算法能實際偽造簽章，請提前期限。如果已證實可偽造，請在註冊替代憑證之前要求獨立的帳號擁有權證明。

### 驗證註冊回應

下圖摘要說明關鍵檢查，以及由哪一方執行。

![Registration ceremony sequence diagram](../assets/Passkey_Security_Cheat_Sheet_Registration_Ceremony.png)

透過所選的函式庫，遵循 WebAuthn 的[註冊驗證程序](https://www.w3.org/TR/webauthn-3/#sctn-registering-a-new-credential)。至少要確保伺服器驗證：

- 用戶端資料的類型是 `webauthn.create`。
- 回傳的挑戰與簽發的挑戰完全相符。
- 來源是 RP 允許清單中完全相符的成員。
- RP ID 雜湊與預期的 RP ID 相符。
- 已設定 UP 旗標，且在要求 UV 時已設定 UV 旗標。
- 公開金鑰演算法是 RP 所提供且允許的演算法之一。
- 憑證公開金鑰與憑證 ID 在結構上有效。
- 任何被要求的擴充功能都依 RP 政策處理。
- 當 RP 的政策要求時，驗證證明（attestation）。

只有在所有檢查都成功之後才儲存憑證。將它與來自伺服器端流程狀態的帳號關聯，絕不使用用戶端回傳的帳號識別碼。在整個 RP 範圍內強制憑證 ID 的唯一性，並讓帳號關聯的變更可被稽核。

儲存憑證 ID、公開金鑰、使用者代號的關聯、演算法、相關的傳輸方式、建立時間、使用者可見的名稱，以及函式庫所需的驗證器資料。若有回傳，請儲存備份資格（backup eligibility）與備份狀態（backup state），但不要把這些值當作某個特定提供者或裝置值得信任的證明而對外揭露。

### 將證明降到最低

大多數面向大眾的應用程式應該不使用證明（attestation），也不應該將使用者限制在某個驗證器型號清單中。WebAuthn 記載了[證明的限制](https://www.w3.org/TR/webauthn-3/#sctn-attestation-limitations)與[證明的隱私考量](https://www.w3.org/TR/webauthn-3/#sctn-attestation-privacy)；證明並不能證明驗證器日後不會遭到入侵。

只有在有書面記載的企業或法規要求，能正當化強制驗證器來源或屬性時，才使用證明。如果需要證明：

- 定義可接受的格式、信任錨（trust anchor）、中繼資料與失敗時的行為。
- 驗證完整的證明鏈與相關的狀態資訊。
- 規劃中繼資料與信任錨的更新。
- 提供經過審查的例外或復原流程，且不會悄悄移除該政策。

## 安全的 Passkey 驗證

### 產生並綁定驗證選項

為每一次驗證流程產生新的、不可預測的挑戰。將它綁定到流程類型、預期的 RP ID、來源政策、UV 要求、工作階段或交易情境，以及到期時間。只消耗一次。

對於先選帳號的驗證，在 `allowCredentials` 中只送出登記在所選帳號下的憑證 ID。使用通用的回應與一致的行為，讓選擇帳號的步驟不會洩漏某個帳號是否存在。

對於無使用者名稱的驗證，省略 `allowCredentials` 並使用可探索憑證。驗證之後，使用回傳的使用者代號與憑證 ID 來找出伺服器端的憑證記錄。要求這兩個值解析到同一個帳號；不要信任顯示名稱或其他由用戶端提供的身分聲明。

條件式中介（conditional mediation）可以改善 passkey 的探索性，並能與密碼欄位並存。請將它視為啟動同一個驗證流程的另一種方式，而不是不同的驗證政策。

### 驗證驗證回應

下圖摘要說明關鍵檢查，以及由哪一方執行。

![Authentication ceremony sequence diagram](../assets/Passkey_Security_Cheat_Sheet_Authentication_Ceremony.png)

透過所選的函式庫，遵循 WebAuthn 的[斷言驗證程序](https://www.w3.org/TR/webauthn-3/#sctn-verifying-assertion)。至少要確保伺服器驗證：

- 用戶端資料的類型是 `webauthn.get`。
- 挑戰與一個未到期、未使用過的驗證挑戰完全相符。
- 來源是 RP 允許清單中完全相符的成員。
- RP ID 雜湊與預期的 RP ID 相符。
- 憑證 ID 存在，且屬於已驗證的流程情境所選擇的帳號。
- 憑證處於啟用狀態，其儲存的演算法依 RP 的淘汰政策仍被允許，且其簽章能以儲存的公開金鑰驗證。
- 已設定 UP 旗標，且在政策要求時已設定 UV 旗標。
- 回傳的使用者代號（若有）與憑證的帳號相符。
- 擴充功能的輸出與跨來源指示符合 RP 政策。

只有在每一項必要檢查都成功之後，才建立已驗證的應用程式工作階段。在驗證時輪替工作階段識別碼，並套用[工作階段管理 Cheat Sheet](Session_Management_Cheat_Sheet.md)中的控制措施。

### 保守地處理簽章計數器

非遞增的簽章計數器（signature counter）可能表示驗證器可能被複製、發生故障，或受到亂序斷言處理的影響。WebAuthn 的[簽章計數器考量](https://www.w3.org/TR/webauthn-3/#sctn-sign-counter)說明了為什麼它並非通用的複製偵測機制。有些驗證器沒有實作計數器，而同步的憑證可能被多個驗證器實例使用，其計數器行為並非嚴格單調。

當非零的計數器沒有如預期遞增時，請記錄該事件，並與其他帳號風險訊號一起評估。不要僅因計數器異常就自動鎖定每一位使用者。遵循所選函式庫的指引，並記錄 RP 的回應政策。

### 使用安全的失敗行為

回傳通用的驗證錯誤，不要區分未知帳號、未知憑證、簽章失敗或政策拒絕。盡可能讓對外可見的回應時間保持一致。依帳號與相關的網路或裝置訊號限制嘗試速率，但不要造成輕易就能達成的帳號鎖定阻斷服務。

失敗的 passkey 流程不得悄悄退回較弱的方法。中間人（adversary-in-the-middle）釣魚並不能擊敗正確驗證的 passkey 流程；它是把使用者引導到仍然啟用的任何備援方法，而 [NIST SP 800-63B-4 第 3.2.5 節](https://pages.nist.gov/800-63-4/sp800-63b.html)指出，涉及手動輸入驗證器輸出的驗證器（例如 OTP 與帶外代碼）並不具抗釣魚能力。如果存在備援方法，請讓它成為刻意、有記錄、政策上有文件說明的路徑，而不是預設的錯誤處理，並遵循 [MFA 降級攻擊](Multifactor_Authentication_Cheat_Sheet.md#mfa-downgrade-attacks)的指引。

記錄足夠的結構化資訊以調查失敗，但絕不記錄挑戰、完整的憑證回應、工作階段識別碼，或不必要的使用者識別資料。[記錄 Cheat Sheet](Logging_Cheat_Sheet.md)提供了一般的記錄指引。

## 保護憑證生命週期與復原

### 憑證管理

提供一個已驗證的憑證管理頁面，讓使用者可以檢視並管理他們的 passkey。顯示使用者自選的名稱、建立日期與最後使用日期，而不是直接顯示原始的憑證 ID。

- 在新增或移除 passkey、變更復原方式，或停用最後一個強驗證器之前，要求近期的重新驗證。
- 允許使用者註冊多個驗證器。
- 在新增或移除 passkey 時，透過既有的受信任管道通知使用者。
- 將註冊、使用、重新命名與撤銷記錄為安全事件。
- 當使用者移除憑證或回報遭到入侵時，立即在伺服器上撤銷該憑證。
- 在移除最後一個 passkey 之前，確認至少還剩一種可用的驗證或復原方式。

不要悄悄將憑證記錄重新指派給不同的帳號。資料庫遷移與對憑證與帳號對應的管理性變更，需要完整性控制、授權檢查與稽核記錄。將非預期的重複憑證 ID 視為需要調查的錯誤。

在支援的情況下，WebAuthn 的訊號方法（signal methods）可以協助憑證提供者在 RP 刪除憑證或更新使用者詳細資料後，調和其本機狀態。這些訊號能改善一致性，但並不能取代伺服器端的撤銷。

### 帳號復原與初始建立

Passkey 帳號的實際安全性，受限於其最弱的復原途徑。優先採用基於另一個已註冊 passkey、獨立受保護的復原碼，或適合應用程式風險的高保證度身分流程的復原方式。

- 鼓勵使用者在遺失某一個驗證器之前，先註冊多個驗證器。
- 將復原碼當作驗證祕密來保護，安全地儲存，讓它們只能使用一次，並讓使用者可以重新產生。
- 對復原嘗試套用速率限制、風險檢查、通知與額外的審查。
- 對高風險帳號，不要讓電子郵件或 SMS 復原悄悄繞過更強的驗證政策。
- 復原之後，輪替工作階段，視情況檢視或撤銷現有的憑證，並通知使用者。
- 當復原顯示帳號遭接管的風險升高時，在高影響力的動作之前套用延遲或額外的驗證。

更多細節請參閱[忘記密碼 Cheat Sheet](Forgot_Password_Cheat_Sheet.md)，以及[多因素驗證 Cheat Sheet](Multifactor_Authentication_Cheat_Sheet.md)中的復原指引。

### 同步式與裝置綁定式憑證

[同步式 passkey](https://pages.nist.gov/800-63-4/sp800-63b/syncable/)讓憑證能在多個裝置上使用，改善了可用性。它們的安全性也取決於憑證提供者的帳號保護、裝置註冊、同步與復原控制措施。裝置綁定式憑證可以支援要求金鑰必須留在特定驗證器上的政策，但需要有可用性與替換計畫。

依據應用程式的威脅模型選擇政策：

- 面向大眾的應用程式通常應支援同步式 passkey，並為使用者提供額外驗證器與復原的安全選項。
- 當營運控制措施足以正當化互通性的降低時，企業或高保證度的應用程式可以要求受管理的、裝置綁定式的驗證器與證明。
- 在適當的地方，將備份資格與備份狀態作為風險與政策的輸入。不要將它們當作使用者驗證的結果，或特定同步提供者的證明。
- 不要假設同步式 passkey 能滿足每個保證等級。例如，NIST 不允許在驗證保證等級 3（AAL3）使用可同步的驗證器。

## 部署與審查檢查清單

請將此檢查清單與 W3C 的[註冊](https://www.w3.org/TR/webauthn-3/#sctn-registering-a-new-credential)及[驗證](https://www.w3.org/TR/webauthn-3/#sctn-verifying-assertion)驗證程序一併使用。

### 伺服器與協定

- 使用持續維護的 WebAuthn 伺服器函式庫，並保持更新。
- 產生至少 16 位元組、密碼學隨機、單次使用且會到期的挑戰。
- 將每個挑戰綁定到其流程、帳號或工作階段情境、RP ID、來源與政策。
- 維護精確的來源允許清單與有文件記載的 RP ID。
- 明確列出原生應用程式來源，並將 `assetlinks.json` 與 `apple-app-site-association` 檔案與允許清單一同進行變更控管。
- 驗證類型、挑戰、來源、RP ID 雜湊、UP、必要的 UV、憑證擁有權與簽章。
- 安全地儲存公開金鑰與憑證中繼資料，並強制憑證 ID 的唯一性。
- 將計數器視為風險訊號，而不是通用的複製偵測。
- 以支援的瀏覽器與驗證器測試註冊與驗證。

### 帳號工作流程

- 對 passkey 的註冊、移除與復原變更，要求近期的驗證。
- 將新憑證綁定到由伺服器選定的帳號。
- 支援多個驗證器與立即的伺服器端撤銷。
- 通知使用者憑證生命週期的變更，並保留有用的稽核事件。
- 讓復原的強度與 passkey 驗證的安全性相稱。
- 使用通用的錯誤訊息，並保護先選帳號的流程免於列舉（enumeration）。
- 絕不讓失敗的 passkey 流程悄悄退回不具抗釣魚能力的方法。

### 隱私與營運

- 讓使用者代號保持不透明，且不含個人識別資訊。
- 除非有書面記載的要求能正當化，否則避免使用證明。
- 不要在使用者介面、URL 或記錄中暴露原始的憑證 ID。
- 將儲存的驗證器中繼資料降到最低，並限制對其存取。
- 監控註冊、驗證、復原與管理性的對應變更。
- 記錄針對遭入侵的驗證器、同步帳號、RP 來源或 WebAuthn 函式庫的事件處理程序。

## 參考資料

- [W3C Web Authentication Level 3](https://www.w3.org/TR/webauthn-3/)
- [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html)
- [NIST SP 800-63B-4: Syncable Authenticators](https://pages.nist.gov/800-63-4/sp800-63b/syncable/)
