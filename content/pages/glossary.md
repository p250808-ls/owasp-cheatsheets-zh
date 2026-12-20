# 資安名詞表

讀導讀時遇到看不懂的詞，先來這裡查。依主題分組，每個詞都附白話說明。

## 基本概念

| 名詞 | 英文 | 白話說明 |
|---|---|---|
| 機密性 | Confidentiality | 不該看的人看不到。例：別人看不到你的病歷。 |
| 完整性 | Integrity | 資料沒被偷改。例：轉帳金額不會被中途改掉。 |
| 可用性 | Availability | 需要時用得到。例：購物網站在雙 11 不會掛掉。 |
| 漏洞 | Vulnerability | 系統裡可以被利用的弱點，像是沒鎖好的窗戶。 |
| 威脅 | Threat | 可能造成傷害的人或事件，像是小偷。 |
| 風險 | Risk | 威脅利用漏洞造成損失的可能性 × 損失大小。 |
| 攻擊面 | Attack Surface | 系統所有對外開放、可能被攻擊的入口總和。 |
| 縱深防禦 | Defense in Depth | 多層防護，一層被突破還有下一層，像洋蔥。 |
| 最小權限 | Least Privilege | 只給剛好夠用的權限，不多給。 |
| 預設拒絕 | Deny by Default | 沒有明確允許的，一律拒絕。 |
| 威脅建模 | Threat Modeling | 在設計時有系統地想「哪裡會被攻擊、怎麼防」。 |
| 零信任 | Zero Trust | 不因為「在公司內網」就信任，每次都要驗證。 |

## 身分與權限

| 名詞 | 英文 | 白話說明 |
|---|---|---|
| 身分驗證 | Authentication（AuthN） | 確認「你是誰」，例如輸入帳密登入。 |
| 授權 | Authorization（AuthZ） | 確認「你能做什麼」，例如一般會員不能進後台。 |
| 多因素驗證 | MFA / 2FA | 除了密碼還要第二種證明，例如手機驗證碼。 |
| Passkey | Passkey | 用手機或電腦的指紋／臉部辨識取代密碼的登入方式。 |
| 工作階段 | Session | 登入後伺服器記得「你已經登入」的機制。 |
| 雜湊 | Hash | 把資料變成固定長度的「指紋」，不能反推回原文。密碼應該存雜湊。 |
| 加鹽 | Salt | 雜湊前加一段隨機值，讓相同密碼的雜湊不同。 |
| 撞庫 | Credential Stuffing | 拿別的網站外洩的帳密來你的網站試登入。 |
| 暴力破解 | Brute Force | 一個一個猜密碼。 |
| OAuth | OAuth 2.0 | 「用 Google 帳號登入」背後的授權標準。 |
| JWT | JSON Web Token | 一種把登入資訊打包並簽章的通行證格式。 |
| IDOR | Insecure Direct Object Reference | 改網址裡的編號（例如 `/order/123` → `/order/124`）就看到別人的資料。 |
| 權限提升 | Privilege Escalation | 一般使用者想辦法拿到管理員權限。 |

## 常見攻擊

| 名詞 | 英文 | 白話說明 |
|---|---|---|
| 注入攻擊 | Injection | 把指令偽裝成資料塞進系統，讓系統誤執行。 |
| SQL 注入 | SQL Injection | 在輸入框打入資料庫指令，偷看或竄改資料庫。 |
| 跨站腳本 | XSS（Cross-Site Scripting） | 把惡意 JavaScript 塞進網頁，在別人的瀏覽器上執行。 |
| 跨站請求偽造 | CSRF | 騙已登入的使用者的瀏覽器，偷偷送出他沒打算送的請求。 |
| 點擊劫持 | Clickjacking | 用透明圖層蓋住真按鈕，騙你點下去。 |
| 伺服器端請求偽造 | SSRF | 騙伺服器去連它不該連的內部網址。 |
| 路徑穿越 | Path Traversal | 用 `../` 跳出允許的資料夾，讀到系統檔案。 |
| 反序列化攻擊 | Insecure Deserialization | 傳入特製的資料物件，讓程式還原時執行惡意程式碼。 |
| XXE | XML External Entity | 利用 XML 解析功能讀取伺服器檔案。 |
| 阻斷服務 | DoS / DDoS | 用大量請求把服務塞爆，讓正常使用者無法使用。 |
| 釣魚 | Phishing | 假冒可信對象騙人輸入密碼或點連結。 |
| 提示注入 | Prompt Injection | 在給 AI 的內容裡藏指令，讓 AI 做出不該做的事。 |
| 供應鏈攻擊 | Supply Chain Attack | 不直接攻擊你，而是在你用的套件、工具裡下毒。 |

## 防護技術

| 名詞 | 英文 | 白話說明 |
|---|---|---|
| 輸入驗證 | Input Validation | 檢查進來的資料格式對不對，例如電話只能是數字。 |
| 輸出編碼 | Output Encoding | 顯示資料前把特殊字元轉成安全形式，防 XSS。 |
| 參數化查詢 | Parameterized Query | 資料和 SQL 指令分開送，防 SQL 注入。 |
| 白名單 | Allowlist | 只允許清單上的東西，其餘拒絕（比黑名單安全）。 |
| CSP | Content Security Policy | 告訴瀏覽器「這個網頁只能載入哪些來源的程式」。 |
| CORS | Cross-Origin Resource Sharing | 控制哪些其他網站可以用 JavaScript 讀你的 API。 |
| HTTPS / TLS | HTTPS / TLS | 網路傳輸加密，防止中途被偷看或竄改。 |
| HSTS | HTTP Strict Transport Security | 要求瀏覽器以後一律用 HTTPS 連線。 |
| WAF | Web Application Firewall | 擋在網站前面過濾惡意請求的防火牆。 |
| 速率限制 | Rate Limiting | 限制同一來源一段時間內的請求次數。 |
| 機密管理 | Secrets Management | 安全保管密碼、API 金鑰等機密，不寫死在程式裡。 |
| SBOM | Software Bill of Materials | 軟體的「成分表」，列出用了哪些套件與版本。 |
| 虛擬修補 | Virtual Patching | 還來不及改程式時，先在外層（如 WAF）擋住攻擊。 |
