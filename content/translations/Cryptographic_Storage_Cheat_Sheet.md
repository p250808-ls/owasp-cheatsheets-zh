# 密碼學儲存 Cheat Sheet

## 簡介

本文提供一個簡單的模型，可在實作保護靜態資料（data at rest）的解決方案時遵循。

密碼不應使用可逆的加密方式儲存，而應改用安全的密碼雜湊演算法。關於儲存密碼的進一步指引，請參考 [Password Storage Cheat Sheet](Password_Storage_Cheat_Sheet.md)。

## 架構設計

設計任何應用程式的第一步，是考慮系統的整體架構，因為這會對技術實作產生巨大的影響。

這個過程應從考慮應用程式的[威脅模型](Threat_Modeling_Cheat_Sheet.md)開始（也就是你要保護資料不受誰的侵害）。

使用專用的祕密或金鑰管理系統，可以提供額外一層的安全保護，也能讓祕密的管理容易許多，但代價是額外的複雜度與管理負擔，因此可能不適用於所有應用程式。請注意，許多雲端環境都提供這類服務，應盡可能善加利用。關於這個主題的進一步指引，請參考 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)。

### 在哪裡執行加密

加密可以在應用程式堆疊的許多層級執行，例如：

- 在應用程式層級。
- 在資料庫層級（例如 [SQL Server TDE](https://docs.microsoft.com/en-us/sql/relational-databases/security/encryption/transparent-data-encryption?view=sql-server-ver15)）
- 在檔案系統層級（例如 BitLocker 或 LUKS）
- 在硬體層級（例如加密的 RAID 卡或 SSD）

哪一個（或哪些）層級最合適，取決於威脅模型。例如，硬體層級的加密對於防範伺服器遭實體竊取很有效，但如果攻擊者能夠遠端入侵伺服器，它就無法提供任何保護。

### 將敏感資訊的儲存降到最低

保護敏感資訊的最佳方式，就是一開始就不要儲存它。雖然這適用於所有種類的資訊，但最常適用於信用卡資料，因為它們對攻擊者極具吸引力，而且 PCI DSS 對於如何儲存它們有如此嚴格的要求。應盡可能避免儲存敏感資訊。

## 演算法

對於對稱式加密，應優先採用 **AES**，金鑰至少 **128 位元**（最好是 **256 位元**），並搭配安全的[模式](#cipher-modes)。

當只有你的服務需要解密資料時，請使用[對稱式信封加密（envelope encryption）](#encrypting-stored-keys)，其金鑰加密金鑰（key-encryption key）存放在金鑰管理服務或硬體安全模組中。依據[曲線淘汰政策](Post_Quantum_Cryptography_Cheat_Sheet.md#stage-2-prioritize-migration-work)遷移使用 X25519 或 P-256 的傳統 HPKE。對於既有的整合，當接收者必須驗證傳送者時，請選擇 [HPKE 驗證模式](https://www.rfc-editor.org/rfc/rfc9180.html#section-5)。在重放（replay）會造成影響的場合，要追蹤唯一的訊息 ID，因為 [HPKE 的重放保護](https://www.rfc-editor.org/rfc/rfc9180.html#section-9.7.3)僅限於單一情境（context）。

當互通性仍要求使用 RSA 加密時，請使用至少 2048 位元，並規劃遷移。依據 [NIST IR 8547 表 4](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf)，RSA 金鑰建立在 2030 年之後棄用，並在 2035 年之後不允許使用。

### 後量子考量

如果資料金鑰是以 RSA 或 ECC 包裝（wrap）的，對手可以保留被包裝的金鑰與密文，日後再解密。重新包裝金鑰無法保護那份已被取得的副本。

當你需要公開金鑰加密時，請使用有維護的協定或函式庫整合，採用 ML-KEM-768，並在可行時通常搭配標準化的混合式方案。這對必須保密多年的資料最為重要。ML-KEM 建立的是用於對稱式加密的祕密。[後量子 HPKE](https://datatracker.ietf.org/doc/draft-ietf-hpke-pq/) 仍處於草案階段。

為特定使用情境選擇密碼學演算法時，請考慮：

- 金鑰長度。
- 該演算法已知的攻擊與弱點。
- 演算法的成熟度。
- 第三方的核准，例如 [NIST 的演算法驗證計畫](https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program)。
- 效能（包括加密與解密）。
- 可用函式庫的品質。
- 演算法的可移植性（也就是被廣泛支援的程度）。

在某些情況下，可能有法規要求會限制可使用的演算法，例如 [FIPS 140-3](https://csrc.nist.gov/pubs/fips/140-3/final) 或 [PCI DSS](https://www.pcisecuritystandards.org/pci_security/glossary#Strong%20Cryptography)。

### 自訂演算法

不要這麼做。

### 加密模式

有各種[模式](https://en.wikipedia.org/wiki/Block_cipher_mode_of_operation)可讓區塊加密法（如 AES）像串流加密法一樣加密任意數量的資料。這些模式有不同的安全與效能特性，完整的討論超出本 cheat sheet 的範圍。有些模式需要產生安全的初始向量（IV）與其他屬性，但這些應由函式庫自動處理。

在可用的情況下，應一律使用經過驗證的模式（authenticated modes）。它們除了機密性之外，還能保證資料的完整性與真實性。最常用的經過驗證的模式是 **[GCM](https://en.wikipedia.org/wiki/Galois/Counter_Mode)** 與 **[CCM](https://en.wikipedia.org/wiki/CCM_mode)**，應作為首選。

如果無法使用 GCM 或 CCM，則應使用 [CTR](https://en.wikipedia.org/wiki/Block_cipher_mode_of_operation#Counter_%28CTR%29) 模式或 [CBC](https://en.wikipedia.org/wiki/Block_cipher_mode_of_operation#Cipher_Block_Chaining_%28CBC%29) 模式。由於這些模式無法保證資料的真實性，應另外實作驗證，例如使用 [Encrypt-then-MAC](https://en.wikipedia.org/wiki/Authenticated_encryption#Encrypt-then-MAC_%28EtM%29) 技術。使用此方法處理[可變長度的訊息](https://en.wikipedia.org/wiki/CBC-MAC#Security_with_fixed_and_variable-length_messages)時需要小心

除非在非常特定的情況下，否則不應使用 [ECB](https://en.wikipedia.org/wiki/Block_cipher_mode_of_operation#ECB)。

### 隨機填充

對於 RSA 加密，請使用有維護的函式庫所提供的 RSAES-OAEP（最佳非對稱加密填充，Optimal Asymmetric Encryption Padding）實作，如 [RFC 8017 第 7.1 節](https://www.rfc-editor.org/rfc/rfc8017.html#section-7.1)所規定。OAEP 使用隨機化的編碼與遮罩產生函式；單純在訊息前面加上隨機位元組並不能取代它。不要使用沒有加密填充方案的 RSA。

### 安全的隨機數產生

各種對安全至關重要的功能都需要隨機數（或字串），例如產生加密金鑰、IV、工作階段 ID、CSRF 權杖或密碼重設權杖。因此，必須以安全的方式產生它們，且攻擊者不可能猜到或預測它們。

電腦通常無法（在沒有特殊硬體的情況下）產生真正的隨機數，因此大多數系統與語言提供兩種不同類型的隨機性。

偽隨機數產生器（Pseudo-Random Number Generators，PRNG）提供品質較低、但速度快得多的隨機性，可用於與安全無關的功能（例如排序頁面上的結果，或隨機化 UI 元素）。然而，它們**絕不能**用於任何對安全至關重要的用途，因為攻擊者往往能猜到或預測其輸出。

密碼學安全偽隨機數產生器（Cryptographically Secure Pseudo-Random Number Generators，CSPRNG）被設計來產生品質高得多的隨機性（更嚴格地說，是更大量的熵），因此可安全用於對安全敏感的功能。然而，它們較慢且更耗用 CPU，在要求大量隨機資料時，某些情況下可能會發生阻塞。因此，如果需要大量與安全無關的隨機性，它們可能並不適合。

下表列出各語言建議使用的演算法，以及不應使用的不安全函式。

| 語言    | 不安全的函式                                                                                                                   | 密碼學安全的函式                                                                                                                                                                                                                                                                                                                                         |
|-------------|------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| C           | `random()`, `rand()`                                                                                                               | [getrandom(2)](http://man7.org/linux/man-pages/man2/getrandom.2.html) |
| Java        | `Math.random()`, `StrictMath.random()`, `java.util.Random`, `java.util.SplittableRandom`, `java.util.concurrent.ThreadLocalRandom` | [java.security.SecureRandom](https://docs.oracle.com/javase/8/docs/api/java/security/SecureRandom.html), [java.util.UUID.randomUUID()](https://docs.oracle.com/javase/8/docs/api/java/util/UUID.html#randomUUID--) |
| PHP         | `array_rand()`, `lcg_value()`, `mt_rand()`, `rand()`, `uniqid()`                                                                   | PHP 8.2 的 [Random\Engine\Secure](https://www.php.net/manual/en/class.random-engine-secure.php)、PHP 7 的 [random_bytes()](https://www.php.net/manual/en/function.random-bytes.php) 與 [random_int()](https://www.php.net/manual/en/function.random-int.php)、PHP 5 的 [openssl_random_pseudo_bytes()](https://www.php.net/manual/en/function.openssl-random-pseudo-bytes.php) |
| .NET/C#     | `Random()`                                                                                                                         | [RandomNumberGenerator](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.randomnumbergenerator?view=net-6.0) |
| Objective-C | `GKRandomSource` 的子類別、`rand()`、`random()` | [SecRandomCopyBytes](https://developer.apple.com/documentation/security/1399291-secrandomcopybytes?language=objc)、[目前 Apple 平台上的 `arc4random` 系列](https://github.com/apple-oss-distributions/Libc/blob/71bbe350ab79eef58113991d817ccc6165061a64/gen/FreeBSD/arc4random.3) |
| Python      | `random()`                                                                                                                         | [secrets()](https://docs.python.org/3/library/secrets.html#module-secrets) |
| Ruby        | `rand()`, `Random`                                                                                                                 | [SecureRandom](https://ruby-doc.org/stdlib-2.5.1/libdoc/securerandom/rdoc/SecureRandom.html) |
| Go          | 使用 `math/rand` 套件的 `rand`                                                                                                   | [crypto.rand](https://golang.org/pkg/crypto/rand/) 套件 |
| Rust        | `rand::rngs::SmallRng` 以及 [`rand` 文件](https://docs.rs/rand/0.10.3/rand/rngs/index.html)標示為不安全的其他產生器 | [`rand::rng()`](https://docs.rs/rand/0.10.3/rand/rngs/struct.ThreadRng.html)（`ThreadRng`）、[`rand::rngs::SysRng`](https://docs.rs/rand/0.10.3/rand/rngs/struct.SysRng.html) |
| Node.js     | `Math.random()`                                                                                                                    | [crypto.randomBytes()](https://nodejs.org/api/crypto.html#cryptorandombytessize-callback)、[crypto.randomInt()](https://nodejs.org/api/crypto.html#cryptorandomintmin-max-callback)、[crypto.randomUUID()](https://nodejs.org/api/crypto.html#cryptorandomuuidoptions) |

#### UUID 與 GUID

通用唯一識別碼（UUID 或 GUID）有時被當作快速產生隨機字串的方式。雖然它們可以提供合理的隨機性來源，但這取決於所建立的 UUID 的[類型或版本](https://en.wikipedia.org/wiki/Universally_unique_identifier#Versions)。

具體來說，版本 1 的 UUID 是由高精確度的時間戳記與產生它們的系統之 MAC 位址組成，因此**並非隨機**（儘管考慮到時間戳記精確到 100ns，它們可能很難猜到）。類型 4 的 UUID 是隨機產生的，不過是否使用 CSPRNG 產生則取決於實作。除非已知在特定的語言或框架中這是安全的，否則不應依賴 UUID 的隨機性。

### 縱深防禦

應用程式應設計成即使密碼學控制失效，仍然是安全的。任何以加密形式儲存的資訊，也應受到額外的安全層保護。應用程式也不應依賴加密的 URL 參數之安全性，而應強制執行嚴格的存取控制，以防止未經授權存取資訊。

## 金鑰管理

### 流程

應實施（並測試）正式的流程，涵蓋金鑰管理的所有面向，包括：

- 產生並儲存新金鑰。
- 將金鑰分發給所需的各方。
- 將金鑰部署到應用程式伺服器。
- 輪替並停用舊金鑰

### 金鑰產生

金鑰應使用密碼學安全的函式隨機產生，例如[安全的隨機數產生](#secure-random-number-generation)一節所討論的那些。金鑰**不應**以常見的字詞或片語為基礎，也不應以亂敲鍵盤所產生的「隨機」字元為基礎。

當使用多把金鑰時（例如資料加密金鑰與金鑰加密金鑰分開），它們之間應完全獨立。

### 金鑰生命週期與輪替

加密金鑰應依據多項不同的準則進行更換（或輪替）：

- 如果已知（或懷疑）先前的金鑰已遭洩漏。
    - 這也可能是因為曾有權存取該金鑰的人離開組織所造成。
- 經過指定的一段時間之後（稱為密碼使用期間，cryptoperiod）。
    - 有許多因素會影響合適的密碼使用期間，包括金鑰的長度、資料的敏感度，以及系統的威脅模型。進一步的指引請見 [NIST SP 800-57 Part 1 Rev. 5](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final) 第 5.3 節。
- 在達到所選加密模式的使用上限之前。
    - 要強制執行該模式對訊息大小、加密操作次數，以及在所有共用該金鑰的實例間初始向量（IV）唯一性的限制。僅憑區塊大小並無法決定安全的資料量上限。例如，AES-GCM 在 [NIST SP 800-38D 第 5.2.1.1 與 8 節](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38d.pdf)中，對輸入長度與 IV 的建構有各自的要求。關於依使用量輪替的指引，請參閱[金鑰管理：密碼使用期間與輪替](Key_Management_Cheat_Sheet.md#cryptoperiods-and-rotation)。
- 如果演算法所提供的安全性有重大變化（例如公布了新的攻擊）。

一旦符合其中一項準則，就應產生新金鑰，並用於加密任何新資料。對於以舊金鑰加密的既有資料，主要有兩種處理方式：

1. 解密後以新金鑰重新加密。
2. 為每個項目標記用來加密它的金鑰 ID，並儲存多把金鑰以便解密舊資料。

通常應優先選擇第一種方式，因為它大幅簡化了應用程式碼與金鑰管理流程；不過它並不一定可行。請注意，舊金鑰在停用之後，通常應再保存一段時間，以防需要解密舊的備份或資料副本。

重要的是，輪替金鑰所需的程式碼與流程要在需要它們**之前**就備妥，這樣在發生洩漏時才能快速輪替金鑰。此外，也應實施流程，允許更換加密演算法或函式庫，以防在演算法或實作中發現新的漏洞。

## 金鑰儲存

安全地儲存密碼學金鑰是最難解決的問題之一，因為應用程式必須隨時具備某種程度的金鑰存取權，才能解密資料。雖然對於已完全入侵應用程式的攻擊者，可能無法完全保護金鑰，但仍可採取一些步驟，讓他們更難取得金鑰。

在可用的情況下，應使用作業系統、框架或雲端服務供應商所提供的安全儲存機制。這些包括：

- 實體的硬體安全模組（Hardware Security Module，HSM）。
- 虛擬的 HSM。
- 金鑰保管庫，例如 [Amazon KMS](https://aws.amazon.com/kms/) 或 [Azure Key Vault](https://azure.microsoft.com/en-gb/services/key-vault/)。
- 外部的祕密管理服務，例如 [Conjur](https://github.com/cyberark/conjur) 或 [HashiCorp Vault](https://github.com/hashicorp/vault)。
- .NET framework 中 [ProtectedData](https://docs.microsoft.com/en-us/dotnet/api/system.security.cryptography.protecteddata?redirectedfrom=MSDN&view=netframework-4.8) 類別所提供的安全儲存 API。

相較於單純把金鑰放在設定檔中，使用這類安全儲存有許多優點。具體細節會因所用的解決方案而異，但包括：

- 金鑰的集中管理，特別是在容器化環境中。
- 容易輪替與更換金鑰。
- 安全的金鑰產生。
- 簡化對 FIPS 140 或 PCI DSS 等法規標準的合規。
- 讓攻擊者更難匯出或竊取金鑰。

在某些情況下，這些都無法使用，例如在共用主機環境中，這表示無法為任何加密金鑰取得高度的保護。不過，仍然可以遵循以下基本規則：

- 不要把金鑰寫死（hard-code）在應用程式的原始碼中。
- 不要把金鑰簽入版本控制系統。
- 以嚴格的權限保護包含金鑰的設定檔。
- 避免把金鑰存放在環境變數中，因為它們可能透過 [phpinfo()](https://www.php.net/manual/en/function.phpinfo.php) 等函式或 `/proc/self/environ` 檔案而意外暴露。

關於安全儲存祕密的更多細節，請參考 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)。

### 金鑰與資料分離

在可能的情況下，加密金鑰應與加密資料存放在不同的位置。例如，如果資料存放在資料庫中，金鑰就應存放在檔案系統中。這表示如果攻擊者只能存取其中之一（例如透過目錄遍歷或 SQL 注入），就無法同時取得金鑰與資料。

視環境的架構而定，也許可以將金鑰與資料存放在不同的系統上，這會提供更高程度的隔離。

### 加密已儲存的金鑰

在可能的情況下，加密金鑰本身也應以加密形式儲存。這至少需要兩把不同的金鑰：

- 資料加密金鑰（Data Encryption Key，DEK）用來加密資料。
- 金鑰加密金鑰（Key Encryption Key，KEK）用來加密 DEK。

為了讓這個方法有效，KEK 必須與 DEK 分開儲存。加密後的 DEK 可以與資料存放在一起，但只有在攻擊者也能取得存放於另一個系統上的 KEK 時，才可能使用它。

KEK 的強度也應至少與 DEK 一樣強。Google 的[信封加密（envelope encryption）](https://cloud.google.com/kms/docs/envelope-encryption)指引包含更多關於如何管理 DEK 與 KEK 的細節。

在較簡單的應用程式架構中（例如共用主機環境），若 KEK 與 DEK 無法分開儲存，這種方法的價值有限，因為攻擊者很可能同時取得兩把金鑰。不過，它仍可為不熟練的攻擊者增加一道額外的障礙。

可以使用金鑰衍生函式（key derivation function，KDF）從使用者提供的輸入（例如通關密語）產生 KEK，再用它來加密隨機產生的 DEK。這樣一來，KEK 可以輕易更換（當使用者更改通關密語時），而不需要重新加密資料（因為 DEK 保持不變）。

## 參考資料

- [NIST SP 800-57 Part 1 Rev. 5: Recommendation for Key Management](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-57pt1r5.pdf)
- [NIST FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard](https://csrc.nist.gov/pubs/fips/203/final)
- [NIST IR 8547: Transition to Post-Quantum Cryptography Standards](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf)
