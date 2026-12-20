# 驗證模式 Cheat Sheet

## 簡介

驗證（authentication）可以在系統架構的不同層級強制執行。本 Cheat Sheet 比較主要的模式、各模式中驗證發生的位置，以及這對信任邊界的意義：

- **服務層級（Service-Level）：** 每個服務自行驗證身分，或將驗證委派給與其緊密耦合的代理。
- **邊緣層級（Edge-Level）：** 驗證集中在系統邊界的共用元件中。
- **網路層（節點層級，Network-Layer / Node-Level）：** 在網路層以密碼學方式驗證對等端（peer），對應用程式而言是透明的。

這些模式適用於**外部**行為者（系統外部的最終使用者與用戶端應用程式），也適用於**內部**行為者（服務、其他工作負載，以及它們所執行的節點），不過其機制與信任假設有所不同。大多數系統會分兩個階段進行驗證：

- **主要驗證（Primary authentication）** 驗證憑證並將其連結到已知的身分：密碼、簽署過的挑戰（例如 [WebAuthn 斷言](https://developer.mozilla.org/en-US/docs/Web/API/Web_Authentication_API)），或對內部行為者而言，是機器憑證或工作負載身分（例如 [SPIFFE ID](https://spiffe.io/docs/latest/spiffe-about/overview/)）。
- **驗證證明驗證（Authentication proof verification）** 檢查在主要驗證之後簽發的可重複使用憑據（在應用程式層是工作階段 cookie、權杖或斷言；在較低層則是 TLS 工作階段金鑰或 IPsec 安全關聯），這樣就不必在每個請求上重複進行主要驗證。[NIST SP 800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html#sessmgmt) 將此描述為以工作階段祕密為基礎的工作階段管理。

在這項區別不重要的地方，本 Cheat Sheet 以**驗證資料（authentication data）**統稱兩者。這些模式的差異在於驗證的**對象**（憑證或證明）、驗證發生的**位置**，以及這對系統設計與信任邊界有**哪些**影響。

關於授權，以及在服務之間傳遞已驗證的身分，請參閱[微服務安全 Cheat Sheet](Microservices_Security_Cheat_Sheet.md)，特別是其中的[邊緣層級](Microservices_Security_Cheat_Sheet.md#edge-level-authorization)、[身分傳遞](Microservices_Security_Cheat_Sheet.md#external-entity-identity-propagation)與[服務對服務驗證](Microservices_Security_Cheat_Sheet.md#service-to-service-authentication)等章節。

## 服務層級內嵌驗證

在這個模式中，每個服務自行處理主要驗證：它管理身分與憑證、驗證它們，並實作驗證工作流程，通常使用使用者名稱／密碼或 API 金鑰。所有驗證邏輯與主體資料儲存都在服務內部，使用自訂程式碼或內建函式庫。如果你必須維護這類服務，憑證處理必須遵循[驗證 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)與[密碼儲存 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)。

![Service-Level Embedded Authentication](../assets/Service_Level_Embedded_Authentication.png)

### 優點

- **簡單：** 每個服務都是自足的，不需要外部的驗證基礎架構。
- **客製化自由度：** 驗證行為可以依特定服務的需求調整，不受外部限制。
- **支援外部與內部行為者：** 因為服務控制所有驗證功能，它可以協調不同的驗證情境（內部服務與外部使用者），代價是顯著的複雜度（請參閱下方關於驗證協調的缺點）。

### 缺點

- **不一致：** 各服務之間的驗證行為、憑證儲存與流程各不相同，使系統零碎化、降低使用者體驗，並排除了單一登入（SSO）的可能。
- **安全風險：** 驗證程式碼在各服務間重複，增加了漏洞的風險，也使稽核變得複雜。
- **維護負擔：** 變更驗證方式（例如導入多因素驗證（MFA））需要更新所有受影響的服務。
- **有限的擴充性：** 每個服務管理自己的身分，這無法擴充到大型系統中的服務對服務驗證。
- **有限的可觀察性與治理：** 沒有集中監控，針對某個服務的憑證重複使用、帳號遭入侵或暴力破解攻擊，對其他服務而言仍是不可見的，阻礙了協調的偵測與回應。
- **驗證協調：** 支援多主體（multi-principal）的主體（多種驗證設定、協定串接，以及針對第一方與第三方存取，或外部用戶端與服務對服務呼叫並存等情境的主體專屬變化）會增加顯著的複雜度。
- **外部驗證資料與內部信任假設的耦合：** 對外部用戶端與內部服務使用相同的驗證資料，會增加洩漏與未授權存取的風險。如果內部服務因設定錯誤而暴露，或攻擊者取得內部存取權，洩漏的驗證資料就會授予對敏感資源的存取權。

## 服務層級程式碼中介驗證

這個模式解決了[服務層級內嵌驗證](#service-level-embedded-authentication)的主要限制：零碎的身分管理、重複的憑證儲存，以及缺乏 SSO。服務不再直接驗證憑證。取而代之的是，由外部的身分提供者（Identity Provider，IdP）驗證主體並簽發驗證證明；服務自行驗證這些證明，並擷取身分屬性以處理請求。

![Service-Level Code-Mediated Authentication](../assets/Service_Level_Code_Mediated_Authentication.png)

### 優點

- **支援 SSO：** 身分與憑證生命週期整合在 IdP 中，實現 SSO 並減少重複。
- **較低的安全風險：** 集中式驗證縮小了與憑證處理相關的攻擊面。
- **改善使用者體驗：** 各服務之間有一致的驗證流程與工作階段處理。
- **互通性：** 廣泛採用的協定，如 [OpenID Connect（OIDC）](https://openid.net/specs/openid-connect-core-1_0.html)與 [SAML](https://www.oasis-open.org/standard/saml/)，提供彈性並能與各種 IdP 廣泛整合。
- **客製化自由度：** 服務仍可依特定需求調整驗證行為，例如在 OIDC 等標準不適用的情況下。
- **支援外部與內部行為者：** 與[內嵌模式](#service-level-embedded-authentication)相同，具有相同的協調複雜度。

### 缺點

- **協定處理負擔：** 每個服務都必須實作並維護驗證證明驗證與協定特定行為的邏輯。
- **設定錯誤風險：** 不正確的驗證邏輯，例如缺少到期檢查或不當使用密碼學，可能導致嚴重的安全漏洞。
- **驗證協調：** 與[內嵌模式](#service-level-embedded-authentication)的複雜度相同。
- **外部驗證資料與內部信任假設的耦合：** 與[內嵌模式](#service-level-embedded-authentication)的風險相同。

## 服務層級代理中介驗證

這個模式建立在[前一個模式](#service-level-code-mediated-authentication)之上，但將驗證邏輯從服務中移到與其並列部署為 sidecar 的專用代理。代理位於應用程式前方，與身分提供者（IdP）一起驗證驗證證明，將身分情境注入請求（通常以標頭形式），並在本機將其轉送給服務。

![Service-Level Proxy-Mediated Authentication](../assets/Service_Level_Proxy_Mediated_Authentication.png)

### 優點

- **程式碼中介模式的所有優點：** SSO、集中式憑證處理、一致的使用者體驗，以及以標準為基礎的互通性（請參閱[上文](#service-level-code-mediated-authentication)）。
- **關注點分離：** 將驗證邏輯從應用程式程式碼中移除，簡化服務開發並減少維護工作。
- **一致的行為：** 代理中的身分驗證與協定處理，確保各服務之間行為一致。
- **改善的安全態勢：** 將驗證邏輯整合到專用且強化過的元件中，可降低實作缺陷的風險。
- **驗證協調：** 有些代理支援多種驗證設定，包括協定串接與主體專屬變化，涵蓋第一方與第三方存取，或外部用戶端與內部服務的混合。
- **服務對服務信任的堅實基礎：** 透過工作負載身分實現[零信任（Zero Trust）](https://csrc.nist.gov/pubs/sp/800/207/final)網路，通常以 [SPIFFE/SPIRE](https://spiffe.io/) 實現，它將工作負載身分簽發為 [X.509 憑證](https://www.rfc-editor.org/rfc/rfc5280)，用於服務之間的雙向 TLS（[mTLS](https://www.rfc-editor.org/rfc/rfc8446)）。

### 缺點

- **營運複雜度：** 需要為每個微服務部署並維護額外的元件，資源使用量與成本較高。
- **標頭偽造風險：** 應用程式信任 sidecar 設定的身分標頭，因此任何讓呼叫者能設定這些標頭的途徑，都會產生偽造的身分：用戶端直接連到應用程式連接埠，或代理轉送了它從呼叫者收到的身分標頭。對策：sidecar 必須在注入自己的標頭之前，移除或覆寫所有傳入的身分標頭（例如 Envoy [預設會清理 `x-forwarded-client-cert`](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/headers#x-forwarded-client-cert)）；應用程式必須只接受來自其 sidecar 的流量（綁定到 loopback，或實施只允許 sidecar 連到應用程式連接埠的網路政策）；或者，在無法保證這種隔離的情況下，sidecar 必須以 [HTTP Message Signatures](https://www.rfc-editor.org/rfc/rfc9421) 對注入的標頭簽章，讓應用程式能驗證其來源。請定義一個簽章設定檔（profile），將身分綁定到預期的服務與相關的請求元件。應用程式必須驗證受信任簽署者的簽章，並強制執行新鮮度與重放（replay）檢查。[NIST SP 800-204](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204.pdf)（MS-SS-13）建議對敏感應用程式採用第 3 層網路分段，正是為了對抗呼叫者繞過 sidecar 代理。
- **設定一致性：** 整個服務環境中的所有代理都必須一致地設定；不一致會導致令人困惑的使用者流程或安全漏洞。
- **外部驗證資料與內部信任假設的耦合：** 與[內嵌模式](#service-level-embedded-authentication)的風險相同，因為外部驗證資料仍然要傳到每個服務的 sidecar 進行驗證。

## 邊緣層級驗證

在這個模式中，驗證由系統邊界上的共用元件處理，例如 API 閘道或入口代理（ingress proxy）。此元件在外部用戶端的請求抵達內部服務之前先驗證它們。它搭配身分提供者使用 [OIDC](https://openid.net/specs/openid-connect-core-1_0.html) 或 [SAML](https://www.oasis-open.org/standard/saml/) 進行使用者驗證，驗證 [OAuth 2.0](https://www.rfc-editor.org/rfc/rfc6749) 存取權杖以供 API 存取，或使用 [mTLS](https://www.rfc-editor.org/rfc/rfc8446) 進行以憑證為基礎的用戶端驗證。它會將已驗證的身分資訊（通常透過標頭）傳遞給下游服務。

![Edge-Level Authentication](../assets/Edge_Level_Authentication.png)

這將驗證整合到單一的執行點，並移除各服務自行處理驗證的需要。它對應於 [NIST SP 800-207（零信任架構）](https://csrc.nist.gov/pubs/sp/800/207/final)中所述政策執行點的閘道或入口網站（portal）部署位置。

### 優點

- **改善一致性：** 驗證在單一入口點統一執行，減少零碎化與設定漂移，並改善可稽核性。
- **簡化服務邏輯：** 內部服務不必實作驗證，可專注於授權與業務功能。
- **更快的服務導入：** 新服務依賴現有的驗證基礎架構，只需最少的額外設定。
- **與協定無關的身分傳遞：** 邊緣只驗證一次外部驗證資料，並以受信任、與實作無關的格式將身分傳遞給內部服務：新簽發的 [JSON Web Token（JWT）](https://www.rfc-editor.org/rfc/rfc7519)、以 [HTTP Message Signatures](https://www.rfc-editor.org/rfc/rfc9421) 保護的標頭，或簽署過的專有結構。與每個服務或其 sidecar 都必須接收並驗證外部驗證資料的服務層級模式不同，內部服務只會看到內部的表示形式。

### 缺點

- **有限的粒度：** 細粒度或針對各端點的驗證政策（例如升級驗證，step-up authentication）較難實作，且視邊緣代理的能力而定，可能需要與下游服務協調。
- **身分傳遞的挑戰：** 安全且可靠地傳遞身分情境（例如透過標頭），需要嚴格的驗證，以及邊緣與內部服務之間明確的信任模型。請使用上述其中一種受保護的格式，並讓內部服務驗證簽章，拒絕缺少身分情境或未簽署的請求。
- **單點故障：** 入口代理或閘道在大多數架構中本來就是核心元件，但在邊緣進行驗證，使它成為安全基礎架構的關鍵部分。設定錯誤或遭入侵，會影響整個系統驗證決策的完整性。
- **不適用於服務對服務驗證：** 邊緣層級驗證只涵蓋傳入的外部請求。內部服務對服務的呼叫需要自己的機制，而任何能直接連到服務的元件都會完全繞過閘道；[NIST SP 800-204](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204.pdf)（MS-SS-2）建議採用雙向驗證，以防止這類直接的匿名連線。讓內部流量經過邊緣在技術上是可行的，但會造成嚴重的效能瓶頸。

## 網路層（節點層級）驗證

這個模式在[網路層](https://en.wikipedia.org/wiki/Network_layer)（第 3 層）、作業系統核心內，使用附屬於節點或主機而非應用程式的密碼學身分來驗證對等端。實作是建立在 [IPsec](https://www.rfc-editor.org/rfc/rfc6071) 或 [WireGuard](https://www.wireguard.com/) 之上：對等端的身分綁定到設定在每個節點上的金鑰，且每個封包都經過密碼學驗證。執行對應用程式是透明的，這使它成為保護工作負載之間流量的良好補充，但不能取代應用程式層的驗證。

在流量機密性重要的情況下，請為每一組對等端配對加入隨機的預先共用金鑰（pre-shared key），疊加在 [WireGuard 的 Curve25519 交握](https://www.wireguard.com/protocol/)上。獨立分發它、保護它並輪替它。它所增加的機密性取決於它是否保持祕密。對等端身分仍使用 Curve25519 金鑰，本系列[不建議單獨使用](Post_Quantum_Cryptography_Cheat_Sheet.md#stage-2-prioritize-migration-work)它。當應用程式需要獨立的身分時，請另外驗證它們。對於 IPsec，請檢查兩個網際網路金鑰交換（Internet Key Exchange，IKE）對等端是否支援後量子密碼學，並驗證協商出的金鑰交換。

![Network-Layer (Node-Level) Authentication](../assets/Network_Layer_Authentication.png)

### 優點

- **對應用程式透明：** 服務不需要驗證邏輯；核心對所有流量強制執行對等端身分。
- **與協定無關：** 適用於所有流量類型，而不只是 HTTP。
- **低負擔：** 核心實作與輕量的交握使延遲保持在低水準，同時在節點之間提供強力的隔離。
- **提供節點（主機）身分：** 每個節點持有自己的金鑰材料，且每個封包都經過驗證，這能抵禦網路層的偽造與重放，並支援節點之間的[零信任](https://csrc.nist.gov/pubs/sp/800/207/final)分段。

### 缺點

- **不適用於應用程式層級（第 7 層）驗證：** 身分屬於節點或主機，而不是個別使用者、外部用戶端，或（通常）個別工作負載。節點上的每個工作負載共用該節點的身分，且無法傳達使用者專屬的屬性。
- **有限的可觀察性：** 監控僅限於連線層級的資料（來源與目的地節點），無法洞察應用程式內由使用者驅動的動作。
- **基礎架構複雜度：** 需要穩健的自動化來進行金鑰與身分管理，以及 OS 或核心層級的政策執行（例如透過 [eBPF](https://ebpf.io/)）。

## 營運與安全考量

這些模式的主要差異在於驗證在*哪裡*以及*如何*執行，但它們對營運與授權也有重大影響。選擇模式歸結為在開發彈性、營運投入與風險承受度之間取得平衡。

### 營運考量

| 模式                             | 設定與實作負擔                        | 營運負擔                | 可觀察性範圍               |
| -------------------------------- | ------------------------------------- | ----------------------- | -------------------------- |
| **服務層級內嵌**                 | 高                                    | 高                      | 應用程式專屬               |
| **服務層級程式碼中介**           | 中                                    | 中                      | IdP + 應用程式專屬         |
| **服務層級代理中介**             | 中                                    | 高（基礎架構成本）      | 代理 + 應用程式            |
| **邊緣層級**                     | 低                                    | 低                      | 集中式（代理）             |
| **網路層（節點層級）**           | 低至中                                | 高（基礎架構複雜度）    | 僅限網路層級               |

採用去中心化驗證的模式（如[服務層級內嵌驗證](#service-level-embedded-authentication)），通常會因為不一致、重複的設定與監控複雜度而產生更多營運負擔。集中式模式減少了重複，但會引入基礎架構相依性，並需要具韌性的設計。

### 安全考量

當驗證邏輯與憑證直接在應用程式程式碼中處理時，安全風險會大幅增加。集中式執行，不論是在 IdP、在邊緣，還是在核心中，都能限制暴露面、強制更強的邊界，並降低設定錯誤的風險。然而，必須防止信任洩漏，因為它會直接破壞最小權限原則。這不僅取決於驗證發生的位置，也取決於身分資訊如何在下游傳遞與驗證。如果沒有可信賴、防竄改的傳遞，即使一開始的驗證很強，也可能被破壞，削弱信任邊界以及系統做出可靠授權決策的能力。[身分傳遞模式 Cheat Sheet](Identity_Propagation_Patterns_Cheat_Sheet.md)比較了轉送、權杖交換與受信任的內部斷言，包括它們的驗證需求與限制。

**注意：** 在實作任何這些模式時，權杖竊取、重放防護、工作階段生命週期與重新驗證都至關重要。這些內容涵蓋於[驗證 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)與[工作階段管理 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)中。

## 建議

- **在邊緣驗證外部行為者。** 如 [NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) 與 [NIST SP 800-204](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204.pdf)（MS-SS-2）所述，將外部驗證集中在閘道或入口代理。必要時，將不同的驗證機制正規化為簽署過的內部斷言。只將外部存取權杖轉送給其[預期的接收者](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.3)，並在每個接收服務上進行必要的驗證與證明；否則請交換它，或簽發適當的內部斷言。這些需求請參閱[身分傳遞模式](Identity_Propagation_Patterns_Cheat_Sheet.md)。
- **以代理中介的 mTLS 與工作負載身分驗證內部服務呼叫。** 為每個工作負載賦予自己的密碼學身分，例如透過 [SPIFFE](https://spiffe.io/docs/latest/spiffe-about/overview/) 簽發的 X.509 SVID，並讓 sidecar 在每個服務對服務的連線上，以 [TLS](https://www.rfc-editor.org/rfc/rfc8446) 用戶端憑證強制執行雙向驗證，如 NIST SP 800-204（MS-SS-4）所建議。另請參閱[用戶端憑證與雙向 TLS](Transport_Layer_Security_Cheat_Sheet.md#client-certificates-and-mutual-tls)。
- **不要在新系統中內嵌驗證。** 服務層級內嵌驗證會使身分零碎化、重複憑證儲存，並排除 SSO。請將它保留給你無法更動的舊式程式碼，即使如此也要遵循[驗證 Cheat Sheet](Authentication_Cheat_Sheet.md)。
- **將網路層（節點層級）驗證視為傳輸層的補充，絕不是唯一的控制措施。** 它驗證的是節點，而不是使用者或工作負載，且 [NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) 明確指出，單憑網路位置並不代表信任。請將它與邊緣層級或代理中介驗證結合；NIST SP 800-204（MS-SS-13）同樣將第 3 層分段定位為服務網格（service mesh）控制措施的補充。

## 參考資料

- [NIST SP 800-204: Security Strategies for Microservices-Based Application Systems](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204.pdf)
- [NIST SP 800-207: Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)
