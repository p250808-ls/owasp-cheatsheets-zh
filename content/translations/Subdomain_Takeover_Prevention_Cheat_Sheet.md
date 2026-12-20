# 子網域接管預防 Cheat Sheet

## 簡介

子網域接管（subdomain takeover）是一種漏洞，發生在 DNS 記錄（通常是 CNAME）指向某個已被取消佈建或不再存在的雲端資源或第三方服務時。攻擊者可以宣告取得（claim）這個孤立的資源，並在受害者的子網域上提供任意內容。

這個漏洞一直是漏洞賞金計畫中最常被回報的發現之一。儘管它已被充分了解，卻依然普遍，因為它本質上是營運面的問題：團隊在啟用服務時會建立 DNS 記錄，但很少有流程能在服務停用時清理它們。

其影響遠不只是顯示一個被竄改的頁面。控制子網域的攻擊者可以：

- **竊取**範圍涵蓋父網域的**工作階段 cookie**（例如，設定在 `.example.com` 的 cookie 會被送到 `attacker-controlled.example.com`）
- **繞過**信任萬用字元子網域（`*.example.com`）的**內容安全政策（Content Security Policy）**規則
- 在組織的使用者與客戶已經信任的網域上，**架設具說服力的釣魚頁面**
- **入侵 OAuth 與 SSO 流程**，只要子網域被列入有效重新導向 URI 的白名單
- 從使用 HTTP 或電子郵件進行網域驗證的憑證授權單位，為該子網域**取得有效的 TLS 憑證**
- 若涉及 MX 記錄，**接收寄給該子網域的電子郵件**，進而能對第三方服務進行密碼重設或帳號驗證

本 cheat sheet 為開發者、DevOps 工程師與基礎架構團隊提供實務指引，以預防子網域接管、在攻擊者之前偵測懸空（dangling）記錄，並在發現時有效因應。

## 子網域接管如何運作

### 基本機制

1. 某組織建立一筆 DNS 記錄：`blog.example.com CNAME example-blog.herokuapp.com`
2. 該 Heroku 應用程式在 `blog.example.com` 上提供內容
3. 幾個月後，團隊停用該 Heroku 應用程式，但忘了移除 DNS 記錄
4. CNAME 仍指向 `example-blog.herokuapp.com`，而它已不存在
5. 攻擊者建立一個名為 `example-blog` 的新 Heroku 應用程式，並宣告取得該主機名稱
6. 攻擊者現在控制了 `blog.example.com` 上提供的內容

### 為何一再發生

根本原因幾乎總是基礎設施佈建與 DNS 管理之間的脫節：

- **雲端資源是暫時的，DNS 記錄卻是持久的。** 團隊經常啟用與拆除服務，但除非明確管理，否則 DNS 記錄往往會不斷累積。
- **不同團隊負責不同部分。** 建立雲端資源的團隊可能沒有 DNS 管理的存取權，而管理 DNS 的團隊可能不知道該資源已被移除。
- **資源與 DNS 之間沒有自動化的連結。** 大多數組織沒有機制可偵測 DNS 目標何時不再存在。
- **影子 IT 與被遺忘的概念驗證。** 開發者為了測試或展示而建立臨時子網域，之後卻從不清理。
- **併購與重組。** 從被收購公司承接的 DNS 區域往往清冊不完整，而原本的基礎設施負責人也已不在。

### 有風險的記錄類型

- **CNAME 記錄**是最常見的途徑。如果正規名稱（canonical name）解析到一個可以被宣告取得的服務，就可能被接管。
- 指向已釋放 IP 位址的 **A 記錄**，如果該 IP 被重新分配且攻擊者取得了它，就可能有漏洞。這在雲端環境中很常見，因為彈性 IP 會被釋放回供應商的 IP 池。
- 將子網域委派給第三方 DNS 供應商的 **NS 記錄**特別危險。如果在該 DNS 供應商的帳號被關閉，任何建立新帳號的人都有可能宣告取得被委派的區域，並控制該子網域下的所有記錄。
- 指向已取消佈建之郵件服務的 **MX 記錄**，可能讓攻擊者接收該子網域的電子郵件。除了攔截密碼重設郵件之外，這還會造成更嚴重的攻擊：大多數憑證授權單位接受使用像 `admin@subdomain.example.com` 這類位址的電子郵件式網域驗證（DV）。控制 MX 記錄的攻擊者可以完成 DV 挑戰並取得該子網域合法的 TLS 憑證，進而實現無痕的 HTTPS 釣魚或中間人攻擊。

## 雲端供應商漏洞參考

並非所有雲端服務都同樣容易受到攻擊。關鍵因素在於該服務是否允許新客戶宣告取得先前使用過的主機名稱或資源名稱。此表只是一個快照；雲端供應商會持續更新其政策，因此請務必對照由社群維護的 [can-i-take-over-xyz](https://github.com/EdOverflow/can-i-take-over-xyz) 儲存庫，確認目前的行為。

### 高風險：資源被移除時可能被接管

| 供應商／服務 | 易受攻擊的資源 | 指標（CNAME 目標） | 接管機制 |
|---|---|---|---|
| AWS S3（網站託管） | S3 儲存貯體（bucket） | `*.s3.amazonaws.com`, `*.s3-website-*.amazonaws.com` | 儲存貯體名稱在所有 AWS 帳號之間是全域唯一的。如果儲存貯體被刪除，任何 AWS 帳號都能以相同名稱重新建立它，並在該 CNAME 上提供內容。 |
| AWS Elastic Beanstalk | 環境 | `*.elasticbeanstalk.com` | 環境的 CNAME 是全域唯一的，並在環境終止時釋放。攻擊者可以建立具有相同 CNAME 前綴的新環境。 |
| Azure App Service | Web 應用程式 | `*.azurewebsites.net` | 應用程式名稱是全域唯一的。刪除後，任何 Azure 租用戶都能以相同名稱建立新的應用程式。Azure 提供[網域驗證機制](https://learn.microsoft.com/en-us/azure/app-service/app-service-web-tutorial-custom-domain)來緩解此問題；請參閱預防策略。 |
| Azure Traffic Manager | 設定檔 | `*.trafficmanager.net` | 設定檔名稱是全域唯一的，刪除後可被重新取得。 |
| Azure CDN | 端點 | `*.azureedge.net` | 端點名稱是全域唯一的。被刪除的端點名稱可被另一個租用戶註冊。 |
| GitHub Pages（自訂網域） | 未驗證的自訂網域 | `*.github.io` | 當網域在其儲存庫被刪除或 Pages 被停用後仍指向 GitHub Pages，且該網域未經驗證時，就可能發生接管。[帳號或組織的網域驗證](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages)可防止其他 GitHub 使用者發布到已驗證的網域及其第一層子網域。 |
| Heroku | 應用程式 | `*.herokuapp.com` | 應用程式名稱是全域唯一的，並在應用程式刪除時釋放。任何 Heroku 帳號都能宣告取得該名稱。 |
| Shopify | 商店 | `shops.myshopify.com` | 自訂網域的關聯可被任何 Shopify 商店宣告取得。 |
| Netlify | 網站 | `*.netlify.app`, `*.netlify.com` | 網站名稱在刪除後可被重新取得。 |
| Fastly | CDN 服務 | `*.fastly.net`, `*.global.ssl.fastly.net` | 擁有 Fastly 帳號的攻擊者可以把受害者的網域加入自己的 Fastly 服務設定。 |
| Zendesk | 支援入口網站 | `*.zendesk.com` | 支援入口網站的子網域名稱可被新的 Zendesk 帳號重新取得。 |
| Cargo Collective | 作品集 | `*.cargocollective.com` | 作品集名稱可被重新取得。 |
| Tumblr | 部落格 | `*.tumblr.com` | 部落格被刪除時，自訂網域的關聯會被釋放。 |

### 條件式風險：在特定情況下可能被接管

| 供應商／服務 | 條件 | 細節 |
|---|---|---|
| AWS CloudFront | 單憑懸空的 DNS 並不能確定可被宣告取得 | 新增替代網域名稱時，需要附上涵蓋該名稱、受信任且有效的 TLS 憑證。[CloudFront 會檢查憑證的主體別名（subject alternative name）](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/CNAMEs.html)。請確認這些先決條件，而不是把已刪除的 distribution 視為足以證明可被接管，並移除過期的 DNS 記錄。 |
| AWS Route 53（NS 委派） | NS 委派到已刪除的託管區域 | 如果子網域的 NS 記錄委派給已被刪除的 Route 53 託管區域，攻擊者可以為同一子網域建立新的託管區域，並可能取得相同的 NS 伺服器指派，實際上就控制了該子網域的所有 DNS 記錄。 |
| Google Cloud Storage | 儲存貯體已刪除 | GCS 儲存貯體名稱是全域唯一的，刪除後可被重新取得。Google 對儲存貯體的建立設有速率限制，也可能暫時保留最近被刪除的名稱，但這並非有文件記載的安全保證，不應作為防護依賴。停用 GCS 儲存貯體時，請移除 DNS 記錄。 |
| Cloudflare | 錯誤設定的 SaaS 設定 | 標準的 Cloudflare 使用方式要求透過名稱伺服器委派來驗證網域擁有權。不過，Cloudflare for SaaS（自訂主機名稱）的設定應使用[自訂主機名稱驗證](https://developers.cloudflare.com/cloudflare-for-platforms/cloudflare-for-saas/security/certificate-management/)功能，以防止主機名稱宣告衝突。 |

### 用於偵測的服務指紋

在掃描潛在的子網域接管時，請留意這些獨特的錯誤回應，它們表示後端資源已不存在：

| 服務 | 錯誤回應模式 |
|---|---|
| AWS S3 | `NoSuchBucket`, `The specified bucket does not exist` |
| GitHub Pages | `There isn't a GitHub Pages site here.` |
| Heroku | `No such app`, `herokucdn.com/error-pages/no-such-app.html` |
| Azure App Service | `*.azurewebsites.net` 上的 `404 Web Site not found` |
| Shopify | `Sorry, this shop is currently unavailable.` |
| Netlify | `Not Found - Request ID:` |
| Fastly | `Fastly error: unknown domain:` |
| Zendesk | `Help Center Closed` |

## 預防策略

### 1. 在停用期間管理 DNS 記錄的生命週期

停用服務時，正確的操作順序是：

1. 在子網域上**重新導向或提供維護頁面**，避免過渡期間出現失效連結並造成使用者困惑
2. **更新或移除**指向該資源的 **DNS 記錄**
3. **等待 DNS 傳播**（至少等一個 TTL 的時間，通常為 300 至 3600 秒）
4. **然後再停用雲端資源**

常見的錯誤是把這些步驟顛倒：先刪除雲端資源，這會立即產生一個可被接管的空窗期，直到有人注意到那筆懸空記錄為止。

實務上，若該子網域被其他頁面連結、被使用者加入書籤，或被搜尋引擎索引，立即刪除 DNS 記錄可能造成中斷。把該記錄指向一台會回傳 HTTP 重新導向到主網域、或只顯示簡單維護頁面的內部伺服器，是合理的中間步驟，既消除了接管風險，又能在過渡期間保持使用者體驗正常運作。

### 2. 維護與資源擁有者連結的 DNS 清冊

保留一份 DNS 記錄與其所指向的雲端資源之間的文件化對應：

- 每個 CNAME、A 或 NS 記錄解析到**什麼資源**？
- **哪個團隊**擁有該資源？
- 它屬於**哪個專案或服務**？
- 它是**何時**建立的，預計**何時**停用？
- 這個子網域的**業務理由**是什麼？

對小型組織而言，這可以簡單到只是一份試算表，較大的組織則可整合到組態管理資料庫（Configuration Management Database，CMDB）中。關鍵要求是在每次基礎架構變更時都要查閱並更新它。當 DNS 記錄與雲端資源由同一個程式碼庫管理時，Terraform、Pulumi 或 AWS CDK 等基礎架構即程式碼（Infrastructure-as-Code）工具也可以作為一份活的清冊。

### 3. 實作自動化的懸空記錄偵測

定期掃描 DNS 記錄，找出指向不存在資源的項目：

- **排程掃描：** 每天或每週對所有 DNS 記錄執行自動檢查，確認目標仍可解析，且回應的是預期的內容，而不是雲端供應商的錯誤頁面。
- **CI/CD 整合：** 在部署與拆除的管線中加入 DNS 驗證。當服務被移除時，管線應驗證相關的 DNS 記錄也已移除，才將停用標記為完成。
- **DNS 變更監控：** 當建立新的 CNAME 記錄時，以及當目標資源回傳 HTTP 404、NXDOMAIN 或雲端供應商的預設錯誤頁面等錯誤時，發出警示。

用於偵測的開源工具：

- [dnsReaper](https://github.com/punk-security/dnsReaper)：積極維護的子網域接管掃描器，支援 40 種以上的服務指紋，採用基於特徵碼的偵測
- [nuclei](https://github.com/projectdiscovery/nuclei)：通用的漏洞掃描器，有一組專屬的[子網域接管偵測範本](https://github.com/projectdiscovery/nuclei-templates/tree/main/dns)
- [can-i-take-over-xyz](https://github.com/EdOverflow/can-i-take-over-xyz)：由社群維護的參考資料，記錄哪些服務有漏洞、哪些沒有，並附有概念驗證的細節

### 4. 在可用時使用網域驗證

有數家雲端供應商提供網域驗證機制，可防止未經授權的使用者將自訂網域與其帳號關聯。在可用時，這些提供了一道強而有力的防禦層：

- **Azure App Service：** 支援[透過 TXT 記錄的自訂網域驗證](https://learn.microsoft.com/en-us/azure/app-service/app-service-web-tutorial-custom-domain)。新增驗證用的 TXT 記錄（例如 `asuid.subdomain TXT <verification-id>`）會將自訂網域與特定的 Azure 訂閱綁定。即使在停用 App Service 之後，也要保留這筆 TXT 記錄，以防止其他租用戶宣告取得該網域。
- **Google Cloud：** 許多 GCP 服務要求在關聯自訂網域之前，先透過 Google Search Console 或 DNS TXT 記錄進行網域驗證。只要 DNS 記錄存在，就要保留驗證記錄。
- **Cloudflare：** 標準設定要求透過名稱伺服器委派來證明網域擁有權。Cloudflare for SaaS 的設定應使用[自訂主機名稱驗證](https://developers.cloudflare.com/cloudflare-for-platforms/cloudflare-for-saas/security/certificate-management/)功能。
- **GitHub Pages：** 在擁有該網域之帳號或組織的 Pages 設定中驗證網域，並保留驗證用的 TXT 記錄。這保護的是已驗證的網域與其第一層子網域，而不是被萬用字元 DNS 涵蓋的任意更深層名稱；請參閱 [GitHub 的驗證範圍與說明](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages)。
- **AWS CloudFront：** [新增替代網域名稱需要涵蓋該名稱的受信任憑證](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/CNAMEs.html)。已與另一個 distribution 關聯的名稱，無法被加為相同的替代名稱。停用時仍要持續移除過期的 DNS；各個 AWS 服務的保護措施不盡相同。

在沒有網域驗證可用的地方，DNS 記錄本身是唯一的控制。在停用時及時移除它，是唯一可靠的防護。

### 5. 限制萬用字元 DNS 記錄

萬用字元 DNS 記錄（`*.example.com`）特別危險，因為它對任何子網域都會解析，包括那些對應到已不存在之服務的子網域。任何曾存在於該萬用字元之下的服務，都有可能被接管，而組織甚至可能不知道曾使用過哪些子網域。

除非絕對必要，否則避免使用萬用字元記錄。若有需要：

- 盡可能縮小其範圍（例如用 `*.staging.example.com` 而不是 `*.example.com`）
- 搭配反向代理或負載平衡器，維護有效主機名稱的允許清單，並對無法辨識的主機名稱回傳錯誤
- 監控憑證透明度（Certificate Transparency）日誌，留意符合該萬用字元的子網域上是否出現非預期的憑證簽發

### 6. 建立停用檢查清單

建立一份正式的檢查清單，要求團隊在移除任何對外服務時遵循：

- [ ] 找出與該服務相關的所有 DNS 記錄（CNAME、A、MX、NS、TXT）
- [ ] 將 DNS 記錄指向維護頁面或重新導向（若立即移除會造成使用者端的中斷）
- [ ] 移除或更新 DNS 記錄
- [ ] 等待 DNS 傳播（至少一個 TTL 的時間）
- [ ] 停用雲端資源
- [ ] 撤銷或讓為該子網域簽發的任何 SSL/TLS 憑證到期
- [ ] 更新 DNS 清冊文件
- [ ] 從任何 OAuth 重新導向 URI 允許清單、CSP 指令或 CORS 設定中移除該子網域
- [ ] 驗證該子網域不再解析，或不再回傳預期的內容
- [ ] 對該子網域執行接管偵測掃描，確認它無法被宣告取得

### 7. 以適當的安全範圍限縮來降低影響範圍

即使發生子網域接管，也可以藉由適當限縮安全控制的範圍來限制損害：

- **Cookie：** 除非必要，否則不要把工作階段 cookie 的範圍設為父網域（`.example.com`）。建議設定在特定的完整合格子網域（`app.example.com`）上。盡可能使用 `__Host-` cookie 前綴，它會將 cookie 限制在精確的來源（origin）。
- **內容安全政策：** 避免在 CSP 指令中使用 `*.example.com`。請明確列出受信任的子網域。符合 CSP 萬用字元的被接管子網域，會讓攻擊者能夠注入指令碼或外洩資料，而不違反該政策。
- **CORS：** 不要在 `Access-Control-Allow-Origin` 驗證中使用萬用字元子網域模式。請對照明確的受信任來源允許清單進行驗證。
- **OAuth/SSO：** 不要在重新導向 URI 驗證中把整個子網域模式列入白名單。請使用完全比對的重新導向 URI。在 OAuth 重新導向允許清單中被接管的子網域，會導致權杖遭竊。
- **電子郵件（SPF/DKIM/DMARC）：** 如果 SPF 記錄包含符合被接管子網域 IP 的機制，攻擊者就能寄出通過 SPF 驗證、看似源自你的網域的電子郵件。

## 監控與偵測

### 持續的 DNS 監控

實施持續的監控，在攻擊者之前抓出懸空記錄：

- **將 DNS 記錄與實際資源比對。** 對你區域中的每一個 CNAME，驗證目標仍然存在，且回應的是預期的內容，而不是雲端供應商的錯誤頁面。
- **監控服務指紋。** 上方「服務指紋」表中列出的錯誤回應，是資源已被移除但 DNS 記錄仍存在的強烈指標。針對這些模式的自動化掃描應至少每週執行一次。
- **追蹤 DNS 區域的變更。** 使用版本控制的 DNS 管理（例如 Terraform、OctoDNS 或 DNSControl），讓所有記錄的新增與移除都經過審查、核准與記錄。這也能建立稽核軌跡，用來調查懸空記錄是如何產生的。
- **監控憑證透明度日誌。** 使用 [crt.sh](https://crt.sh) 或 [certspotter](https://sslmate.com/certspotter/) 等服務，對你子網域的任何憑證簽發發出警示。為你無法控制的子網域所簽發的非預期憑證，是接管已經發生或正在進行的強烈指標。

### 遭入侵的指標

子網域可能已被接管的跡象：

- 子網域突然提供非預期的內容、停放頁面（parking page），或與預期不同的應用程式
- 該子網域的 SSL/TLS 憑證被簽發給不明的實體或組織（可在憑證透明度日誌中看到）
- 使用者回報看似來自該子網域的釣魚郵件或頁面
- 網頁應用程式防火牆或代理伺服器日誌顯示，該子網域解析到你已知基礎架構範圍之外的 IP 位址
- DMARC 彙總報告顯示有從該子網域寄出、但並非由你的組織發出的電子郵件

## 事件回應

如果發現子網域接管：

1. **立即移除 DNS 記錄。** 這是最快的緩解方式。它會切斷你的網域與攻擊者資源之間的連結。如果無法快速移除該記錄，請將它更新為指向你所控制的 IP 或 CNAME。
2. **撤銷或請求撤銷**在接管期間為該子網域簽發的**任何憑證**。檢查憑證透明度日誌，找出所有已簽發的憑證。
3. **評估影響。** 判斷範圍涵蓋父網域的 cookie 是否可能已被竊取、是否曾提供釣魚內容以及持續多久、是否有任何 OAuth 或 SSO 流程參照了該子網域，以及攻擊者是否可能已接收到該子網域的電子郵件（基於 MX 的接管）。
4. 如果有證據顯示敏感資料已外洩、憑證遭釣魚，或工作階段 cookie 被攔截，要**通知受影響的使用者**。
5. **調查根本原因。** 找出讓懸空記錄得以持續存在的流程缺口，並更新停用程序以防止再次發生。
6. **掃描**組織擁有的**所有 DNS 區域**，找出其他懸空記錄。相同的流程缺口很可能也影響其他子網域。
7. **記錄事件**，包括時間軸、影響評估與改正措施，供內部檢討並改善組織對未來事件的回應。

## 參考資料

- [OWASP WSTG 4.1: Test for Subdomain Takeover](https://owasp.github.io/www-project-web-security-testing-guide/v41/4-Web_Application_Security_Testing/02-Configuration_and_Deployment_Management_Testing/10-Test_for_Subdomain_Takeover)
- [Microsoft: Prevent Dangling DNS Entries and Avoid Subdomain Takeover](https://learn.microsoft.com/en-us/azure/security/fundamentals/subdomain-takeover)
