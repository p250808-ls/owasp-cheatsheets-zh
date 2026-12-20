# 傳輸層安全 Cheat Sheet

## 簡介

本 cheat sheet 提供使用傳輸層安全（Transport Layer Security，TLS）為應用程式實作傳輸層保護的指引。它主要著重於如何使用 TLS 來保護透過 HTTPS 連線到網頁應用程式的用戶端，不過其中許多指引也適用於 TLS 的其他用途。正確實作時，TLS 可以提供數項安全效益：

- **機密性**：防止攻擊者讀取流量的內容。
- **完整性**：防止流量遭竄改，例如攻擊者修改或對伺服器重放被攔截的請求。
- **[身分驗證](Authentication_Cheat_Sheet.md)**：讓用戶端能確認它連線的是合法的伺服器。請注意，除非採用[用戶端憑證](#client-certificates-and-mutual-tls)，否則並不會驗證用戶端的身分。

### SSL 與 TLS

安全通訊端層（Secure Socket Layer，SSL）是最初用來為 HTTP 流量（即 HTTPS 形式）提供加密的協定。SSL 曾公開發布兩個版本：版本 2 與 3。這兩者都有嚴重的密碼學弱點，不應再使用。

由於[各種原因](https://tim.dierks.org/2014/05/security-standards-and-name-changes-in.html)，該協定的下一個版本（實質上是 SSL 3.1）被命名為傳輸層安全（TLS）1.0 版。其後陸續發布了 TLS 1.1、1.2 與 1.3 版。

「SSL」、「SSL/TLS」與「TLS」這幾個詞經常被交替使用，在許多情況下，「SSL」被用來指稱較新的 TLS 協定。除非指稱舊有的協定，否則本 cheat sheet 將使用「TLS」一詞。

## 伺服器設定

### 只支援強協定

網頁應用程式必須預設使用 **TLS 1.3**，為了相容性可以支援 TLS 1.2。**TLS 1.0 與 TLS 1.1 已被 [RFC 8996](https://datatracker.ietf.org/doc/html/rfc8996)（2021 年 3 月）正式棄用，必須停用。** 它們也被 [PCI DSS](https://www.pcisecuritystandards.org/documents/Migrating-from-SSL-Early-TLS-Info-Supp-v1_1.pdf) 禁止、被 NIST SP 800-52 Rev. 2 不允許，並已從所有主流瀏覽器中移除。SSLv2 與 SSLv3 必須一律停用。

如果與已終止支援（end-of-life）的用戶端互通是硬性的業務需求，請將它們隔離在一個無法存取敏感資料的專用端點上，不要弱化主要端點。應啟用 [「TLS_FALLBACK_SCSV」擴充功能](https://tools.ietf.org/html/rfc7507)，以防止協定降級攻擊。

### 只支援強加密套件

TLS 支援大量不同的加密套件（cipher 或 cipher suite），提供不同程度的安全性。

對於 TLS 1.3，請使用標準的 AEAD 加密套件（AES‑GCM 或 ChaCha20‑Poly1305）。

如果仍需要 TLS 1.2，在其中也應優先採用基於 AEAD 的套件，並避免 CBC 模式的加密法。至少，下列類型的[加密套件](https://ciphersuite.info/)應一律停用：

- Null 加密法；
- 匿名加密法（`TLS_*_anon_*`）；
- EXPORT 加密法（`TLS_*_EXPORT_*`）；
- RSA 金鑰傳輸（`TLS_RSA_*`）與靜態 Diffie-Hellman 金鑰協議（`TLS_DH_*`、`TLS_ECDH_*`），它們[不提供前向保密](https://www.rfc-editor.org/rfc/rfc9325.html#section-4.1)。

對於 TLS 1.2，建議使用[搭配經驗證加密的 ECDHE 加密套件](https://www.rfc-editor.org/rfc/rfc9325.html#section-4.2)。臨時（ephemeral）Diffie-Hellman 提供前向保密；然而，有限體的 DHE 套件（`TLS_DHE_*`）在 TLS 1.2 中不建議使用，原因是構造與參數協商上的弱點，如 [RFC 9325 第 4.1 節](https://www.rfc-editor.org/rfc/rfc9325.html#section-4.1)所述。[RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html) 中的混合式群組需要 TLS 1.3。

Mozilla 基金會提供了適用於網頁、資料庫與郵件伺服器的[易用安全設定產生器](https://ssl-config.mozilla.org/)。這個工具讓網站管理員選擇其所使用的軟體，即可取得一份設定檔，該設定檔經過最佳化，能在各種瀏覽器版本與伺服器軟體之間兼顧安全性與相容性。

### 設定適當的 Diffie-Hellman 群組

優先提供 `X25519MLKEM768`，並在可接受傳統備援的情況下允許 `secp384r1`（P-384）。依照 [PQC 遷移指引](Post_Quantum_Cryptography_Cheat_Sheet.md#stage-2-prioritize-migration-work)的說明，淘汰單獨使用的 P-256、X25519 與 X448。兩種所提供群組都不支援的用戶端將無法連線。請在上線期間測量所協商的群組與握手失敗情形。替任何[隔離的舊版端點](#only-support-strong-protocols)指定負責人與淘汰日期。

在 OpenSSL 3.5 或更新版本的伺服器上，請在 `openssl.cnf` 中使用中的 TLS 設定區段內使用[分開的偏好群組](https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/#description)：

```ini
Groups = X25519MLKEM768/secp384r1
```

使用斜線時，如果用戶端宣告支援混合式、但只送出 P-384 的 share，伺服器會要求混合式的 share。若使用冒號，伺服器則可以接受那個傳統的 share。對於使用 OpenSSL 的伺服器，請參閱 [NGINX 設定指令](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_conf_command)或 [Apache mod_ssl](https://httpd.apache.org/docs/2.4/mod/mod_ssl.html#sslopensslconfcmd)。請檢查伺服器使用的 OpenSSL 版本，並同時測試支援混合式的用戶端與僅支援 P-384 的用戶端。也要測試只提供已淘汰群組（單獨的 X25519、P-256 或 X448）的用戶端，並驗證沒有 PSK 的全新 TLS 1.3 握手會失敗（[RFC 9846 第 4.2.1 節](https://www.rfc-editor.org/rfc/rfc9846.html#section-4.2.1)）。請升級以支援混合式交換，或者在可接受傳統交換時只設定 P-384。

在需要後量子機密性的地方，請強制使用 TLS 1.3 並只使用混合式群組，並驗證僅支援傳統方式的用戶端會失敗。停用早期資料（0-RTT）。停用工作階段恢復，或使切換前的票證（ticket）失效，並要求每次恢復的握手都提供全新的混合式金鑰 share。請明確測試被恢復的連線：[僅使用 PSK 的恢復](https://www.rfc-editor.org/rfc/rfc9846.html#section-4.3.9)會跳過全新的金鑰交換。

### 停用壓縮

應停用 TLS 壓縮，以防範一個（暱稱為 [CRIME](https://threatpost.com/crime-attack-uses-compression-ratio-tls-requests-side-channel-hijack-secure-sessions-091312/77006/) 的）漏洞，該漏洞可能讓攻擊者還原出工作階段 cookie 等敏感資訊。

基於這個原因，TLS v1.3 中不提供 TLS 壓縮。

### 小心 TLS 1.3 的早期資料（0-RTT）

TLS 1.3 讓恢復工作階段的用戶端可以在其第一個傳輸（flight）中送出應用程式資料，稱為早期資料（early data）或 0-RTT。與連線的其餘部分不同，早期資料並不受跨連線重放的保護（[RFC 8446 第 2.3 節](https://www.rfc-editor.org/rfc/rfc8446.html#section-2.3)、[第 8 節](https://www.rfc-editor.org/rfc/rfc8446.html#section-8)），因此攔截到它的攻擊者可以再次送出，帶有副作用的請求就可能被執行兩次。

- 除非需要降低延遲，否則請保持早期資料為停用。例如，nginx 的 [`ssl_early_data`](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_early_data) 預設為關閉。
- 除非知道更多資訊，用戶端在早期資料中只會送出 `GET` 等[安全方法](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.1)（[RFC 8470 第 4 節](https://www.rfc-editor.org/rfc/rfc8470.html#section-4)），因此主要的防禦是確保安全方法沒有副作用。會改變狀態的 `GET`，例如登出或確認連結，就是重放可以觸發的東西。
- 如果某些請求重放並不安全，請在早期資料中以 [`425 Too Early`](https://www.rfc-editor.org/rfc/rfc8470.html#section-5.2) 拒絕它們，讓用戶端在握手完成後重試。在 TLS 終止於代理伺服器或 CDN 的情況下，請確保它加上 [`Early-Data: 1`](https://www.rfc-editor.org/rfc/rfc8470.html#section-5.1) 標頭，使應用程式能判斷哪些請求是以早期資料到達的。

這只能防止早期資料在 TLS 層被重放。它無法防範攻擊者或用戶端在握手之後重送完整的請求，這仍然需要應用層的控制，例如冪等性金鑰（idempotency keys）。

### 修補密碼學函式庫

除了 SSL 與 TLS 協定本身的漏洞之外，SSL 與 TLS 函式庫過去也有大量的漏洞，其中以 [Heartbleed](https://heartbleed.com) 最為人所知。因此，務必確保這些函式庫隨時更新到最新的安全修補程式。

### 測試伺服器設定

在強化伺服器之後，應測試其設定。[OWASP 測試指南中關於 SSL/TLS 測試的章節](https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/09-Testing_for_Weak_Cryptography/01-Testing_for_Weak_Transport_Layer_Security)包含更多關於測試的資訊。

有許多線上工具可用來快速驗證伺服器的設定，包括：

- [SSL Labs Server Test](https://www.ssllabs.com/ssltest)
- [CryptCheck](https://cryptcheck.fr/)
- [Hardenize](https://www.hardenize.com/)
- [ImmuniWeb](https://www.immuniweb.com/ssl/)
- [Observatory by Mozilla](https://observatory.mozilla.org)
- [Scanigma](https://scanigma.com)
- [Stellastra](https://stellastra.com/tls-cipher-suite-check)
- [OWASP PurpleTeam](https://purpleteam-labs.com/) `cloud`

此外，也有一些可離線使用的工具：

- [O-Saft - OWASP SSL advanced forensic tool](https://wiki.owasp.org/index.php/O-Saft)
- [CipherScan](https://github.com/mozilla/cipherscan)
- [CryptoLyzer](https://gitlab.com/coroner/cryptolyzer)
- [SSLScan - Fast SSL Scanner](https://github.com/rbsec/sslscan)
- [SSLyze](https://github.com/nabla-c0d3/sslyze)
- [testssl.sh - Testing any TLS/SSL encryption](https://testssl.sh)
- [tls-scan](https://github.com/prbinu/tls-scan)
- [OWASP PurpleTeam](https://purpleteam-labs.com/) `local`

## 憑證

### 使用強金鑰並保護它們

替換 P-256 的伺服器與雙向 TLS（mutual TLS）用戶端金鑰。對於傳統的端點憑證，請使用 ECDSA P-384 或至少 2048 位元的 RSA。要檢查整條鏈中的憑證授權單位（CA）金鑰。[Chrome 計畫在 2027 年 3 月 15 日起，不再信任包含 P-256 CA 金鑰的憑證鏈](https://blog.google/security/keeping-https-connections-safe-in-chrome/)，即使葉憑證使用的是其他演算法。請在該日期之前取得替換用的憑證鏈。

混合式金鑰交換保護的是工作階段金鑰。憑證驗證仍取決於對等端的握手簽章與經過驗證的憑證鏈。依據 [NIST IR 8547 表 2](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf)，RSA 與 ECDSA 簽章在 2030 年之後棄用，並在 2035 年之後不允許使用。在私有 PKI 中，隨著對等端逐漸支援，請規劃採用 [ML-DSA 憑證](https://www.rfc-editor.org/rfc/rfc9881.html)。對於公開網站，請跟隨你的 CA 與瀏覽器的驗證推出計畫，包括 Chrome 計畫中的 Merkle Tree Certificates。

私鑰也應使用檔案系統權限，以及其他技術與管理上的控制措施，保護其免於未經授權的存取。

### 使用強的密碼學雜湊演算法

憑證應使用 SHA-256 作為雜湊演算法，而不是較舊的 MD5 與 SHA-1 演算法。這些較舊的演算法有多項密碼學弱點，也不受現代瀏覽器信任。

### 使用正確的網域名稱

憑證的網域名稱（或主體，subject）必須與出示該憑證之伺服器的完整合格名稱相符。過去這是儲存在憑證的 `commonName`（CN）屬性中。然而，現代版本的 Chrome 會忽略 CN 屬性，並要求 FQDN 位於 `subjectAlternativeName`（SAN）屬性中。基於相容性的理由，憑證應在 CN 中放主要的 FQDN，並在 SAN 中放完整的 FQDN 清單。

此外，在建立憑證時，應考慮下列事項：

- 考慮是否也應包含「www」子網域。
- 不要包含非合格（non-qualified）的主機名稱。
- 不要包含 IP 位址。
- 不要在對外的憑證上包含內部網域名稱。
    - 如果伺服器可同時透過內部與外部的 FQDN 存取，請為它設定多張憑證。

### 謹慎考慮使用萬用字元憑證

萬用字元憑證可能很方便，但它們違反[最小權限原則](https://wiki.owasp.org/index.php/Least_privilege)，因為單一憑證對某個網域的所有子網域都有效（例如 *.example.org）。當多個系統共用一張萬用字元憑證時，該憑證的私鑰遭洩漏的可能性會增加，因為金鑰可能存在於多個系統上。此外，這把金鑰的價值也大幅提高，使它成為更具吸引力的攻擊目標。

使用萬用字元憑證所涉及的問題很複雜，網路上也有[各種](https://blog.sean-wright.com/wildcard-certs-not-quite-the-star/)其他[討論](https://gist.github.com/joepie91/7e5cad8c0726fd6a5e90360a754fc568)。

在對使用萬用字元憑證進行風險評估時，應考慮下列面向：

- 只在確實有需要時才使用萬用字元憑證，而不是為了方便。
    - 可考慮改用 [ACME](https://en.wikipedia.org/wiki/Automated_Certificate_Management_Environment)，讓系統自動請求並更新它們自己的憑證。
- 絕不要對不同信任等級的系統使用萬用字元憑證。
    - 兩台 VPN 閘道可以共用一張萬用字元憑證。
    - 一個網頁應用程式的多個實例可以共用一張憑證。
    - VPN 閘道與公開的網頁伺服器**不應**共用萬用字元憑證。
    - 公開的網頁伺服器與內部伺服器**不應**共用萬用字元憑證。
- 考慮使用執行 TLS 終止的反向代理伺服器，使萬用字元的私鑰只存在於單一系統上。
- 應維護一份共用某張憑證的所有系統清單，以便在憑證到期或遭洩漏時能全部更新。
- 藉由為子網域（例如 `*.foo.example.org`）或另一個獨立網域簽發憑證，來限制萬用字元憑證的範圍。

### 為應用程式的使用者群選用適當的憑證授權單位

為了獲得使用者的信任，憑證必須由受信任的憑證授權單位（CA）簽署。對於面向網際網路的應用程式，這應是作業系統與瀏覽器廣為人知且自動信任的 CA 之一。

[LetsEncrypt](https://letsencrypt.org) CA 提供免費的網域驗證 SSL 憑證，所有主要瀏覽器都信任它。因此，請考慮向 CA 購買憑證是否真有任何好處。

對於內部應用程式，可以使用內部 CA。這表示憑證的 FQDN 不會被暴露（無論是對外部 CA，或是在憑證透明度清單中公開）。然而，該憑證只會被已匯入並信任用於簽署它們之內部 CA 憑證的使用者所信任。

### 使用 CAA 記錄限制哪些 CA 可以簽發憑證

憑證授權單位授權（Certification Authority Authorization，CAA）DNS 記錄可用來定義哪些 CA 被允許為某個網域簽發憑證。記錄中包含一份 CA 清單，任何不在清單中的 CA 都應拒絕為該網域簽發憑證。這有助於防止攻擊者透過信譽較差的 CA 取得該網域的未經授權憑證。當它套用到所有子網域時，從管理角度來看也很有用，因為可以限制管理員或開發者能使用哪些 CA，並防止他們取得未經授權的萬用字元憑證。

### 規劃較短的憑證有效期並自動化更新

公開受信任的 TLS 憑證之最長有效期正在縮短。[CA/Browser Forum 基準要求 §6.3.2](https://cabforum.org/working-groups/server/baseline-requirements/documents/CA-Browser-Forum-TLS-BR-2.3.0.pdf) 規定，在 2026-03-15 當天或之後簽發的訂閱者憑證上限為 200 天，2027-03-15 起為 100 天，2029-03-15 起為 47 天。Chrome 要求其根憑證存放區中的 CA 遵循基準要求（[Chrome 根憑證計畫政策 §1.1.1](https://googlechrome.github.io/chromerootprogram/crp/policy/#111-baseline-requirements)），並預期日常的簽發與更新，除了組織驗證（Organization Validated，OV）與延伸驗證（Extended Validation，EV）憑證的身分檢查之外，不需要人工介入（[§1.3.3.1](https://googlechrome.github.io/chromerootprogram/crp/policy/#1331-automation-support)）。

在這樣的有效期下，手動更新很容易出錯，因此：

- 自動化簽發與更新，例如使用 [ACME](https://www.rfc-editor.org/rfc/rfc8555.html)，並對即將到期的憑證發出警示。
- 確保每個服務在不需手動步驟的情況下重新載入已更新的憑證，並保存一份使用某張憑證的所有系統清單。

關於憑證更新與自動化輪替，請參閱 [Key Management Cheat Sheet](Key_Management_Cheat_Sheet.md#cryptoperiods-and-rotation)。

### 考慮憑證的驗證類型

憑證有不同的驗證類型。驗證是憑證授權單位（CA）用來確保你被允許擁有該憑證的流程，這是一種授權。[CA/Browser Forum](https://cabforum.org/working-groups/server/baseline-requirements/documents/) 是一個由 CA 與瀏覽器供應商，以及其他關心網頁安全的人組成的組織。他們依據驗證類型制定 CA 必須遵循的規則。基本的驗證稱為網域驗證（Domain Validated，DV）。所有公開簽發的憑證都必須經過網域驗證。這個流程涉及對憑證中所請求之名稱或端點的控制權進行實際的證明。這通常涉及在 DNS、對官方電子郵件位址，或對將取得該憑證的端點進行挑戰與回應。

組織驗證（Organization Validated，OV）憑證在憑證主體中包含申請者的組織資訊。例如：C = GB, ST = Manchester, **O = Sectigo Limited**, CN = sectigo.com。取得 OV 憑證的流程，需要透過能向 CA 證明他們確實在與正確公司交談的方式，與申請公司進行官方聯繫。

延伸驗證（Extended Validation，EV）憑證除了所有 DV 與 OV 的驗證之外，還提供更高層級的驗證。這實際上可以看成是「這個網站確實由 Example Company Inc. 營運」與「這個網域確實是 example.org」之間的差別。[最新的延伸驗證指引](https://cabforum.org/working-groups/server/extended-validation/guidelines/)

過去這些在瀏覽器中的顯示方式不同，通常會在網址列顯示公司名稱或綠色圖示或背景。然而，自 2019 年起，已沒有任何主流瀏覽器這樣顯示 EV 狀態，因為它們認為 EV 憑證並未提供任何額外的保護。（[Chromium](https://groups.google.com/a/chromium.org/forum/m/#!msg/security-dev/h1bTcoTpfeI/jUTk1z7VAAAJ) 涵蓋 Chrome、Edge、Brave 與 Opera。[Firefox](https://groups.google.com/forum/m/?fromgroups&hl=en#!topic/firefox-dev/6wAg_PpnlY4) [Safari](https://cabforum.org/2018/06/06/minutes-of-the-f2f-44-meeting-in-london-england-6-7-june-2018/#apple-root-program-update)）

由於所有瀏覽器與 TLS 堆疊都不會區分 DV、OV 與 EV 憑證，就安全性而言它們實際上是相同的。攻擊者只需要達到對網域有實際控制的程度，就能取得非法的憑證。攻擊者為了取得 OV 或 EV 憑證所做的額外工作，絲毫不會增加事件的範圍。事實上，那些行為很可能意味著會被偵測到。取得 OV 與 EV 憑證所帶來的額外麻煩，可能造成可用性風險，因此在使用它們時應考慮到這一點。

## 應用程式

### 所有頁面都使用 TLS

所有頁面都應使用 TLS，而不只是登入頁面等被視為敏感的頁面。如果有任何頁面不強制使用 TLS，這些頁面可能讓攻擊者有機會嗅探工作階段權杖等敏感資訊，或在回應中注入惡意的 JavaScript，對使用者進行其他攻擊。

對於面向公眾的應用程式，可以讓網頁伺服器在連接埠 80 監聽未加密的 HTTP 連線，然後立即以永久重新導向（HTTP 301）將它們轉走，以便為手動輸入網域名稱的使用者提供較好的體驗。接著應搭配 [HTTP Strict Transport Security（HSTS）](#use-http-strict-transport-security) 標頭，防止他們日後透過 HTTP 存取該網站。

僅供 API 使用的端點應完全停用 HTTP，只支援加密的連線。當無法做到時，API 端點應讓透過未加密 HTTP 連線發出的請求失敗，而不是重新導向它們。

### 不要混用 TLS 與非 TLS 內容

透過 TLS 提供的頁面，不應包含任何透過未加密 HTTP 載入的資源（例如 JavaScript 或 CSS）檔案。這些未加密的資源可能讓攻擊者嗅探工作階段 cookie，或在頁面中注入惡意程式碼。現代瀏覽器也會阻擋在安全頁面中透過未加密 HTTP 載入主動內容（active content）的嘗試。

### 使用「Secure」cookie

所有 cookie 都必須標示「[Secure](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies#Secure_and_HttpOnly_cookies)」屬性。這會指示瀏覽器只透過加密的 HTTPS 連線送出它們。即使網站不在 HTTP 上監聽，這也很重要，因為執行主動中間人攻擊的攻擊者，可以將使用者重新導向到透過 HTTP 提供的偽造網頁伺服器，以竊取其 cookie。

此外，你必須為 cookie 使用 `__Secure-` 前綴，以確保中間人無法透過純 HTTP 修改該 cookie。這類攻擊舉例來說，可被用於工作階段固定（session fixation）攻擊。

### 防止快取敏感資料

雖然 TLS 在資料傳輸期間提供保護，但一旦資料抵達發出請求的系統，它就不再提供任何保護。因此，這些資訊可能被儲存在使用者瀏覽器的快取中，或被任何設定為執行 TLS 解密的攔截代理伺服器儲存。

在回應中回傳敏感資料時，應使用 HTTP 標頭指示瀏覽器與任何代理伺服器不要快取這些資訊，以免它被儲存或回傳給其他使用者。對於現代的 HTTP/1.1+ 用戶端與中介者，單一標頭就足夠了：

```text
Cache-Control: no-store
```

`no-store` 是最強的快取指令：它禁止共用與私有快取儲存回應的任何部分。舊式的組合 `Cache-Control: no-cache, no-store, must-revalidate` 加上 `Pragma: no-cache` 與 `Expires: 0`，只有在必須支援 HTTP/1.1 之前的快取時才需要（在 2024 年以後實際上已過時），而在現代堆疊上，它並不提供比 `no-store` 更多的保護。請注意，`Cache-Control` 管理的是 HTTP 快取；它並不控制瀏覽器是否把 cookie 存在其 cookie 儲存區中，那是由 cookie 屬性（`Max-Age`、`Expires`、`Session`）控制的。

如果你還需要在登出時清除已快取在用戶端的資料，請另外送出 [`Clear-Site-Data`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Clear-Site-Data)（例如 `Clear-Site-Data: "cache", "cookies", "storage"`）。

### 使用 HTTP Strict Transport Security

HTTP Strict Transport Security（HSTS）會指示使用者的瀏覽器一律透過 HTTPS 請求該網站，也會防止使用者略過憑證警告。關於實作 HSTS 的進一步資訊，請參閱 [HTTP Strict Transport Security Cheat Sheet](HTTP_Strict_Transport_Security_Cheat_Sheet.md)。

### 用戶端憑證與雙向 TLS

典型的 TLS 連線只驗證伺服器，而雙向 TLS（mutual TLS，mTLS）還會使用用戶端憑證及其私鑰的證明來驗證用戶端。在 TLS 1.3 中，這項證明會透過 [CertificateVerify](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4.3) 綁定到握手紀錄（transcript）。這種[通道綁定（channel binding）](https://pages.nist.gov/800-63-4/sp800-63b/authenticators/#verifimpers)可防止中介者將用戶端的驗證轉送到另一條通往合法伺服器的 TLS 連線上。

TLS 提供[其端點之間的機密性](https://www.rfc-editor.org/rfc/rfc8446.html#section-1)；mTLS 並不會使資料對於用戶端所接受其伺服器憑證的 TLS 端點保密。如果用戶端接受了攻擊者針對目標網域的憑證，即使用戶端使用了憑證，攻擊者仍可以讀取送往該端點的應用程式資料。請獨立驗證伺服器的身分與信任設定；對於需要進一步限制伺服器信任的應用程式，請參閱[公開金鑰釘選](#public-key-pinning)。

挑戰與考量

用戶端憑證因為幾項挑戰，很少用於公開系統：

- 簽發與管理用戶端憑證涉及相當可觀的管理負擔。
- 非技術背景的使用者可能覺得安裝用戶端憑證很困難。
- 組織的 TLS 解密做法，可能導致用戶端憑證驗證（mTLS 的關鍵元件）失敗。

儘管有這些挑戰，對於高價值的應用程式或 API，仍應考慮使用用戶端憑證與 mTLS，特別是在使用者具備技術能力或屬於同一組織的情況下。

### 公開金鑰釘選

公開金鑰釘選（public key pinning）可用來保證伺服器的憑證不僅有效且受信任，而且與預期用於該伺服器的憑證相符。這可以防範攻擊者透過利用驗證流程中的弱點、入侵受信任的憑證授權單位，或擁有用戶端的管理存取權而取得有效憑證。

公開金鑰釘選是透過 HTTP 公開金鑰釘選（HTTP Public Key Pinning，HPKP）標準加入瀏覽器的。然而，由於一些問題，它後來已被棄用，不再被建議，也[不再被現代瀏覽器支援](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Public-Key-Pins)。

不過，公開金鑰釘選對行動應用程式、厚用戶端（thick client）與伺服器對伺服器的通訊仍可提供安全效益。這在 [Pinning Cheat Sheet](Pinning_Cheat_Sheet.md) 中有更詳細的討論。

## 參考資料

- [RFC 10024: Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3](https://www.rfc-editor.org/rfc/rfc10024.html)
- [TLS Reference: Server-Side TLS](https://docs.tlsref.org/server-side-tls.html)
- [SP 800-52 Rev. 2 Guidelines for the Selection, Configuration, and Use of Transport Layer Security (TLS) Implementations](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-52r2.pdf)
