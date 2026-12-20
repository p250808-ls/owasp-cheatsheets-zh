# Forgot Password Cheat Sheet

## 簡介

為了實作完善的使用者管理系統，系統會整合**忘記密碼（Forgot Password）**服務，讓使用者可以請求重設密碼。

雖然這項功能看起來簡單明瞭、容易實作，卻是常見的弱點來源，例如著名的[使用者列舉攻擊](https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/03-Identity_Management_Testing/04-Testing_for_Account_Enumeration_and_Guessable_User_Account.html)。

以下簡短的指引可作為保護忘記密碼服務的快速參考：

- **無論帳號存在與否，都回傳一致的訊息。**
- **確保回應使用者訊息所花的時間一致。**
- **使用旁路通道（side-channel）傳達重設密碼的方法。**
- **使用 [URL 權杖](#url-tokens)，這是最簡單、最快的實作方式。**
- **確保產生的權杖或代碼符合：**
    - **以密碼學上安全的演算法隨機產生。**
    - **長度足以抵禦暴力破解攻擊。**
    - **安全地儲存。**
    - **僅能使用一次，並於適當期間後過期。**
- **在出示有效權杖之前，不要對帳號做任何變更，例如鎖定帳號。**

本 cheat sheet 著重於重設使用者密碼。有關重設多因素驗證（MFA）的指引，請參閱 [Multifactor Authentication Cheat Sheet](Multifactor_Authentication_Cheat_Sheet.md#resetting-mfa) 的相關章節。

## 忘記密碼服務

密碼重設流程可分為兩個主要步驟，詳見以下各節。

### 忘記密碼請求

當使用者使用忘記密碼服務並輸入使用者名稱或電子郵件時，應遵循以下作法來實作安全的流程：

- 無論帳號存在與否，都回傳一致的訊息。
- 確保回應在一致的時間內回傳，以防攻擊者藉此列舉哪些帳號存在。可以透過非同步呼叫，或確保執行相同的邏輯（而不是使用快速結束的方法）來達成。
- 實作防範過度自動化提交的保護措施，例如針對每個帳號進行速率限制、要求 CAPTCHA，或其他控制措施。否則攻擊者可能每小時對特定帳號發出數千次密碼重設請求，讓使用者的接收系統（例如電子郵件收件匣或簡訊）被無用的請求淹沒。
- 採用一般的安全措施，例如 [SQL 注入防範方法](SQL_Injection_Prevention_Cheat_Sheet.md)與[輸入驗證](Input_Validation_Cheat_Sheet.md)。

### 使用者重設密碼

使用者透過提供權杖（經由電子郵件寄送）或代碼（經由簡訊或其他機制寄送）證明自己的身分後，應將密碼重設為新的安全密碼。為了確保此步驟安全，應採取的措施如下：

- 使用者應輸入兩次所設定的密碼來確認。
- 確保已訂定安全的密碼政策，且與應用程式其他部分一致。
- 依循[安全作法](Password_Storage_Cheat_Sheet.md)更新並儲存密碼。
- 寄送電子郵件通知使用者其密碼已被重設（不要在電子郵件中寄送密碼！）。
- 使用者設定好新密碼後，應透過一般機制登入。不要自動讓使用者登入，因為這會讓驗證與工作階段處理的程式碼更複雜，並增加引入弱點的可能性。
- 詢問使用者是否要讓其所有現有的工作階段失效，或自動讓這些工作階段失效。

### 疑似遭入侵後的帳號復原

單靠重設密碼，可能無法讓遭入侵的帳號恢復控制。攻擊者可能仍持有有效的工作階段，或可能已經更改了復原資訊或 MFA 方式。

在復原可能遭入侵的帳號時：

- 不要只依賴最近新增或變更的復原資訊。請使用獨立、先前已建立的復原憑據（例如已儲存的復原碼），並以符合該帳號保證等級要求的組合來運用。請參閱 [NIST 帳號復原指引](https://pages.nist.gov/800-63-4/sp800-63b/events/#recovery)。
- 不要自動恢復已被取代的復原信箱位址或電話號碼；它們可能是因為遺失或遭入侵才被替換掉。
- 對於已確認遭入侵的驗證器（authenticator），應依循 [NIST 針對遭入侵驗證器的指引](https://pages.nist.gov/800-63-4/sp800-63b/events/#loss-theft-damage-and-compromise)，立即暫停或使其失效。
- 與已驗證身分的帳號擁有者一起檢視復原信箱位址、電話號碼與 MFA 方式，並移除未經授權的變更。[Google 的遭入侵帳號指引](https://support.google.com/accounts/answer/6294825)指出了需要檢視與修正的這些設定。
- 成功復原後，讓現有的工作階段，以及尚未使用的密碼重設與復原連結或代碼全部失效，使它們無法恢復攻擊者的存取。請參閱[工作階段失效指引](Session_Management_Cheat_Sheet.md#session-expiration)。
- 透過所有適用的已登記通知地址通知使用者，包括仍可安全使用的既有管道。內容須包含回報未經授權復原的說明與聯絡資訊，如 [NIST 帳號通知指引](https://pages.nist.gov/800-63-4/sp800-63b/events/#notification)所述。

相關控制措施請參閱[風險事件後的重新驗證](Authentication_Cheat_Sheet.md#re-authentication-after-risk-events)與 [MFA 復原](Multifactor_Authentication_Cheat_Sheet.md#resetting-mfa)。

## 方法

為了讓使用者可以請求重設密碼，你需要有某種方式識別使用者，或有透過旁路通道聯繫使用者的手段。

可以透過下列任何一種方法來達成：

- [URL 權杖](#url-tokens)。
- [PIN](#pins)
- [離線方法](#offline-methods)
- [安全問題](#security-questions)。

這些方法可以搭配使用，以更高程度確保使用者確實是本人。無論如何，你都必須確保使用者永遠有辦法復原帳號，即使這需要聯絡客服團隊並向工作人員證明身分。

### 一般安全作法

對重設用的識別資訊（權杖、代碼、PIN 等）採用良好的安全作法至關重要。有些重點不適用於[離線方法](#offline-methods)，例如有效期限的限制。所有權杖與代碼都應該：

- 使用[密碼學安全的亂數產生器](Cryptographic_Storage_Cheat_Sheet.md#secure-random-number-generation)產生。
    - 也可以使用 JSON Web Token（JWT）來取代隨機權杖，不過這可能引入額外的弱點，例如 [JSON Web Token Cheat Sheet](JSON_Web_Token_Cheat_Sheet.md) 中所討論的那些。
- 長度足以抵禦暴力破解攻擊。
- 在資料庫中與個別使用者連結。
- 使用後即失效。
- 以安全的方式儲存，如 [Password Storage Cheat Sheet](Password_Storage_Cheat_Sheet.md) 所述。

### URL 權杖

URL 權杖是放在 URL 的查詢字串中傳遞，通常透過電子郵件寄給使用者。流程的基本概述如下：

1. 為使用者產生權杖，並附加在 URL 查詢字串中。
2. 透過電子郵件將此權杖寄給使用者。
   - 建立重設用 URL 時，不要依賴 [Host](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Host) 標頭，以避免 [Host 標頭注入](https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/07-Input_Validation_Testing/17-Testing_for_Host_Header_Injection)攻擊。URL 應該寫死在程式中，或與受信任網域清單比對驗證。請參閱 [Input Validation: Host and Forwarded Headers](Input_Validation_Cheat_Sheet.md#host-and-forwarded-headers)。
   - 確保 URL 使用 HTTPS。
3. 使用者收到電子郵件，並瀏覽附帶權杖的 URL。
   - 確保重設密碼頁面加上值為 `no-referrer` 的 [Referrer Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Referrer-Policy) 標籤，以避免[referrer 外洩](https://portswigger.net/kb/issues/00500400_cross-domain-referer-leakage)。
   - 實作適當的保護，例如速率限制，以防止使用者暴力破解 URL 中的權杖。
4. 如有需要，執行任何額外的驗證步驟，例如要求使用者回答[安全問題](#security-questions)。
5. 讓使用者建立新密碼並確認。確保套用與應用程式其他地方相同的密碼政策。

*注意：*URL 權杖可以採用與 [PIN](#pins) 相同的行為，也就是透過權杖建立受限的工作階段。應依據開發人員的需求與專業能力來決定。

### PIN

PIN 是透過旁路通道（例如簡訊）傳送給使用者的數字（6 到 12 位數）。

1. 產生 PIN。
2. 透過簡訊或其他機制傳送給使用者。
   - 以空格將 PIN 分段，可讓使用者更容易閱讀與輸入。
3. 使用者接著在密碼重設頁面輸入 PIN 與其使用者名稱。
4. 根據該 PIN 建立受限的工作階段，只允許使用者重設密碼。
5. 讓使用者建立新密碼並確認。確保套用與應用程式其他地方相同的密碼政策。

### 離線方法

離線方法與其他方法的差異在於，使用者重設密碼時不需要向後端請求特殊的識別資訊（例如權杖或 PIN）。不過，後端仍須進行驗證，以確保該請求是合法的。離線方法會在註冊時，或使用者想要設定時，提供某個識別資訊。

這些識別資訊應該離線並以安全的方式儲存（*例如*密碼管理器），後端也應妥善遵循[一般安全作法](#general-security-practices)。有些實作建立在[硬體 OTP 權杖](Multifactor_Authentication_Cheat_Sheet.md#hardware-otp-tokens)、[憑證](Multifactor_Authentication_Cheat_Sheet.md#certificates)，或其他可用於企業內部的實作上。這些不在本 cheat sheet 的範圍內。

如果帳號已啟用 MFA，而你要找的是 MFA 復原方式，可以在對應的 [Multifactor Authentication cheat sheet](Multifactor_Authentication_Cheat_Sheet.md#resetting-mfa) 中找到不同的方法。

### 安全問題

安全問題不應被當作重設密碼的唯一機制，因為其答案往往容易被攻擊者猜到或取得。不過，與本 cheat sheet 討論的其他方法搭配時，它們可以提供額外一層安全性。如果使用，請確保依 [Security Questions cheat sheet](Choosing_and_Using_Security_Questions_Cheat_Sheet.md) 所述選擇安全的問題。

## 帳號鎖定

不應因為忘記密碼攻擊而鎖定帳號，因為這可能被用來阻止已知使用者名稱的使用者存取。有關帳號鎖定的更多細節，請參閱 [Authentication Cheat Sheet](Authentication_Cheat_Sheet.md)。

## 參考資料

- [NIST SP 800-63B-4: Account Recovery](https://pages.nist.gov/800-63-4/sp800-63b/events/#recovery)
- [OWASP Application Security Verification Standard (ASVS): V6.4 Authentication Factor Lifecycle and Recovery](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x15-V6-Authentication.md#v64-authentication-factor-lifecycle-and-recovery)
