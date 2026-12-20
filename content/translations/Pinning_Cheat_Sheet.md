# 憑證釘選（Pinning）Cheat Sheet

## 簡介

Pinning Cheat Sheet 是實作公開金鑰釘選（public key pinning）的技術指南。在行為者可能懷有惡意、授予信任本身就是一種負擔的敵對環境中，它提供清楚、簡單、可付諸行動的指引，用來保護通訊通道。

**注意：** 要釘選的是憑證公開金鑰的雜湊值，而不是整張憑證。憑證在每次更新時都會改變，因此釘選整張憑證會導致每次都必須更新用戶端或 App。只要伺服器沿用同一組金鑰對，公開金鑰釘選就能在憑證更新後繼續有效；而釘選簽發者 CA 的公開金鑰，甚至在末端金鑰（leaf key）更換後仍然有效。如何選擇，請參閱[應該釘選什麼](#what-should-be-pinned)。

## 問題是什麼

關於基本的 TLS 設定，請參閱 [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。

使用者期望他們的通訊通道是安全的，但有些通道可能達不到這項期望。如果誤用以憑證為基礎的信任，以 TLS 等廣為人知的協定建立的通道也可能遭受中間人（Machine-in-the-Middle，MITM）攻擊。惡意攻擊有兩種形式：

1. 攻擊者能夠取得以受害網站名義、經詐騙方式簽發或偽造、且鏈結到受信任憑證授權單位（CA）的數位憑證；
2. 攻擊者能夠將由攻擊者控制的 CA 放入用戶端的信任儲存區（trust store）。

對於後一種問題，能夠更新信任儲存區的攻擊者，也就有權限改變行動應用程式的運作方式，可能使釘選失效。

多年來，憑證授權單位與瀏覽器社群已透過[憑證透明度（Certificate Transparency）、CAA 記錄與 CA/Browser Forum 基準需求](https://community.owasp.org/controls/Certificate_and_Public_Key_Pinning)，大幅降低了這項風險。因此，詐騙簽發或偽造的憑證不太可能出現，但一旦發生這類攻擊，所有連到受害網站的 TLS 連線都可能被攔截。釘選能針對你的應用程式所釘選的主機，防範這種殘餘風險。

## 什麼是釘選

釘選是將主機與其*預期的* X.509 公開金鑰建立關聯的過程。一旦得知或看過某主機的公開金鑰，該公開金鑰就會與該主機建立關聯，也就是被「釘選」到該主機。如果可接受的公開金鑰不只一個，這組可接受的金鑰稱為*釘選集（pinset）*，伺服器的公開金鑰必須符合其中之一。

**注意：** 釘選也會帶來風險，因為被釘選的公開金鑰必須在 App 中持續維護。[改用另一家 CA 會使釘選了憑證的 App 在未收到用戶端軟體更新的情況下，無法連線到伺服器。](https://developer.android.com/privacy-and-security/security-ssl#Pinning) 釘選不符，等於對你自己的使用者群發動阻斷服務（denial of service）。因此，釘選需要成熟的金鑰管理，以及能在舊釘選集失效前就發布新釘選集的發版流程。如果釘選並未對應任何重大威脅，你就是在沒有安全效益的情況下增加可用性風險。

### 何時進行釘選

多數 App 應該依賴預設的 TLS 驗證並避免釘選，正如 [Android 的釘選指引](https://developer.android.com/privacy-and-security/security-ssl#Pinning)與 [Apple 的身分釘選指引](https://developer.apple.com/news/?id=g9ejcf8y)所建議的。[OWASP 的釘選指引](https://community.owasp.org/controls/Certificate_and_Public_Key_Pinning)建議只在面對特定威脅，且你同時掌控用戶端與伺服器時，才考慮釘選。

### 何時加入釘選

在開發階段將釘選值隨應用程式一起發布。Android 的 Network Security Configuration 與 iOS 的 App Transport Security 都是這樣運作，而且以*帶外（out-of-band）*方式*預先載入*公開金鑰，意味著網路上的攻擊者無法汙染釘選值。

另有兩種替代做法，但不建議採用：首次使用即信任（Trust On First Use，TOFU），它會釘選首次連線時看到的任何金鑰，因此如果該次連線已被攔截，就毫無保護；以及在執行階段透過未釘選的通道更新釘選值，這會重新引入釘選原本要防範的攻擊。這兩種做法也都需要自訂驗證程式碼，而不是使用下文建議的平台機制。

### 何時不要釘選？

- 如果你無法同時掌控連線的用戶端與伺服器端，就不要釘選。
- 如果你無法安全地更新釘選集，就不要釘選。對行動 App 而言，安全的途徑是透過 App 商店發版。
- 如果你無法在目前的釘選值失效前，將更新發布給使用者，就不要釘選。備援釘選（backup pin）能為你爭取時間，但不能免除擁有可運作之發版流程的需求。
- 如果你無法在末端金鑰與簽發 CA 金鑰上線之前事先得知它們的公開金鑰，就不要釘選。
- 不要在網頁應用程式中釘選。瀏覽器已移除 HTTP Public Key Pinning，因此沒有受支援的機制。釘選適用於你自己建置並自行更新的原生用戶端。

### 何時套用例外

如果你任職的組織實施「出口過濾（egress filtering）」作為資料外洩防護（DLP）策略的一部分，你很可能會遇到*攔截代理（Interception Proxy）*。我們喜歡把這類東西稱為**「好的」壞行為者**（相對於**「壞的」壞行為者**），因為兩者都會破壞端對端安全，而我們無法區分它們。在這種情況下，**不要**主動提議將攔截代理加入允許清單，因為這會破壞你的安全目標。應在風險接受（Risk Acceptance）部門的人**指示**你這麼做之後，才將攔截代理的公開金鑰加入你的釘選集。

### 如何釘選

在平台的網路安全設定中宣告釘選集，而不是寫在應用程式程式碼裡。在 Android 上是 Network Security Configuration 檔案，在 iOS 上是 `Info.plist` 中的 App Transport Security 設定。對於經由平台標準網路堆疊的流量，系統會在每次握手時，依據釘選集檢查伺服器的憑證鏈，並在不符時使連線失敗，App 中不需要任何回呼（callback）或自訂信任程式碼。繞過該堆疊的流量（例如較低層級的網路 API 或內附的第三方 TLS 函式庫）不在涵蓋範圍內，需要明確的驗證程式碼。請參閱下方的[範例](#examples-of-pinning)。

### 應該釘選什麼

決定要釘選根 CA（root CA）、中繼 CA（intermediate CA），還是末端公開金鑰（leaf public key）。

- 釘選**根 CA** 會將信任範圍從裝置信任儲存區中的所有 CA 縮減到一個，而且是最能容忍金鑰輪替的選項，因為根金鑰的壽命比所有中繼與末端金鑰都長。代價是 App 仍會信任該根 CA 及其中繼 CA 曾經簽發的每一張憑證。對於你自己營運的私有 CA，這通常是正確的釘選對象。
- 釘選特定的**簽發 CA 或中繼 CA** 會進一步縮小信任範圍，但應用程式仍會信任該 CA 或其子 CA 簽發的任何其他憑證，而不只是為你的應用程式準備的那些。Apple 的[身分釘選（Identity Pinning）](https://developer.apple.com/news/?id=g9ejcf8y)指引建議釘選中繼或根憑證中的 CA 公開金鑰，而不是伺服器金鑰，讓伺服器能在同一 CA 之下更換憑證而無須更新 App，並建議釘選多把金鑰以取得備援。
- 釘選**末端公開金鑰**能提供最強的保證，確保 App 只與其設計對象的主機通訊，但每次更新憑證而更換金鑰對時，它都會失效。除非你掌控金鑰輪替，否則請將其視為每次更新都會出問題，並在輪替之前先釘選替換用的末端金鑰。備援的 CA 釘選只有在憑證鏈中任何一把被釘選的金鑰相符就足夠時才有效，如 [Android 的 pin set](https://developer.android.com/privacy-and-security/security-config#CertificatePinning)，而且這時它會接受該主機透過該 CA 的任何有效憑證鏈。

在依賴中繼釘選之前，請先查看你的 CA 所公布的憑證鏈政策。公開 CA 會輪替中繼憑證，而且 [Let's Encrypt](https://letsencrypt.org/certificates/) 聲明它可能在不預先通知的情況下，隨時開始從其備用中繼憑證簽發，因此請將所有使用中與備用的中繼憑證都納入釘選集，或改為釘選根憑證。

**建議：** 以一把 CA 公開金鑰（中繼或根）作為主要身分釘選，並至少搭配一個備援 CA 釘選。CA 釘選在憑證更新後仍然有效，這就是 Apple 建議採用它們的原因；代價是你仍然信任該 CA 簽發的所有憑證。只有在你掌控金鑰輪替，且需要將主機限制在特定末端金鑰時，才使用末端釘選。絕不要只發布單一釘選值。

只要有至少兩個 CA 釘選，當某個中繼憑證被淘汰或末端金鑰變更時，App 在你發布含新釘選值的更新之前仍可正常運作。備援會稍微擴大信任範圍，這是避免讓你的 App 變成磚塊的代價。

要釘選公開金鑰，請釘選 `SubjectPublicKeyInfo` 的 SHA-256 雜湊值。這是 [Android 的 Network Security Configuration](https://developer.android.com/privacy-and-security/security-config#CertificatePinning)、[Apple 的 `NSPinnedDomains`](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nspinneddomains) 與第三方網路函式庫所期望的格式，也與 [RFC 7469](https://datatracker.ietf.org/doc/html/rfc7469) 定義的釘選格式相符。

如果被釘選的末端或 CA 公開金鑰使用 P-256，請在切換憑證鏈之前，先為實際的替換金鑰發布備援釘選。改用 [ML-DSA](https://www.rfc-editor.org/rfc/rfc9881.html) 或[複合式 ML-DSA（composite ML-DSA）](https://www.rfc-editor.org/rfc/rfc10073.html)也會改變 SubjectPublicKeyInfo（SPKI）釘選值。請在已部署的用戶端上測試新的憑證鏈與釘選值。切換完成後，移除已淘汰的 P-256 釘選值以及任何對應的 App 專屬信任錨（trust anchor）。並驗證用戶端會拒絕已淘汰的憑證鏈。

## 釘選範例

本節涵蓋 Android、iOS、.NET、OpenSSL 與 Electron 上的公開金鑰釘選。為求簡潔，省略了程式碼；僅標示各平台的重點。

應避免從頭自行實作釘選驗證，因為實作錯誤極有可能發生，且通常會導致嚴重的漏洞。Android 與 iOS 提供宣告式機制，因此對於經由其標準網路堆疊的流量，不需要驗證程式碼。其他情況都需要少量程式碼；請保持精簡，並讓平台預設的憑證鏈驗證先執行。

### Android

自 Android 7.0（API level 24）起，實作釘選的首選方式是 [Network Security Configuration](https://developer.android.com/privacy-and-security/security-config)，這是一個宣告式 XML 檔案，不需要 App 程式碼就能套用到所有由框架管理的流量。它不適用於原生程式碼，也不適用於使用自訂 `TrustManager` 的連線，而且標記為 `overridePins="true"` 的憑證來源會繞過釘選。

在 [`<pin-set>` 元素](https://developer.android.com/privacy-and-security/security-config#CertificatePinning)中宣告釘選值。Android 的指引是[納入多個備援釘選、至少一把完全由你掌控的金鑰，以及夠短的到期期間](https://developer.android.com/privacy-and-security/security-ssl#Pinning)。在 `expiration` 日期之後，釘選不再被強制執行，這能讓從未更新的 App 繼續運作，但也會移除保護，因此請將該日期視為發版的截止期限。

自訂 `TrustManager` 或 OkHttp 的 `CertificatePinner` 等程式化的替代方案，在 [MASTG-KNOW-0015: Certificate Pinning](https://mas.owasp.org/MASTG/knowledge/android/MASVS-NETWORK/MASTG-KNOW-0015/) 中有說明。請優先使用 Network Security Configuration，MASTG 稱之為首選且建議的做法。

要驗證釘選是否確實被強制執行，請依 [MASTG-TECH-0012: Bypassing Certificate Pinning](https://mas.owasp.org/MASTG/techniques/android/MASTG-TECH-0012/) 所述，嘗試繞過它。[MASWE-0028: Insecure Identity Pinning](https://mas.owasp.org/MASWE/MASVS-NETWORK/MASWE-0028/) 列出了 Android 的相關測試案例。

### iOS

在 iOS 14 及更新版本上，請在 `Info.plist` 的 [App Transport Security（ATS）](https://developer.apple.com/documentation/security/preventing-insecure-network-connections)設定中，以 [`NSPinnedDomains`](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nspinneddomains) 宣告釘選值。每個網域可採用 `NSPinnedCAIdentities`、`NSPinnedLeafIdentities`，或兩者並用，各自存放 SPKI SHA-256 雜湊值；如果兩者都指定，ATS 要求每個類別都要有相符者，因此請以另一把末端金鑰（而非 CA 釘選）作為末端釘選的備援。Apple 建議除非有特定的法規或威脅模型理由，否則不要釘選，並建議釘選 CA 公開金鑰並搭配備援，而不是單一末端金鑰。請參閱文章 ["Identity Pinning: How to configure server certificates for your app"](https://developer.apple.com/news/?id=g9ejcf8y)。

對於透過 URL Loading System（例如 `URLSession`）建立的所有連線，請優先使用 ATS 釘選：它是宣告式的、可稽核的，並由系統強制執行。不要在其之上於 `URLSessionDelegate` 中再加入自訂的伺服器信任評估；那樣容易出錯，而且相較於正確設定的 `NSPinnedDomains` 項目，並不提供任何額外保護。有兩項限制。`NSPinnedDomains` 沒有到期日，因此輪替必須靠 App 更新來管理；而且 [ATS 釘選僅適用於 URL Loading System](https://mas.owasp.org/MASTG/knowledge/ios/MASVS-NETWORK/MASTG-KNOW-0072/)；它不涵蓋 Network framework、`CFNetwork`、BSD socket、內附的第三方 TLS 函式庫，或無法編輯宿主 App 之 `Info.plist` 的 SDK。這類 SDK 可以在自己的 session delegate 中，以 [TrustKit](https://github.com/datatheorem/TrustKit) 等有持續維護的函式庫（以程式碼設定）檢查釘選，而不是手寫 `SecTrust` 評估。TrustKit 的自動模式只會對 `NSURLSession` 與 `NSURLConnection` 的 delegate 進行 swizzling，因此對於上述較低層級的堆疊，請先讓所使用的 TLS 堆疊驗證憑證鏈與主機名稱，然後要求已驗證的憑證鏈中有符合的釘選值。請將自訂驗證限縮在需要它的程式碼中。

要驗證釘選是否確實被強制執行，請依 [MASTG-TECH-0064: Bypassing Certificate Pinning](https://mas.owasp.org/MASTG/techniques/ios/MASTG-TECH-0064/) 所述，嘗試繞過它。[MASWE-0028: Insecure Identity Pinning](https://mas.owasp.org/MASWE/MASVS-NETWORK/MASWE-0028/) 列出了 iOS 的相關測試案例。

### .NET

.NET 沒有宣告式的釘選機制。[`ServicePointManager`](https://learn.microsoft.com/en-us/dotnet/api/system.net.servicepointmanager) 已過時，其設定不再影響 `HttpClient` 或 `SslStream`，因此不要使用它。請改為對 `HttpClient` 設定 [`HttpClientHandler.ServerCertificateCustomValidationCallback`](https://learn.microsoft.com/en-us/dotnet/api/system.net.http.httpclienthandler.servercertificatecustomvalidationcallback)，或對 `SslStream` 設定 [`SslClientAuthenticationOptions.RemoteCertificateValidationCallback`](https://learn.microsoft.com/en-us/dotnet/api/system.net.security.sslclientauthenticationoptions.remotecertificatevalidationcallback)。在回呼中，只有在預設驗證沒有回報任何政策錯誤，**而且**回呼之 `X509Chain` 中某張憑證的 SPKI 雜湊值符合你的釘選集時，才接受該連線。絕不要使用回呼來抑制政策錯誤。

### OpenSSL

OpenSSL 沒有宣告式的釘選機制。在握手之前，以 `SSL_VERIFY_PEER` 啟用[對等端驗證（peer verification）](https://docs.openssl.org/master/man3/SSL_CTX_set_verify/)，並以 [`SSL_set1_host()`](https://docs.openssl.org/master/man3/SSL_set1_host/) 設定預期的主機名稱。傳入非空的名稱，且只有在該呼叫回傳 1 時才繼續；空的名稱會停用此檢查。OpenSSL 4.0 已棄用該函式，改以 `SSL_set1_dnsname()` 與 `SSL_set1_ipaddr()` 取代。

握手之後，要求 [`SSL_get_verify_result()`](https://docs.openssl.org/master/man3/SSL_get_verify_result/) 回傳 `X509_V_OK`，且 [`SSL_get0_peer_certificate()`](https://docs.openssl.org/master/man3/SSL_get_peer_certificate/) 回傳非 NULL 的憑證，因為光是 `X509_V_OK` 並不能證明對等端已通過驗證。接著要求由 `SSL_get0_verified_chain()` 取得的[已驗證憑證鏈](https://docs.openssl.org/master/man3/SSL_get_peer_cert_chain/)中，某個 SPKI 雜湊值符合你的釘選集。絕不要將釘選值拿來比對由 `SSL_get_peer_cert_chain()` 取得的未驗證憑證鏈。恢復的工作階段（resumed session）沒有已驗證的憑證鏈，因此不要對已釘選的主機恢復工作階段。如果任何檢查失敗，請在傳送應用程式資料之前關閉連線。

### Electron

Electron 沒有宣告式的釘選機制。請以 [`ses.setCertificateVerifyProc(proc)`](https://www.electronjs.org/docs/latest/api/session#sessetcertificateverifyprocproc) 驗證伺服器憑證，Electron 會在該 session 中的每次伺服器憑證驗證時呼叫它。它不涵蓋透過 Node.js API 發出的請求，那些請求使用 [Node.js 自己的 HTTP 堆疊](https://www.electronjs.org/docs/latest/api/net#netfetchinput-init)。在回呼中，只有在 Chromium 自己的驗證成功，**而且**已驗證憑證鏈中的某個 SPKI 雜湊值符合你的釘選集時，才接受該憑證。請從 `request.validatedCertificate` 開始，逐一走訪每個 [`issuerCert`](https://www.electronjs.org/docs/latest/api/structures/certificate)，並對憑證 PEM `data` 中的公開金鑰計算雜湊，而不是使用其 `fingerprint`。相符時呼叫 `callback(-3)`，讓 Chromium 自己的結果生效；不符時呼叫 `callback(-2)`。絕不要呼叫 `callback(0)`：它不論 Chromium 的結果為何都會接受該憑證，並停用憑證透明度（Certificate Transparency）驗證。Chromium 可能會對憑證所涵蓋的另一個主機名稱[重複使用 HTTP/2 或 HTTP/3 連線](https://chromium.googlesource.com/chromium/src/+/main/net/spdy/spdy_session.cc)，而不會針對該主機名稱呼叫你的程序。請為每個被釘選的主機提供各自獨立的 Electron `session`，只將該 session 用於該主機，並讓其程序以 `callback(-2)` 拒絕所有其他主機名稱。

## 參考資料

- [Android: Network security configuration](https://developer.android.com/privacy-and-security/security-config)
- [Apple: NSPinnedDomains (App Transport Security)](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nspinneddomains)
- [OWASP MASWE-0028: Insecure Identity Pinning](https://mas.owasp.org/MASWE/MASVS-NETWORK/MASWE-0028/)
