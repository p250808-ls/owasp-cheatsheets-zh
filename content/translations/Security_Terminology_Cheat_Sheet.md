# 資安術語 Cheat Sheet

## 簡介

本 Cheat Sheet 針對常被混淆（即使是資深開發者也一樣）的資安術語，提供清楚的定義與區別。理解這些術語，對於正確實作安全控制、遵循 [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) 等標準至關重要。

## 目錄

- [資料處理：編碼、跳脫、清理與序列化](#data-handling-encoding-escaping-sanitization-and-serialization)
- [密碼學：加密、雜湊與簽章](#cryptography-encryption-hashing-and-signatures)
- [身分：驗證與授權](#identity-authentication-and-authorization)
- [聯合身分術語](#federated-identity-terms)
- [參考資料](#references)

## 資料處理：編碼、跳脫、清理與序列化

這些術語與資料如何為了傳輸、儲存或顯示而被轉換有關。驗證方面的指引請參閱 [Input Validation Cheat Sheet](Input_Validation_Cheat_Sheet.md)。

### 編碼（Encoding）

**定義：** 使用公開的規則，把資料轉換成另一種格式，使其能被不同的系統安全地使用。

- **目的：** 為特定的傳輸、儲存或輸出情境表示資料。
- **可逆性：** 永遠可逆。
- **範例：** Base64、URL Encoding、HTML Entity Encoding。
- **資安情境：** Base64 不提供機密性。符合情境的[輸出編碼是一種 XSS 防禦](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/XSS#output_encoding)；若使用了與目的地情境不符的編碼，仍可能留下注入漏洞。

### 跳脫（Escaping）

**定義：** 以特定剖析器（parser）專用的跳脫序列來表示字元，使它們在特定情境中被當作字面值來解讀。

- **目的：** 確保直譯器把資料當成文字，而非程式碼／指令。
- **範例：** JSON 字串內的 `\"`、HTML 文字中的 `&lt;`。
- **資安情境：** 跳脫規則取決於剖析器與情境。對於 SQL 的值，請使用[參數化查詢](SQL_Injection_Prevention_Cheat_Sheet.md#primary-defenses)，而不是用跳脫過的字串來組建 SQL。

### 清理（Sanitization）

**定義：** 透過移除、取代或修改可能有危險的字元或內容，來清理或過濾輸入的過程。

- **目的：** 依照安全政策，把「髒」輸入變「乾淨」。
- **範例：** 使用持續維護的 HTML 清理器（sanitizer），在使用者撰寫的 HTML 中只允許核准的元素與屬性。
- **資安情境：** 當不受信任的輸入必須以 HTML 呈現時，請使用 [HTML 清理](Cross_Site_Scripting_Prevention_Cheat_Sheet.md#html-sanitization)。只移除 `<script>` 標籤並不足夠；其他元素與屬性也能執行腳本。若該值應該以文字顯示，請使用輸出編碼。

### 序列化（Serialization）

**定義：** 把物件或資料結構轉換成可儲存或傳輸的格式（例如位元組串流），之後再重建回來。

- **目的：** 資料持久化與通訊。
- **資安情境：** 當不受信任的資料被用來重建物件時，就會發生**不安全的反序列化（Insecure Deserialization）**，可能導致遠端程式碼執行（RCE）。

---

## 密碼學：加密、雜湊與簽章

這些術語與保護資料的機密性、完整性與真實性有關。實作指引請參閱 [Key Management Cheat Sheet](Key_Management_Cheat_Sheet.md) 與 [Password Storage Cheat Sheet](Password_Storage_Cheat_Sheet.md)。

### 加密（Encryption）

**定義：** 使用祕密金鑰，把資料（明文，plaintext）轉換成無法讀取的格式（密文，ciphertext）。

- **目的：** **機密性**。只有持有金鑰的授權對象才能讀取資料。
- **可逆性：** 使用正確的金鑰即可還原（解密）。
- **類型：** 對稱式（同一把金鑰）與非對稱式（公鑰／私鑰）。

### 雜湊（Hashing）

**定義：** 使用數學函式，把資料轉換成固定長度的字串（「雜湊」或「摘要」）。

- **目的：** **完整性**。輸入的細微改變會產生完全不同的雜湊。
- **可逆性：** 單向（不可逆）。
- **資安情境：** 用於密碼儲存（搭配鹽值）與驗證檔案完整性。
- **範例：** SHA-256、Argon2、bcrypt。

### 簽章（數位簽章）

**定義：** 使用非對稱式密碼學，提供訊息來源與完整性的證明。

- **目的：** **真實性**與**不可否認性**。證明是誰送出訊息，且訊息未被竄改。
- **機制：** 簽署演算法使用簽署者的私鑰；驗證則使用綁定於該簽署者的受信任公鑰。請遵循該演算法的[訊息處理規則](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.186-5.pdf#page=18)；除非所選演算法與 API 要求，否則不要另外加上預先雜湊（prehash）。
- **範例：** 以非對稱方式簽署的 JWT 與 GPG 簽章。[JWT 也可以使用共用金鑰的訊息鑑別碼或加密](https://www.rfc-editor.org/info/rfc7519/)；JWT 格式並不代表一定是數位簽章。

---

## 身分：驗證與授權

### 驗證（Authentication，AuthN）

**定義：** 驗證使用者是誰的過程。

- **問題：**「你是誰？」
- **因素：** 你知道的東西（密碼）、你擁有的東西（權杖）、你本身的特徵（生物特徵）。

### 授權（Authorization，AuthZ）

**定義：** 驗證使用者有權限做什麼的過程。

- **問題：**「你被允許做這件事嗎？」
- **資安情境：** 發生在驗證成功*之後*。
- **範例：** 角色型存取控制（RBAC）、屬性型存取控制（ABAC）。

---

## 聯合身分術語

使用 OAuth2、SAML 或 OIDC 時，經常會用到以下術語：

| 術語 | 定義 | 情境 |
| :--- | :--- | :--- |
| **Identity Provider (IdP)** | 建立、維護與管理身分資訊，並提供驗證服務的系統。 | Google、Okta、Azure AD |
| **Relying Party (RP)** | 依賴 IdP 來驗證使用者的應用程式或服務。 | 使用「以 Google 登入」的你的網頁應用程式 |
| **Service Provider (SP)** | 在 SAML 中，相當於 Relying Party。 | 使用 SAML 的你的企業應用程式 |
| **Principal** | 被驗證的實體（使用者、服務或裝置）。 | 正在登入的使用者 |

---

## 參考資料

- [RFC 4949：網際網路安全詞彙表（Internet Security Glossary），第 2 版](https://www.rfc-editor.org/info/rfc4949/)
- [OpenID Connect Core 1.0：術語](https://openid.net/specs/openid-connect-core-1_0.html#Terminology)
