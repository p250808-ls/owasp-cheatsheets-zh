# 驗證（Authentication）Cheat Sheet

## 簡介

**驗證（Authentication，AuthN）**是透過判定一個或多個用來支持其宣稱的驗證因子（authenticator，例如密碼、指紋或安全權杖）是否有效，來確認某個個人、實體或網站確實是其所宣稱之身分的過程。

**數位身分（Digital Identity）**是參與線上交易之主體的唯一表示。數位身分在某個數位服務的脈絡中一定是唯一的，但不一定需要能夠追溯到某個特定的現實世界主體。

**身分證明（Identity Proofing）**用來確立某個主體確實是其所宣稱的人。這個概念與 KYC 相關，目的是將數位身分與真實的人綁定。

**工作階段管理（Session Management）**是伺服器維護與其互動之實體狀態的過程。伺服器需要這項機制，才能在整個交易過程中記得如何回應後續的請求。工作階段由伺服器上的工作階段識別碼（session identifier）維護，該識別碼可在傳送與接收請求時於用戶端與伺服器之間來回傳遞。工作階段應該對每位使用者都是唯一的，並且在運算上很難預測。[Session Management Cheat Sheet](Session_Management_Cheat_Sheet.md) 包含這方面最佳實務的進一步指引。

## 驗證一般準則

### 使用者 ID

使用者 ID（User ID）的主要功能，是在系統內唯一識別使用者。理想情況下，使用者 ID 應隨機產生，以避免產生可預測或連續的 ID，這可能構成安全風險，尤其是在使用者 ID 可能被公開或可從外部來源推測的系統中。

### 使用者名稱

使用者名稱（username）是使用者自行選擇、容易記住的識別名稱，用於登入系統或服務時表明身分。如果使用者所選的使用者名稱同時也是其在系統內的唯一識別碼，則使用者 ID 與使用者名稱這兩個詞可能會互換使用。

應允許使用者以其電子郵件地址作為使用者名稱，前提是電子郵件在註冊時已通過驗證。此外，他們也應該能選擇電子郵件地址以外的使用者名稱。關於驗證電子郵件地址的資訊，請參閱 [input validation cheat sheet 的電子郵件討論](Input_Validation_Cheat_Sheet.md#email-address-validation)。

### 驗證解決方案與敏感帳號

- **不要**允許敏感帳號（即可在解決方案內部使用的帳號，例如連到後端／中介層／資料庫的帳號）從任何前端使用者介面登入
- **不要**將內部使用的同一套驗證解決方案（例如 IDP / AD）用於不安全的存取（例如公開存取／DMZ）

### 實作適當的密碼強度控制

使用密碼進行驗證時，一個關鍵的考量是密碼強度。「強」密碼政策使人無論透過手動或自動方式，都很難甚至不可能猜出密碼。強密碼具有以下特徵：

- 密碼長度
    - 應用程式應強制規定密碼的**最小**長度。
        - 如果啟用了 MFA，**短於 8 個字元**的密碼被視為弱密碼（[NIST SP800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html#passwordver)）。
        - 如果未啟用 MFA，**短於 15 個字元**的密碼被視為弱密碼（[NIST SP800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html#passwordver)）。
    - 密碼的**最大**長度應**至少為 64 個字元**，以允許使用通關密語（passphrase）（[NIST SP800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html#passwordlength)）。請注意，某些雜湊演算法的實作可能導致[長密碼阻斷服務](https://www.acunetix.com/vulnerabilities/web/long-password-denial-of-service/)。
    - 較長的通關密語之所以有效，是因為它們提高了攻擊者的字典或字詞表必須涵蓋的猜測次數，而不是因為某個精確的熵值：NIST 指出「估計使用者自選密碼的熵具有挑戰性」，並建議採用長度與封鎖清單（blocklist）檢查（見下文），而不是組成規則或熵的數學計算（[NIST SP800-63B, Strength of Passwords](https://pages.nist.gov/800-63-4/sp800-63b/passwords/#appA)）。熵的估計仰賴對搜尋空間的假設，應視為示意性質，而不是密碼強度的絕對衡量。
    - 攻擊者通常使用利用常見密碼字典與密碼清單的密碼猜測技術，並可能在撞庫攻擊（credential stuffing）中使用先前外洩的憑證。這些行為反映在 [MITRE ATT&CK T1110 – Brute Force](https://attack.mitre.org/techniques/T1110/) 中，包括密碼猜測（Password Guessing）、密碼噴灑（Password Spraying）與撞庫（Credential Stuffing）。依 [NIST SP 800-63B – Passwords](https://pages.nist.gov/800-63-4/sp800-63b/passwords/) 的建議，以封鎖清單篩選密碼，有助於防止使用者選用常用或攻擊者已知的密碼。
- 不要悄悄截斷密碼。[Password Storage Cheat Sheet](Password_Storage_Cheat_Sheet.md#input-limits-of-bcrypt) 提供了如何處理超過最大長度之密碼的進一步指引。
- 允許使用**所有**字元，包括 Unicode 與空白字元。不應有限制可使用字元類型的密碼組成規則。不應要求必須有大寫或小寫字母、數字或特殊字元。
- 在密碼外洩、發現遭入侵時，或驗證因子技術改變時，確保憑證輪替。避免要求定期更換密碼；而應鼓勵使用者選擇強密碼並啟用[多重要素驗證（MFA）Cheat Sheet](Multifactor_Authentication_Cheat_Sheet.md)。依據 NIST 指南，驗證者不應強制要求任意（例如定期）變更密碼。
- 加入密碼強度計，協助使用者建立更複雜的密碼
    - 可使用 [zxcvbn-ts 函式庫](https://github.com/zxcvbn-ts/zxcvbn)達成此目的。
    - zxcvbn 的其他語言實作[列在這裡](https://github.com/dropbox/zxcvbn?tab=readme-ov-file)；不過使用前請檢查各範例的年代與成熟度。
- 封鎖常見及先前外洩過的密碼
    - [Pwned Passwords](https://haveibeenpwned.com/Passwords) 是一項可用來檢查密碼是否在先前外洩事件中出現過的服務。API 的詳細資訊[在這裡](https://haveibeenpwned.com/API/v3#PwnedPasswords)。
    - 或者，你可以[使用此機制](https://github.com/HaveIBeenPwned/PwnedPasswordsDownloader?tab=readme-ov-file#what-is-haveibeenpwned-downloader)下載 [Pwned Passwords](https://haveibeenpwned.com/Passwords) 資料庫，自行代管。
    - 另有其他熱門密碼清單，但無法保證其更新程度：
        - Daniel Miessler 的 SecLists 所代管的[各種密碼清單](https://github.com/danielmiessler/SecLists/tree/master/Passwords)。

#### 更詳細的資訊請參閱

- [ASVS v5.0 Password Security Requirements](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x15-V6-Authentication.md#v62-password-security)
- [Passwords Evolved: Authentication Guidance for the Modern Era](https://www.troyhunt.com/passwords-evolved-authentication-guidance-for-the-modern-era/)

### 實作安全的密碼復原機制

應用程式通常會有一種機制，讓使用者在忘記密碼時能夠取得其帳號的存取權。關於此功能的詳細資訊，請參閱 [Forgot Password Cheat Sheet](Forgot_Password_Cheat_Sheet.md)。

### 以安全的方式儲存密碼

應用程式使用正確的密碼學技術儲存密碼至關重要。關於此功能的詳細資訊，請參閱 [Password Storage Cheat Sheet](Password_Storage_Cheat_Sheet.md)。

### 使用安全的函式比對密碼雜湊

在可能的情況下，應使用語言或框架提供的安全密碼比對函式，將使用者提供的密碼與儲存的密碼雜湊比對，例如 PHP 中的 [password_verify()](https://www.php.net/manual/en/function.password-verify.php) 函式。如果無法這麼做，請確保比對函式：

- 具有最大輸入長度，以防範使用極長輸入的阻斷服務攻擊。
- 明確設定兩個變數的型別，以防範型別混淆（type confusion）攻擊，例如 PHP 中的 Magic Hashes。
- 以固定時間（constant time）回傳，以防範計時攻擊（timing attack）。

### 變更密碼功能

開發變更密碼功能時，請確保具備：

- 使用者以有效的工作階段完成驗證。
- 驗證目前的密碼。這是為了確保是合法使用者在變更密碼。請考慮這個濫用案例：使用者在公用電腦上登入後忘記登出。另一個人就可以使用該有效工作階段。如果我們不驗證目前的密碼，這個人就可能變更密碼。

### 僅透過 TLS 或其他強健的傳輸方式傳送密碼

請參閱：[Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)

登入頁面及登入後所有後續的已驗證頁面，都必須只透過 TLS 或其他強健的傳輸方式存取。登入頁面未使用 TLS 或其他強健的傳輸方式，會讓攻擊者得以修改登入表單的 action，使使用者的憑證被送到任意位置。登入後的已驗證頁面未使用 TLS 或其他強健的傳輸方式，則會讓攻擊者能看到未加密的工作階段 ID，並入侵使用者的已驗證工作階段。

### 敏感功能要求重新驗證

為了減輕 CSRF 與工作階段劫持，在更新使用者密碼或電子郵件地址等敏感帳號資訊之前，或在將購買的商品寄送到新地址等敏感交易之前，要求提供帳號目前的憑證很重要。缺少這項對策，攻擊者可能透過 CSRF 或 XSS 攻擊執行敏感交易，而不需要知道使用者目前的憑證。此外，攻擊者也可能暫時取得對使用者瀏覽器的實體存取，或竊取其工作階段 ID 來接管使用者的工作階段。

### 風險事件後重新驗證

**概述：**
當帳號經歷帳號復原、密碼重設或可疑行為模式等高風險活動時，重新驗證至關重要。本節概述何時以及如何觸發重新驗證，以保護使用者並防止未經授權的存取。更多細節請參閱[敏感功能要求重新驗證](#require-re-authentication-for-sensitive-features)一節。

#### 何時觸發重新驗證

- **可疑的帳號活動**
  出現異常的登入模式、IP 位址變更或裝置註冊時
- **帳號復原**
  使用者重設密碼或變更敏感的帳號詳細資料之後
- **關鍵動作**
  針對變更付款資訊或新增新的信任裝置等高風險動作

#### 重新驗證機制

- **自適應驗證（Adaptive Authentication）**
  使用依使用者行為與情境調整的風險型驗證模型
- **多重要素驗證（MFA）**
  對敏感動作或事件要求額外一層驗證
- **已綁定的驗證因子（Bound Authenticators）**
  要求已綁定到帳號的驗證因子，例如目前的密碼或通行金鑰（passkey）。不要以安全問題替代，[ASVS 6.4.2](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x15-V6-Authentication.md#v64-authentication-factor-lifecycle-and-recovery) 已將其排除。

#### 實作建議

- **將使用者的不便降到最低**
  確保重新驗證不會不必要地干擾使用者體驗
- **依情境做決定**
  依情境（例如地理位置、裝置類型、先前的模式）決定是否重新驗證
- **安全的工作階段管理**
  重新驗證後使工作階段失效並輪替權杖——請參閱 [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)

### 考慮使用強健的交易驗證

某些應用程式應使用第二個因素來檢查使用者是否可以執行敏感操作。更多資訊請參閱 [Transaction Authorization Cheat Sheet](Transaction_Authorization_Cheat_Sheet.md)。

#### TLS 用戶端驗證

TLS 用戶端驗證（TLS Client Authentication），也稱為雙向 TLS 驗證，是由瀏覽器與伺服器在 TLS 握手過程中，各自傳送自己的 TLS 憑證。就像你可以利用憑證並詢問一個可驗證為有效的憑證授權單位（CA）該憑證是否有效，來驗證伺服器的真實性一樣，伺服器也可以透過接收來自用戶端的憑證，並對照第三方 CA 或自己的 CA 驗證，來驗證使用者。要做到這一點，伺服器必須為使用者提供專為其產生的憑證，並為主體（subject）指派值，使這些值可用來判斷該憑證應驗證哪位使用者。使用者將憑證安裝在瀏覽器上，之後就用它來存取該網站。

此做法適用於以下情況：

- 使用者只能從單一電腦／瀏覽器存取網站是可以接受的（甚至是較佳的）。
- 使用者不會輕易被在瀏覽器上安裝 TLS 憑證的過程嚇到，或者會有人（可能是 IT 支援人員）代替使用者做這件事。
- 網站需要額外一道安全措施。
- 網站是公司或組織的內部網路（intranet）時，也很適合使用。

一般而言，對於會有一般使用者的廣泛公開網站，不適合使用這種方法。例如，為 Facebook 這類網站實作它並不明智。雖然這項技術可以讓使用者不必輸入密碼（進而防止一般的鍵盤記錄程式竊取密碼），但仍然被認為最好考慮同時結合密碼與 TLS 用戶端驗證。

此外，如果用戶端位於執行 SSL/TLS 解密的企業代理伺服器之後，除非該網站在代理伺服器上被允許，否則這會破壞憑證驗證。

更多資訊請參閱：[Client-authenticated TLS handshake](https://en.wikipedia.org/wiki/Transport_Layer_Security#Client-authenticated_TLS_handshake)

### 驗證與錯誤訊息

驗證功能中實作不當的錯誤訊息，可能被用來列舉使用者 ID 與密碼。應用程式應以通用的方式回應（包括 HTTP 與 HTML）。

#### 驗證回應

使用任何驗證機制（登入、密碼重設或密碼復原）時，無論下列何種情況，應用程式都必須回應通用的錯誤訊息：

- 使用者 ID 或密碼不正確。
- 帳號不存在。
- 帳號被鎖定或停用。

也應考慮帳號註冊功能，對於使用者已存在的情況，可套用同樣的通用錯誤訊息做法。

目標是防止產生[差異因子（discrepancy factor）](https://cwe.mitre.org/data/definitions/204.html)，避免攻擊者對應用程式發動使用者列舉。

值得注意的是，業務邏輯本身也可能帶來與處理時間有關的差異因子。確實，依實作而定，不同情況（成功 vs 失敗）的處理時間可能有顯著差異，讓攻擊者得以發動[基於時間的攻擊](https://en.wikipedia.org/wiki/Timing_attack)（例如相差數秒）。

登入功能的虛擬碼範例：

- 第一種實作，使用「快速離開（quick exit）」做法

```text
IF USER_EXISTS(username) THEN
    password_hash=HASH(password)
    IS_VALID=LOOKUP_CREDENTIALS_IN_STORE(username, password_hash)
    IF NOT IS_VALID THEN
        RETURN Error("Invalid Username or Password!")
    ENDIF
ELSE
   RETURN Error("Invalid Username or Password!")
ENDIF
```

可以清楚看出，如果使用者不存在，應用程式會直接擲出錯誤。否則，當使用者存在但密碼不對時，很明顯應用程式在出錯之前會有更多處理。結果，同一個錯誤的回應時間會不同，讓攻擊者能夠區分使用者名稱錯誤與密碼錯誤。

- 第二種實作，不依賴「快速離開」做法：

```text
password_hash=HASH(password)
IS_VALID=LOOKUP_CREDENTIALS_IN_STORE(username, password_hash)
IF NOT IS_VALID THEN
   RETURN Error("Invalid Username or Password!")
ENDIF
```

無論使用者或密碼為何，這段程式碼都會經過相同的流程，使應用程式能在大致相同的回應時間內回傳。

對使用者回傳通用錯誤訊息的問題，是使用者體驗（UX）的問題。合法使用者可能對通用訊息感到困惑，使他們難以使用應用程式，甚至在數次重試後因為覺得太複雜而離開應用程式。是否回傳*通用錯誤訊息*，可依應用程式及其資料的重要性來決定。例如，對於關鍵的應用程式，團隊可以決定在失敗情境下，一律將使用者導向支援頁面，並回傳*通用錯誤訊息*。

就使用者列舉本身而言，防範[暴力破解攻擊](#protect-against-automated-attacks)也同樣有效，因為這能防止攻擊者大規模進行列舉。對於因必須維持*使用者體驗*而無法回傳*通用錯誤訊息*的功能，可使用 [CAPTCHA](https://en.wikipedia.org/wiki/CAPTCHA)。

##### 不正確與正確的回應範例

###### 登入

不正確的回應範例：

- 「使用者 foo 登入：密碼無效。」
- 「登入失敗，使用者 ID 無效。」
- 「登入失敗；帳號已停用。」
- 「登入失敗；此使用者未啟用。」

正確的回應範例：

- 「登入失敗；使用者 ID 或密碼無效。」

###### 密碼復原

不正確的回應範例：

- 「我們剛剛寄了一個密碼重設連結給你。」
- 「此電子郵件地址不存在於我們的資料庫中。」

正確的回應範例：

- 「如果該電子郵件地址存在於我們的資料庫中，我們會寄一封重設密碼的電子郵件給你。」

###### 帳號建立

不正確的回應範例：

- 「此使用者 ID 已被使用。」
- 「歡迎！你已成功註冊。」

正確的回應範例：

- 「啟用帳號的連結已寄到所提供的電子郵件地址。」

##### 錯誤碼與 URL

應用程式可能依驗證嘗試的回應，回傳不同的 [HTTP 錯誤碼](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status)。它可能對成功的結果回應 200，對失敗的結果回應 403。即使向使用者顯示的是通用錯誤頁面，HTTP 回應碼仍可能不同，進而洩漏帳號是否有效的資訊。

錯誤揭露（error disclosure）也可能成為差異因子，關於應用程式中各種錯誤的全域處理，請參閱 [error handling cheat sheet](Error_Handling_Cheat_Sheet.md)。

### 防範自動化攻擊

攻擊者可以使用多種不同類型的自動化攻擊來嘗試入侵使用者帳號。下面列出最常見的類型：

| 攻擊類型         | 說明                                                                                      |
|---------------------|--------------------------------------------------------------------------------------------------|
| 暴力破解（Brute Force）         | 以字典或其他來源的多個密碼，對單一帳號進行測試。           |
| 撞庫（Credential Stuffing） | 測試從另一個網站外洩事件取得的使用者名稱／密碼配對。                        |
| 密碼噴灑（Password Spraying）   | 以單一弱密碼，對大量不同的帳號進行測試。                     |

可實作不同的保護機制來防範這些攻擊。在許多情況下，這些防禦本身無法提供完整的保護，但當以縱深防禦的方式實作多項防禦時，可以達到合理的保護程度。

以下各節主要著重於防止暴力破解攻擊，不過這些控制措施對其他類型的攻擊也可能有效。關於防禦撞庫與密碼噴灑的進一步指引，請參閱 [Credential Stuffing Cheat Sheet](Credential_Stuffing_Prevention_Cheat_Sheet.md)。

#### 多重要素驗證

多重要素驗證（MFA）是迄今為止防禦大多數與密碼相關攻擊（包括暴力破解攻擊）的最佳方式，Microsoft 的分析顯示它本可阻止 [99.9% 的帳號遭入侵事件](https://techcommunity.microsoft.com/t5/Azure-Active-Directory-Identity/Your-Pa-word-doesn-t-matter/ba-p/731984)。因此，應盡可能實作；不過，視應用程式的對象而定，強制使用 MFA 可能不切實際或不可行。

[Multifactor Authentication Cheat Sheet](Multifactor_Authentication_Cheat_Sheet.md) 包含實作 MFA 的進一步指引。

#### 登入節流

登入節流（Login Throttling）是一種安全機制，用來防止攻擊者透過一般互動方式對密碼進行過多次猜測，包含下列控制：

- 最大嘗試次數。

##### 帳號鎖定

對這些攻擊最常見的保護措施是實作帳號鎖定，在一定次數的登入失敗後，一段時間內不允許再有任何登入嘗試。

登入失敗的計數器應與帳號本身而非來源 IP 位址關聯，以防止攻擊者從大量不同的 IP 位址發動登入嘗試。實作帳號鎖定政策時，為了在安全性與可用性之間取得平衡，應考量許多不同因素：

- 帳號被鎖定前的失敗嘗試次數（鎖定門檻）。
- 這些嘗試必須發生的時間範圍（觀察窗口）。
- 帳號被鎖定多久（鎖定時長）。

有些應用程式不採用固定的鎖定時長（例如十分鐘），而是使用指數式鎖定，鎖定時長從非常短的時間（例如一秒）開始，每次登入失敗後加倍。

- 每次帳號鎖定後的延遲時間（最多 2–3 次，之後永久鎖定帳號）。

設計帳號鎖定系統時，必須小心防止它被用來鎖定其他使用者的帳號而造成阻斷服務。一種做法是，即使帳號被鎖定，也允許使用忘記密碼功能來登入。

#### CAPTCHA

使用有效的 CAPTCHA 有助於防止針對帳號的自動化登入嘗試。然而，許多 CAPTCHA 實作存在弱點，可被自動化技術破解，或可外包給能解開它們的服務。因此，應將使用 CAPTCHA 視為一種縱深防禦控制，使暴力破解攻擊更耗時、更昂貴，而不是預防措施。

只在少數幾次登入失敗後才要求解 CAPTCHA，而不是從第一次登入就要求，對使用者可能更友善。

#### 安全問題與記憶字詞

不要使用安全問題進行驗證或重新驗證；[ASVS 6.4.2](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x15-V6-Authentication.md#v64-authentication-factor-lifecycle-and-recovery) 排除了知識型驗證。驗證密碼或記憶字詞時，依 [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html#passwordver) 的要求，請索取並驗證完整的機密，而不是其中選定的字元。關於僅限於舊有系統的指引，請參閱 [Choosing and Using Security Questions Cheat Sheet](Choosing_and_Using_Security_Questions_Cheat_Sheet.md)。

## 記錄與監控

啟用驗證功能的記錄與監控，以即時偵測攻擊／失敗

- 確保所有失敗都被記錄並審查
- 確保所有密碼失敗都被記錄並審查
- 確保所有帳號鎖定都被記錄並審查

## 使用不需要密碼的驗證協定

雖然透過使用者名稱、密碼與多重要素驗證的組合來驗證通常被認為是安全的，但在某些使用案例中，它並不被視為最佳選項，甚至不安全。例如第三方應用程式想從行動裝置、其他網站、桌面或其他情況連線到網頁應用程式。此時，允許第三方應用程式儲存使用者名稱／密碼組合並不安全，因為這會將攻擊面延伸到你無法控制的他們手中。針對這類及其他使用案例，有數種驗證協定可以保護你，避免將使用者的資料暴露給攻擊者。

### OAuth 2.0 與 2.1

OAuth 是用於 API 委派存取的**授權（authorization）**框架。另請參閱：[OAuth 2.0 Cheat Sheet](OAuth2_Cheat_Sheet.md)。

> **注意：** OAuth 2.1 是 IETF 工作小組正在進行中的草案，整合了 OAuth 2.0 與被廣泛採用的最佳實務，旨在取代 RFC 6749/6750；本 Cheat Sheet 中的指引同時適用於 OAuth 2.0 與 OAuth 2.1。由於 Internet-Draft 會持續修訂版本，請使用[不含版本號的 OAuth 2.1 Datatracker 頁面](https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/)取得目前的草案。另請參閱 [oauth.net/2.1](https://oauth.net/2.1/)。

### OpenID Connect（OIDC）

**OpenID Connect 1.0（OIDC）**是**建立在 OAuth 之上**的身分層。它定義了用戶端（**依賴方，relying party**）如何使用 **ID Token**（已簽署的 JWT）驗證**終端使用者**的身分，以及如何以可互通的方式取得使用者宣告（claim）。**驗證／SSO** 請使用 **OIDC**；對 API 的**授權**請使用 **OAuth**。

#### OIDC 實作指引

- 在依賴方**驗證 ID Token**：簽發者（`iss`）、受眾（`aud`）、簽章（依提供者的 JWK）、到期時間（`exp`）。
- 優先使用**維護良好的函式庫／SDK**，以及提供者的探索（discovery）／JWKS 端點。
- 當需要 ID Token 以外的額外宣告時，使用 **UserInfo** 端點。

> **避免混淆：** **OpenID 2.0（「OpenID」）**是一種獨立的舊有驗證協定，已被 **OpenID Connect 取代**，並被視為已過時。新系統不應實作 OpenID 2.0。參考資料：[OpenID Foundation — obsolete OpenID 2.0 libraries](https://openid.net/developers/libraries-for-obsolete-specifications/)、[OpenID 2.0 → OIDC migration](https://openid.net/specs/openid-connect-migration-1_0.html)

#### 安全的聯邦帳號連結

將 OIDC 身分連結到既有的應用程式帳號時：

- 使用 `iss`（簽發者）與 `sub`（主體）的組合來識別聯邦身分，而不是單獨使用 `sub`。請參閱 [OIDC claim stability and uniqueness](https://openid.net/specs/openid-connect-core-1_0.html#ClaimStability)。
- 不要僅因為 `email`、`preferred_username` 或其他個人資料屬性相符，就自動連結帳號。如 [OIDC Core Section 5.7](https://openid.net/specs/openid-connect-core-1_0.html#ClaimStability) 所述，這些宣告並不保證唯一或穩定。
- 在新增或移除已連結的身分之前，要求以既有的應用程式帳號進行已驗證的工作階段，如 [NIST SP 800-63C-4, Section 3.8.1](https://pages.nist.gov/800-63-4/sp800-63c/Federation/) 所述。在變更帳號連結之前，請套用[敏感功能要求重新驗證](#require-re-authentication-for-sensitive-features)中的指引。
- 在儲存連結之前，驗證要新增的身分，並[驗證所得到的 ID Token](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation)。使用 [OAuth 2.0 Cheat Sheet](OAuth2_Cheat_Sheet.md) 中所述的保護措施，將驗證回應與使用者的連結工作階段綁定。
- 解除連結之後，不允許再透過已移除的身分存取該應用程式帳號。請參閱 [NIST SP 800-63C-4, Section 3.8.1](https://pages.nist.gov/800-63-4/sp800-63c/Federation/)。
- 當新增身分，或在未終止應用程式帳號的情況下移除身分時，通知使用者，如 [NIST SP 800-63C-4, Section 3.8](https://pages.nist.gov/800-63-4/sp800-63c/Federation/) 所述。

### SAML

安全性斷言標記語言（Security Assertion Markup Language，SAML）常被視為與 OpenId 互相競爭。最推薦的版本是 2.0，因為它功能非常完整，並提供強大的安全性。與 OpenId 一樣，SAML 使用身分提供者（identity provider），但與 OpenId 不同的是，它以 XML 為基礎，並提供更大的彈性。SAML 基於傳送 XML 資料的瀏覽器重新導向。此外，SAML 不僅可由服務提供者（service provider）發起；也可以由身分提供者發起。這讓使用者能在不同的入口網站之間瀏覽，同時仍保持已驗證狀態，而不必做任何事，使整個過程變得透明。

雖然 OpenId 已占據大部分消費者市場，但企業應用程式往往選擇 SAML，因為被視為企業級的 OpenId 身分提供者很少（意指它們驗證使用者身分的方式，不具備企業身分所需的高標準）。更常見的情況是在內部網路網站中使用 SAML，有時甚至使用內部網路中的伺服器作為身分提供者。

在過去幾年中，SAP ERP 與 SharePoint（SharePoint 透過使用 Active Directory Federation Services 2.0）等應用程式，已決定採用 SAML 2.0 驗證，作為網頁服務與網頁應用程式需要企業聯邦（federation）時，單一登入實作的常用首選方法。

**另請參閱：[SAML Security Cheat Sheet](SAML_Security_Cheat_Sheet.md)**

### FIDO

Fast Identity Online（FIDO）聯盟制定了兩種協定來促進線上驗證：通用驗證框架（Universal Authentication Framework，UAF）協定與通用第二因素（Universal Second Factor，U2F）協定。UAF 著重於無密碼驗證，而 U2F 則允許在既有的密碼式驗證上新增第二因素。這兩種協定都以公開金鑰密碼學的挑戰-回應模型為基礎。

UAF 利用裝置上現有的安全技術進行驗證，包括指紋感測器、相機（臉部生物辨識）、麥克風（聲音生物辨識）、可信任執行環境（Trusted Execution Environments，TEE）、安全元件（Secure Elements，SE）等。該協定旨在將這些裝置能力接入一個通用的驗證框架。UAF 同時適用於原生應用程式與網頁應用程式。

U2F 使用硬體權杖（通常是 USB）來增強密碼式驗證，該權杖儲存密碼學驗證金鑰並使用它們進行簽署。使用者可以將同一個權杖作為多個應用程式的第二因素。U2F 適用於網頁應用程式。它透過使用網站的 URL 來查找儲存的驗證金鑰，提供**防範網路釣魚的保護**。僅限 U2F 的權杖依賴 P-256。請規劃[替換註冊](Multifactor_Authentication_Cheat_Sheet.md#universal-second-factor)。

**FIDO2**：[FIDO2 結合了 WebAuthn 與用戶端對驗證器協定（Client-to-Authenticator Protocols，CTAP）](https://fidoalliance.org/specifications/)。U2F 現在稱為 CTAP1；UAF 則是獨立的協定。WebAuthn 憑證是現代**通行金鑰（Passkeys）**技術的基礎。通行金鑰讓使用者能透過本機使用者驗證（例如生物辨識或裝置 PIN）安全地登入，且通常能在裝置之間同步憑證。

#### 硬體支援的金鑰儲存

對許多驗證因子（包括常見的平台通行金鑰）而言，私密金鑰是由作業系統的安全金鑰管理員產生並儲存。視平台與驗證因子而定，金鑰可能受到硬體支援元件的保護，例如 Windows 上的可信任平台模組（TPM）、Apple 裝置上的 Secure Enclave，或 Android 上的 Android Keystore/StrongBox，也可能由其他軟體式機制保護。

在典型的實作中，私密金鑰設計上為不可匯出，並與驗證器綁定，由平台安全模組使用此金鑰對伺服器挑戰進行簽署。然而，某些驗證因子支援可能涉及匯出或伺服器端儲存的憑證同步或備份，而且並非所有實作都有硬體支援。除非已驗證（例如透過驗證器屬性或證明，attestation），否則依賴方不應假設金鑰有硬體支援且不可匯出。

## 密碼管理員

密碼管理員是自動管理大量不同憑證的程式、瀏覽器外掛程式或網頁服務。大多數密碼管理員具備讓使用者能輕鬆在網站上使用它們的功能，方式為：
(a) 將密碼貼到登入表單中
-- 或 --
(b) 模擬使用者輸入密碼。

網頁應用程式不應不必要地增加密碼管理員的工作難度，請遵循下列建議：

- 使用標準 HTML 表單輸入使用者名稱與密碼，並搭配適當的 `type` 屬性。
- 避免使用基於外掛程式的登入頁面（例如 Flash 或 Silverlight）。
- 如[實作適當的密碼強度控制一節](#implement-proper-password-strength-controls)所述，實作合理的最大密碼長度，至少 64 個字元。
- 允許在密碼中使用任何可列印字元。
- 允許使用者貼上到使用者名稱、密碼與 MFA 欄位。
- 允許使用者以單一次按下 `Tab` 鍵，在使用者名稱與密碼欄位之間切換。

## 變更使用者註冊的電子郵件地址

使用者的電子郵件地址經常變更。建議以下列流程在系統中處理這類情況：

*注意：搭配[多重要素驗證](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html)時，此流程較不嚴格，因為身分證明比單純依賴密碼更強。*

### 使用者已啟用[多重要素驗證](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html)時的建議流程

1. 確認使用者的驗證 cookie／權杖是否有效。如果無效，顯示登入畫面。
2. 向使用者說明變更註冊電子郵件地址的流程。
3. 請使用者提交擬使用的新電子郵件地址，並確保它符合系統規則。
4. 要求使用[多重要素驗證](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html)來驗證身分。
5. 將擬使用的新電子郵件地址儲存為待處理的變更。
6. 建立並儲存**兩個**有時效的一次性隨機值（nonce），分別用於 (a) 通知系統管理員，以及 (b) 使用者確認。
7. 寄出兩封包含這些 nonce 之連結的電子郵件：

    - 寄到目前地址的**僅通知電子郵件**，提醒使用者即將發生的變更，並提供一個用來回報非預期活動的連結。

    - 寄到擬使用的新地址的**需要確認的電子郵件**，指示使用者確認變更，並提供一個用於非預期情況的連結。

8. 依情況處理來自這些連結的回應。

### 使用者未啟用多重要素驗證時的建議流程

1. 確認使用者的驗證 cookie／權杖是否有效。如果無效，顯示登入畫面。
2. 向使用者說明變更註冊電子郵件地址的流程。
3. 請使用者提交擬使用的新電子郵件地址，並確保它符合系統規則。
4. 要求使用者目前的密碼以驗證身分。
5. 將擬使用的新電子郵件地址儲存為待處理的變更。
6. 建立並儲存三個有時效的 nonce，分別用於通知系統管理員、使用者確認，以及一個依賴密碼的額外步驟。
7. 寄出兩封包含這些 nonce 之連結的電子郵件：

    - 寄到目前地址的**需要確認的電子郵件**，指示使用者確認變更，並提供一個用於非預期情況的連結。

    - 寄到擬使用的新地址的**另一封需要確認的電子郵件**，指示使用者確認變更，並提供一個用於非預期情況的連結。

8. 依情況處理來自這些連結的回應。

### 關於上述流程的備註

- 值得注意的是，Google 對僅以密碼保護的帳號採用不同的做法——[目前的電子郵件地址會收到一封僅通知的電子郵件](https://support.google.com/accounts/answer/55393?hl=en)。這種方法有風險，需要使用者保持警覺。

- 定期的社交工程訓練至關重要。系統管理員與服務台人員應接受訓練，遵循規定的流程，並辨識與應對社交工程攻擊。請參閱 [CISA 的「Avoiding Social Engineering and Phishing Attacks」](https://www.cisa.gov/news-events/news/avoiding-social-engineering-and-phishing-attacks)取得指引。

## 自適應或風險型驗證

較進階的應用程式有一項功能，就是能依各種環境與情境屬性（包括但不限於所要求存取之資料的敏感度、一天中的時間、使用者位置、IP 位址或裝置指紋），要求不同的驗證階段。

例如，應用程式可能要求從特定裝置首次登入時使用 MFA，但從該裝置後續的登入則不需要。或者，單一登入解決方案可能驗證使用者並允許其保持登入一天，但如果他們試圖存取個人資料頁面，則要求重新驗證。

請將裝置指紋、IP 位址與記住裝置的 cookie 當作風險訊號，而不是驗證的替代品。[NIST 工作階段指引](https://pages.nist.gov/800-63-4/sp800-63b/session/)區分了已驗證的工作階段機密，與用於監控的裝置及瀏覽器特徵。在暴露私人帳號資料之前，要求進行驗證或有效的已驗證工作階段。例如，銀行應用程式可能允許在已驗證的工作階段內檢視餘額，而對交易明細或資金移動要求更強或更新鮮的驗證。

實作這類機制時應考慮的問題包括：

- 所訂定的政策是否符合任何公司政策，尤其是任何法規政策？
- 我們會在工作階段開始時監控哪些使用者或裝置屬性（IP、地理位置、裝置指紋、時間、行為生物辨識等）？
- 其中哪些訊號需要在使用中的工作階段期間更新，頻率為何？
- 我們如何確保每個訊號的準確性，並處理缺漏或低信心度的資料？
- 什麼評分模型（權重、門檻、機器學習、規則式、混合式）會將原始訊號轉換成風險等級？
- 該模型會在哪裡執行（邊緣、API 閘道、中央服務），而我們的延遲預算是多少？
- 每個風險等級對應什麼動作（允許、CAPTCHA、升級 MFA、封鎖、撤銷工作階段）？
- 每個動作會附帶哪些面向使用者的訊息與錯誤碼？
- 我們會在哪些確切的程式碼或平台層呼叫風險引擎（登入控制器、中介軟體、API 閘道、服務網格）？
- 我們如何在網頁、行動與 API 用戶端之間一致地傳遞決策？
- 當工作階段中途的風險檢查升級時，我們如何變更、延長或撤銷權杖／cookie？
- 我們如何在多個並行的裝置或瀏覽器分頁之間同步狀態？
- 對於可能可疑的活動，會有哪些監控與警示機制，包括如何通知使用者。

## 參考資料

- [NIST SP 800-63B-4: Password Verifiers](https://pages.nist.gov/800-63-4/sp800-63b.html#passwordver)
- [OWASP Application Security Verification Standard (ASVS): V6 Authentication](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x15-V6-Authentication.md#v6-authentication)
- [OpenID Connect Core 1.0: ID Token Validation](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation)
