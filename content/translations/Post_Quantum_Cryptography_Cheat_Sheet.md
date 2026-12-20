# 後量子密碼學 Cheat Sheet

## 簡介

一台夠強大的量子電腦（稱為具密碼學意義的量子電腦，cryptographically relevant quantum computer，CRQC）[可能破解](https://www.rfc-editor.org/rfc/rfc9794.html#section-1) RSA、Diffie-Hellman 與橢圓曲線密碼學，影響公開金鑰加密、金鑰交換與數位簽章。後量子密碼學（Post-quantum cryptography，PQC）使用的是設計來同時抵抗傳統電腦與量子電腦攻擊的演算法。

請現在就開始遷移，特別是針對機密性。攻擊者今天就可以記錄加密的流量，等 CRQC 出現後再解密（「先收集、後解密」，harvest now, decrypt later，HNDL）。

另外，與量子威脅無關的是，本系列將 P-256 視為目前已被破解，並棄用單獨使用的 X25519、X448 與 EdDSA。請參閱[階段 2](#stage-2-prioritize-migration-work)。

## 受影響的密碼學原語

量子電腦主要威脅傳統的公開金鑰密碼學（透過 Shor 演算法）：

| 受影響的原語 | 用途 | 演算法 |
| --- | --- | --- |
| RSA | 加密 | RSAES-PKCS1-v1_5, RSAES-OAEP |
| | 簽章 | RSASSA-PKCS1-v1_5, RSASSA-PSS |
| 有限體 Diffie-Hellman | 金鑰協議 | DH |
| 橢圓曲線密碼學 | 金鑰協議 | ECDH, X25519, X448 |
| | 簽章 | ECDSA, EdDSA (Ed25519, Ed448) |

對稱式密碼學與雜湊函式[面臨的風險較低](https://www.rfc-editor.org/rfc/rfc9958.html#section-3.1)（透過 Grover 演算法）。採用適當的金鑰長度與雜湊輸出長度即可緩解。因此，PQC 演算法是用來取代或補強傳統的公開金鑰密碼學，而不是對稱式密碼學。

## PQC 密碼學原語

### 金鑰建立

後量子金鑰封裝機制（key encapsulation mechanism，KEM）可以取代：

- 傳統的 Diffie-Hellman 金鑰協議（有限體與橢圓曲線）；
- 傳統的公開金鑰加密：由 KEM 建立共用金鑰，再由經過驗證的對稱式加密，即資料封裝機制（data encapsulation mechanism，DEM），來保護資料（KEM-DEM 構造）。

| 原語 | 標準 | 變體 | NIST 安全類別 |
| --- | --- | --- | ---: |
| ML-KEM | [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) | ML-KEM-512 | 1 |
| | | ML-KEM-768 | 3 |
| | | ML-KEM-1024 | 5 |

[NIST 建議以 ML-KEM-768](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) 作為預設。

實務上，後量子 KEM 通常會與傳統 KEM 結合成混合方案來部署，例如 [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html) 的 TLS 群組：

- X25519 搭配 ML-KEM-768（`X25519MLKEM768`）；
- ECDH P-384 搭配 ML-KEM-1024（`SecP384r1MLKEM1024`）。

### 數位簽章

後量子簽章方案取代傳統簽章方案，以提供後量子的身分驗證。

| 原語 | 標準 | 變體 | NIST 安全類別 |
| --- | --- | --- | ---: |
| ML-DSA | [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) | ML-DSA-44 | 2 |
| | | ML-DSA-65 | 3 |
| | | ML-DSA-87 | 5 |
| SLH-DSA | [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final) | SLH-DSA-SHA2-128[s,f] | 1 |
| | | SLH-DSA-SHA2-192[s,f] | 3 |
| | | SLH-DSA-SHA2-256[s,f] | 5 |

[NCSC 建議大多數使用情境採用 ML-DSA-65](https://www.ncsc.gov.uk/paper/next-steps-in-preparing-for-post-quantum-cryptography)。[SP 800-208](https://csrc.nist.gov/pubs/sp/800/208/final) 也規範了有狀態的雜湊式簽章（LMS/HSS 與 XMSS/XMSS^MT），適用於簽署者能保護其狀態的韌體簽署。

後量子簽章可以與傳統簽章結合成[混合方案](https://www.rfc-editor.org/rfc/rfc9955.html)。對於 X.509 憑證，[RFC 10073](https://www.rfc-editor.org/rfc/rfc10073.html#section-6) 定義了複合簽章（composite signatures）。以下是與本系列曲線政策一致的範例：

- ECDSA P-384 搭配 ML-DSA-65；
- ECDSA P-384 搭配 ML-DSA-87；
- RSA-3072 或 RSA-4096（RSA-PSS）搭配 ML-DSA-65。

## 受影響的應用程式與協定

受影響的協定、應用程式與技術範例：

- TLS（包含 Encrypted Client Hello）與 QUIC，例如 HTTPS（金鑰建立與身分驗證）；
- SSH，其中 [OpenSSH](https://www.openssh.org/pq.html) 已預設使用混合金鑰交換（金鑰建立與身分驗證）；
- VPN、IPsec、IKE（金鑰建立與身分驗證）；
- PKI（憑證簽章）；
- JWT/JOSE（例如 OpenID Connect ID 權杖）、CWT/COSE、XML 簽章；
- DNSSEC（數位簽章）；
- DKIM（數位簽章）；
- S/MIME、OpenPGP（公開金鑰加密與數位簽章）；
- 程式碼簽署（套件管理員、韌體與作業系統更新、Secure Boot）；
- 密碼學硬體（TPM、HSM、智慧卡）；
- WebAuthn、FIDO2、通行金鑰（passkey）（數位簽章）；
- 備份方案；
- 以 QR code 為基礎的憑證（數位簽章）。

## PQC 遷移規劃

本節將 [PQC 遷移規劃](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines)整理成適合應用程式開發者的階段：盤點相依項目、排定工作優先順序、採用受支援的實作、測試，然後上線。即使某個相依項目暫時還無法遷移，也請先開始準備階段。

機密性與身分驗證的[時程不同](https://www.rfc-editor.org/rfc/rfc9958.html#name-timeline-for-transition)。請先保護機密性（金鑰建立與公開金鑰加密）。同時開始規劃長效簽章的遷移，因為這些金鑰很難更換。短效的用途可以稍後再處理。[階段 2](#stage-2-prioritize-migration-work) 說明了各項優先順序。

### 階段 1：盤點密碼學相依項目

建立[密碼學清冊（cryptographic inventory）](https://pages.nist.gov/nccoe-migration-post-quantum-cryptography/FAQ/index.html#what-is-a-cryptographic-inventory)，每一項密碼學的使用各記錄一筆。要包含由你的平台或服務供應商管理的相依項目，而不只是應用程式程式碼中的直接呼叫。

| 記錄項目 | 應包含內容 |
| --- | --- |
| 目的與生命週期 | 傳輸、儲存的資料、金鑰保護或簽章；機密性或信任必須維持多久。 |
| 實作 | 協定、演算法與參數、函式庫或服務版本、金鑰與憑證識別碼。只儲存中繼資料，絕不儲存祕密金鑰材料。 |
| 相依項目 | 用戶端、伺服器、代理伺服器、簽署與驗證服務、金鑰管理服務、硬體安全模組與備份。 |
| 負責單位 | 負責的團隊或供應商、支援的升級路徑，以及無法更新的元件。 |

分別對應每一條傳輸連線，包括從閘道到應用程式的連線。追蹤所儲存資料的加密金鑰是如何被保護與復原的。簽章的驗證者與簽署者都要盤點。

**完成條件：** 每個相依項目都有負責人，以及已識別的遷移路徑或已記錄的阻礙。

### 階段 2：排定遷移工作的優先順序

**立即淘汰 P-256。** 本系列將 P-256（`secp256r1`、`prime256v1`）視為對橢圓曲線 Diffie-Hellman（ECDH）金鑰交換與橢圓曲線數位簽章演算法（ECDSA）簽章而言已被破解。請替換 P-256 的憑證授權單位（CA）與端點金鑰，並淘汰 ES256，即使是短效權杖也一樣。[Bruce Schneier](https://www.schneier.com/blog/archives/2026/12/nsa-urging-transition-to-post-quantum-cryptography.html) 報導他從一位消息來源聽說 P-256 比預期的更弱。實際影響尚不明。[Filippo Valsorda](https://words.filippo.io/nsa-advisory/) 推論這是一個傳統（古典）弱點，可能也會影響 Curve25519。

[NSA 公告 PP-26-4956（AHA 副本）](https://www.aha.org/system/files/media/file/2026/12/national-security-agency-cybersecurity-advisory-immediate-actions-to-push-toward-post-quantum-december-2026.pdf)針對的是國家安全系統、戰爭部（Department of War）與國防工業基地。其盤點優先處理的是核准套件之外的演算法，包括 DSA、P-384 或 P-521 以外曲線的 ECDH 或 ECDSA、EdDSA、已棄用的 Diffie-Hellman 群組，以及基於配對（pairing）的密碼學。其商用國家安全演算法套件（Commercial National Security Algorithm Suite，CNSA）附錄規定，傳統 ECC 使用 P-384，後量子金鑰建立使用 ML-KEM-1024。

本系列棄用單獨使用的 X25519、X448 與 EdDSA（包括 Ed25519 與 Ed448）。請使用 P-384 作為傳統的備援，或在支援時使用 P-521。NSA 指向 [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html) 作為混合式 TLS 的依據。本系列接受以 `X25519MLKEM768` 與 `SecP384r1MLKEM1024` 進行金鑰建立。只要任一組成部分仍然安全，混合式的共用祕密就仍受保護，但本系列即使作為混合式的組成部分也不接受 P-256，因此不要使用 `SecP256r1MLKEM768`。

依據 [NIST IR 8547 的表 2 與表 4](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf)，NIST 標準與指引在 2030 年之後棄用易受量子攻擊的簽章與金鑰建立，並在 2035 年之後不允許使用。你的部署可能適用更早的期限。[NIST 表示](https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security)將會公布更積極的時程。請為每項遷移指派負責人與目標日期。

- **長效機密性：** 優先處理其金鑰依賴 RSA、有限體 Diffie-Hellman 或橢圓曲線密碼學的、對外暴露的連線與儲存資料。之後才更新加密，無法保護對手已經收集到的副本。傳輸的對等端在雙方都支援時，通常會自動協商後量子金鑰交換，因此升級實作可能就已足夠。[請驗證所協商的金鑰交換](#stage-4-test-the-full-application-path)。
- **長效信任：** 及早規劃軟體與韌體驗證、信任錨（trust anchor），以及必須在多年內保持可信的已簽署記錄。要把更新每個驗證者所需的時間算進去。簽章不會暴露於 HNDL 攻擊，但這項轉換通常需要配發新的長期金鑰。
- **短效用途：** 短效的身分驗證，以及敏感期間很短的資料之機密性，可以稍後處理。這不適用於 P-256 或 ES256，本系列現在就要淘汰它們。
- **受阻的相依項目：** 向供應商索取受支援的版本與遷移計畫。記錄剩餘的暴露風險、檢視日期，以及是否必須替換。

建議使用 AES-256 以取得額外的量子安全餘裕，這與 [Cryptographic Storage Cheat Sheet](Cryptographic_Storage_Cheat_Sheet.md#algorithms) 一致。請使用安全的加密模式。AES-128 仍然允許使用：[NIST 的 PQC 常見問答](https://csrc.nist.gov/Projects/post-quantum-cryptography/faqs)允許繼續使用 AES-128、AES-192 與 AES-256。即使資料本身使用 AES，也要檢查加密金鑰的公開金鑰保護。

**完成條件：** 待辦清單已將機密性與簽章的工作分開，並對暫時無法遷移的相依項目做出明確決定。

### 階段 3：採用受支援的實作

將維護中的函式庫與平台服務升級到標準化演算法的實作。透過受支援的協定與你的安全需求來選擇參數。僅有演算法支援，並不能保證協定的互通性。

| 使用情境 | 開發者的行動 |
| --- | --- |
| 金鑰建立 | 使用受支援的 [ML-KEM（FIPS 203）](https://csrc.nist.gov/pubs/fips/203/final)整合。[NIST IR 8547 第 4.1.2 節](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf)建議預設使用 ML-KEM-768。它為對稱式加密建立共用祕密。對等端的身分驗證需另外進行。 |
| 傳輸 | 在你能控制雙方的地方啟用混合式交換。對支援情況不確定的外部對等端，先做試行。優先提供 [TLS 1.3 的 `X25519MLKEM768`](Transport_Layer_Security_Cheat_Sheet.md#set-the-appropriate-diffie-hellman-groups)（[RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html)，在 [Go 1.24](https://go.dev/doc/go1.24) 中預設啟用）。保持憑證與主機名稱驗證為啟用狀態。[OpenSSH](https://www.openssh.org/pq.html) 自 10.0 起預設使用 `mlkem768x25519-sha256`，並自 10.1 起對僅使用傳統金鑰交換發出警告。 |
| 簽章 | 選擇支援 [ML-DSA](https://csrc.nist.gov/pubs/fips/204/final) 或 [SLH-DSA](https://csrc.nist.gov/pubs/fips/205/final) 的格式與驗證者。對於韌體，當簽署者能保護一次性簽署狀態不被重複使用時，[LMS/XMSS](https://csrc.nist.gov/pubs/sp/800/208/final) 也是一個選項。先升級驗證者，再升級簽署者，包括 [JWT 驗證者](JSON_Web_Token_Cheat_Sheet.md#public-key-signatures)。 |
| 儲存的資料 | 使用你的供應商所支援的遷移流程，處理資料金鑰的公開金鑰保護，包括既有的已包裝（wrapped）金鑰。請遵循[金鑰輪替與既有資料指引](Key_Management_Cheat_Sheet.md#cryptoperiods-and-rotation)，並在遷移期間保留復原的存取能力。 |

混合式構造結合了傳統與後量子演算法。請使用協定的實作，而不是自行建構組合。[RFC 9794 第 5 節](https://www.rfc-editor.org/rfc/rfc9794.html#section-5)區分了混合式機密性與身分驗證：混合式 TLS 金鑰交換並不會使傳統的憑證簽章具備抗量子能力。

對於 X.509，要區分 [ML-DSA 簽章](https://www.rfc-editor.org/rfc/rfc9881.html)與[複合 ML-DSA 簽章](https://www.rfc-editor.org/rfc/rfc10073.html)，以及 [ML-KEM 金鑰建立](https://www.rfc-editor.org/rfc/rfc9935.html)。對於 OpenPGP，[RFC 9980](https://www.rfc-editor.org/rfc/rfc9980.html) 將 ML-KEM 與 ECDH 結合用於加密，並將 ML-DSA 與 EdDSA 結合用於簽章。它也定義了單獨的 SLH-DSA 簽章。當實作強制執行完整組合時，已淘汰的曲線仍可作為這些標準化方案的組成部分。當複合憑證規範提供選擇時，建議選擇 P-384、P-521 或 RSA-3072 以上的組成部分。

對於以憑證為基礎的身分驗證，要檢查終端實體（葉）憑證與中繼憑證中的公開金鑰與簽章演算法、所設定的[信任錨公開金鑰演算法](https://www.rfc-editor.org/rfc/rfc5280.html#section-6.1.1)，以及執行環境對憑證驗證的支援。[僅有混合式的葉憑證，並不保證對傳送者身分的驗證也是混合式的](https://www.rfc-editor.org/rfc/rfc9794.html#section-6)。

當受支援的雙重簽章方案要求兩個簽章都必須有效時，請強制執行兩者的驗證。若只接受其中之一，就等於允許僅憑傳統簽章被接受；[NIST 說明雙重簽章驗證](https://csrc.nist.gov/Projects/post-quantum-cryptography/faqs)要求所有組成簽章都必須成功。不要在既有的權杖或憑證格式後面附加自訂的簽章欄位。

對於需要長期證明的已簽署記錄，要在保護它們的演算法變弱之前，先驗證它們，並透過受支援的[歸檔時間戳記與更新流程](https://www.rfc-editor.org/rfc/rfc4998.html#section-1.1)保存證據。僅僅保留舊的驗證者並無法保存該證明。

**完成條件：** 受支援的遷移在測試環境中可運作，且團隊已記錄它提供了哪些安全特性。

### 階段 4：測試完整的應用程式路徑

使用你將要部署的實際演算法與參數組合進行測試。[NIST 密碼敏捷性（crypto agility）指引第 3.2 與 6.2 節](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.39-upd1.pdf)點出了較大的密碼學物件，以及保護演算法協商的議題。

- 實際演練真實的用戶端、代理伺服器、閘道與後端連線。驗證新連線所協商的金鑰交換。對於[恢復的 TLS 工作階段](https://datatracker.ietf.org/doc/html/rfc9846#section-4.3.9)，要檢查恢復模式，以及原始連線與恢復祕密是如何被保護的。
- 在預期負載下測量握手與驗證的成本。檢查憑證、簽章、訊息與資料庫欄位的大小限制。調高限制時要讓大小限制保持明確。
- 使用已部署的執行環境與信任設定，驗證完整的憑證路徑。測試對無效簽章、不受信任憑證與不允許之演算法的拒絕。如果兩個簽章都是必要的，任一個缺少或無效都必須導致拒絕。
- 決定在哪些地方暫時允許傳統備援。對於要求 PQC 的路徑，驗證失敗時不會悄悄觸發僅使用傳統方式的重試。
- 在淘汰舊金鑰或格式之前，測試既有資料、較舊的已簽署成品、備份還原與金鑰復原。

**完成條件：** 針對預定的部署政策，相容性、拒絕行為、復原與回滾測試皆已通過。

### 階段 5：上線並淘汰暫時的例外

先部署到一小群服務或用戶端，再根據測試與監控結果擴大範圍。依照 [NCSC 遷移指引](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines)的建議，保留已核准的回滾計畫，以及終止僅支援傳統方式的明確標準。

- 記錄所協商的演算法與驗證結果，但不要記錄祕密。對非預期的僅傳統方式使用與驗證失敗發出警示。
- 將回滾到僅有傳統保護視為有負責人與到期日的安全例外。在要求 PQC 的地方，應暫停受影響的操作，而不是悄悄弱化政策。
- 追蹤函式庫的安全更新與適用的標準。只有在必要的對等端與復原工作流程都已遷移之後，才移除暫時的備援。在明確的舊版政策下，保留對較舊資料與已簽署記錄的必要存取。對於成品的例外，請遵循[程式碼簽署指引](Software_Supply_Chain_Security_Cheat_Sheet.md#enforce-code-signing)。

**完成條件：** 必要的路徑已明確展現使用了預期的保護，且剩餘的例外都有負責人與淘汰日期。隨著相依項目變動，請讓清冊保持最新。

## 參考資料

- [NCSC: Timelines for migration to post-quantum cryptography](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines)
- [NIST CSWP 39-upd1: Considerations for Achieving Crypto Agility](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.39-upd1.pdf)
- [NIST IR 8547: Transition to Post-Quantum Cryptography Standards](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf)
