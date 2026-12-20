# 雲端架構安全 Cheat Sheet

## 簡介

本 Cheat Sheet 將討論在建立與審查雲端架構時，應遵循的常見且必要的安全模式。每一節會涵蓋一項特定的安全準則，或需要考慮的雲端設計決策。本文是針對中大型企業系統撰寫的，因此會討論一些額外的管理負擔元素，這些對較小的組織可能並不必要。

## 風險分析、威脅建模與攻擊面評估

應用程式設計的指引，請參閱[安全產品設計 Cheat Sheet](Secure_Product_Design_Cheat_Sheet.md)。

對任何應用程式架構而言，了解風險與威脅對於適當的安全極為重要。沒有人能把全部預算或心力都投入在安全上，因此適當分配安全資源是必要的。
因此，企業必須執行風險評估、威脅建模活動與攻擊面評估，以識別下列事項：

- 應用程式可能面臨哪些威脅
- 這些威脅實際發展為攻擊的可能性
- 這些攻擊可能鎖定的攻擊面
- 因該攻擊而失去資料或功能所造成的業務衝擊

這些都是適當界定架構安全範圍所必需的。然而，這些主題可以／應該更深入地討論。請使用下方的資源連結做進一步探討，作為一場健全的安全架構對話的一部分。

- [威脅建模 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html)
- [攻擊面分析 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Attack_Surface_Analysis_Cheat_Sheet.html)
- [CISA 網路風險評估](https://www.cisa.gov/sites/default/files/2023-02/22_1201_safecom_guide_to_cybersecurity_risk_assessment_508-r1.pdf)

## 公有與私有元件

### 安全的物件儲存

物件儲存通常有下列幾種存取資料的選項：

- 使用內建的身分與存取管理（IAM）政策存取資源
- 使用以密碼學簽署的 URL 與 HTTP 請求
- 直接以公開儲存的方式存取

#### IAM 存取

這種方法涉及在工具上進行間接存取，例如在短暫或持久的基礎設施上執行的託管或自行管理的服務。請使用工作負載身分或聯邦角色來驗證該服務，由其取得短效憑證，而不是嵌入持久的存取金鑰。例如，對於應用程式存取，[AWS 建議使用來自 IAM 角色或聯邦的臨時憑證](https://docs.aws.amazon.com/IAM/latest/UserGuide/security-creds.html)。將該服務的權限限制在所需的儲存操作與資源。當應用程式有其他可用的使用者介面或資料系統、需要盡可能隱藏儲存系統，或資訊不應／不會被終端使用者看到（中繼資料）時，最適合使用這個方法。它可以與網頁驗證及記錄結合使用，以更好地追蹤與控制對資源的存取。這種做法的主要安全疑慮，是依賴可能含有弱點的已開發程式碼或政策。

|                 優點                 |                       缺點                         |
|:------------------------------------:|:--------------------------------------------------:|
|       無法直接存取資料       |          可能使用範圍過廣的 IAM 政策         |
| 使用者看不到物件儲存 | 遭竊的憑證會暴露其被允許存取的資源 |
|   存取可識別且可記錄   |           憑證可能被寫死           |

這種做法對於敏感的使用者資料是可接受的，但必須遵循嚴謹的程式撰寫與雲端最佳實務，才能適當地保護資料。

#### 簽署的 URL

物件儲存的 URL 簽署，涉及使用某種方法，以靜態或動態方式產生 URL，並以密碼學保證某個實體可以存取儲存中的某項資源。當需要或偏好直接存取特定使用者檔案時，最適合使用此方法，因為沒有檔案傳輸的額外負擔。建議只將這個方法用於不那麼敏感的使用者資料。這個方法可以是安全的，但有明顯的缺點。如果簽署 URL 的產生方式是自訂、動態且可被注入的，則仍可能發生程式碼注入；而且只要有 URL，任何人都可以匿名存取該資源。開發者還必須考慮簽署的 URL 是否該到期以及何時到期，這增加了這種做法的複雜度。

|                    優點                   |                    缺點                   |
|:-----------------------------------------:|:-----------------------------------------:|
|        只能存取單一資源        |              匿名存取             |
| 使用者對物件儲存的可見度極低 |         任何人只要有 URL 就能存取        |
|           檔案傳輸有效率         | 自訂程式碼可能有注入的可能性 |

#### 公開物件儲存

**這不是建議用於資源儲存與散布的方法**，只應該用於公開、非敏感、通用的資源。這種儲存方式會讓威脅行為者對雲端環境有額外的偵察機會，而且任何以此設定儲存、不論時間長短的資料，都必須視為已被公開存取（已洩漏給大眾）。

|                 優點                |                 缺點                 |
|:-----------------------------------:|:------------------------------------:|
| 能有效率存取許多資源  |     任何人都能存取／沒有隱私     |
|       簡單的公開檔案分享      |  可未經驗證存取物件   |
|                                     |  可看到完整的檔案系統    |
|                                     |     意外洩漏儲存的資訊      |

### 帳號與專案隔離

虛擬私有雲（VPC）隔離的是網路流量，而不是雲端控制平面。由於 IAM 權限、加密金鑰、服務配額與管理 API 是在帳號、訂閱或專案層級運作，在多個工作負載之間共用一個帳號，會讓遭入侵的角色得以在各 VPC 之間橫向移動。如 [CISA 雲端安全技術參考架構](https://www.cisa.gov/sites/default/files/publications/Cloud%20Security%20Technical%20Reference%20Architecture.pdf)所述，請將帳號或專案視為主要的爆炸半徑（blast-radius）邊界。

在你的自動化足以治理之前，避免過度分割成每個工作負載一個帳號，因為帳號蔓生與政策漂移事後很難整併。從低管理負擔的基線開始，再逐步擴充：

- 將正式環境與非正式環境及沙箱環境分開，並將集中式稽核日誌與備份保管庫隔離在專用的安全或記錄帳號中。
- 只有在有獨立所有權、法規遵循或資料敏感度邊界，或關鍵的爆炸半徑隔離等理由時，才建立額外的帳號或專案。
- 使用 [AWS 服務控制政策（SCP）](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html)、[Azure 管理群組](https://learn.microsoft.com/en-us/azure/governance/management-groups/overview)搭配 [Azure Policy](https://learn.microsoft.com/en-us/azure/governance/policy/overview)，或 [Google Cloud 資源階層](https://cloud.google.com/resource-manager/docs/cloud-platform-resource-hierarchy)搭配[組織政策](https://cloud.google.com/resource-manager/docs/organization-policy/overview)來強制執行組織護欄，讓帳號管理員無法停用區域限制、公開儲存封鎖、稽核軌跡保護或 root 鎖定等基線。
- 讓正式環境與非正式環境的部署身分在各帳號間保持分離。

另請參閱[工作負載身分聯邦 Cheat Sheet](Workload_Identity_Federation_Cheat_Sheet.md)與[基礎設施即程式碼安全 Cheat Sheet](Infrastructure_as_Code_Security_Cheat_Sheet.md)。

### VPC 與子網路

虛擬私有雲（VPC）與公有／私有網路子網路，讓應用程式及其網路可以被分段為不同的區塊，在雲端系統內增加安全層。與其他私有對公有的取捨不同，成熟的架構很可能會納入大部分或全部這些元件。以下分別說明。

#### VPC

VPC 用於在應用程式內建立網路邊界，其中的元件彼此可以通訊，就像資料中心裡的實體網路一樣。VPC 由若干個子網路組成，包括公有與私有的。VPC 可用於：

- 在帳號或專案內分段網路（將 VPC 與獨立的帳號、訂閱或專案搭配使用，以隔離正式與非正式環境，或不同的管理網域）。
- 將應用程式的大型元件分開到不同的 VPC，使用隔離的網路。
- 在為不同客戶或資料集使用的重複應用程式之間建立區隔。

#### 公有子網路

公有子網路容納會面向網際網路的元件。該子網路會包含網路路由元素，讓子網路內的元件能直接連線到網際網路。一些使用案例包括：

- 面向公眾的資源，例如前端網頁應用程式。
- 應用程式的初始接觸點，例如負載平衡器與路由器。
- 開發者的存取點，例如[堡壘主機（bastion）](https://aws-quickstart.github.io/quickstart-linux-bastion/)（注意，若設計／部署不當，這些可能非常不安全）。

#### 私有子網路

私有子網路容納不應有直接網際網路存取的元件。該子網路很可能包含網路路由，把它連接到公有子網路，以結構化且受保護的方式接收網際網路流量。私有子網路非常適合：

- 資料庫與資料儲存。
- 後端伺服器與相關的檔案系統。
- 任何被認為過於敏感而不適合直接連網際網路的東西。

#### 簡單架構範例

請考慮下方的簡單架構圖。一個 VPC 會容納應用程式的所有元件，但各元素會依其在系統中的角色，位於特定的子網路。與此應用程式互動的正常流程可能如下：

1. 透過某種網際網路閘道、API 閘道或其他面向網際網路的元件存取應用程式。
2. 該閘道連接到公有子網路中的負載平衡器或網頁伺服器。這兩個元件都提供面向公眾的功能，並受到相應的保護。
3. 這些元件接著與其對應的後端夥伴互動，也就是包含在私有 VPC 中的資料庫或後端伺服器。這些連線限制較多，可防止對可能「脆弱」的後端系統的不必要存取。

![VPC Diagram](../assets/Secure_Cloud_Architecture_VPC.png)

*注意：為求簡單並與服務供應商無關，此圖刻意省略了子網路介接的路由與 IAM 元素。*

這個架構可防止較不強化的後端元件，或像資料庫這類風險較高的服務，直接暴露於網際網路。它同時也提供對網際網路的常見公開功能存取，以避免額外的路由負擔。透過專注於入口點的安全並分離功能，把非公開或敏感的資訊放在外部人員較難存取的私有子網路內，可以更容易地保護這個架構。

### 安全群組與工作負載角色範圍界定

私有子網路阻止了直接的網際網路路由，但並不會讓主機變安全。如果攻擊者入侵了你負載平衡器後方的網頁或 API 伺服器，他們就已經在 VPC 內部了。因此，請依暴露程度與工作負載角色，而不是依子網路，來界定安全群組（或雲端防火牆規則）的範圍。

注意那些讓內部主機彼此自由通訊的預設值：[AWS 預設安全群組](https://docs.aws.amazon.com/vpc/latest/userguide/default-security-group.html)、Azure 的 [`AllowVNetInBound`](https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview#allowvnetinbound) 規則，以及 Google Cloud 預設 VPC 中的 [`default-allow-internal`](https://docs.cloud.google.com/firewall/docs/firewalls#more_rules_default_vpc) 規則。有了這類規則，一台遭入侵的伺服器就能連到這些規則所涵蓋的每台主機上的 SSH、RDP 與 SMB。

- 讓面向網際網路的層級位於它們自己的群組，與資料庫和管理主機分開。
- 不要為不需要彼此通訊的網頁或 API 伺服器新增自我參照的允許規則，並覆寫平台預設的內部允許規則。
- 在可能時，透過參照來源安全群組、標籤或服務帳戶，而不是範圍廣泛的 CIDR，來允許各層之間的流量。
- 不要讓正式環境工作負載使用預設群組。在較舊的環境中，收緊規則之前先檢查流量日誌（flow logs）。

另請參閱[網路安全政策](Network_Segmentation_Cheat_Sheet.md#network-security-policy)與[東西向流量檢查](#east-west-traffic-inspection-and-tls-decryption)。

### 雲端 IAM 與預設拒絕（Fail-Closed）的邊界

只要有人在事件回應或快速設定期間附加了範圍廣泛的託管政策，單靠正向允許清單就會變成預設開放（fail open）。請設計雲端身分與存取管理（IAM），讓高風險動作即使之後加入了寬鬆的允許政策，也仍然預設拒絕（fail closed）。

要注意過於寬鬆的內建角色，例如 `*FullAccess`、`Contributor` 或 [Google Cloud 基本角色](https://docs.cloud.google.com/iam/docs/roles-overview#basic)（如 `Owner` 與 `Editor`）。它們把例行的應用程式存取，與資源建立、刪除、金鑰管理或機密讀取綑綁在一起。在疊加細粒度的自訂政策之前，先從高槓桿的護欄開始：

- 針對刪除關鍵資料儲存、備份、稽核日誌或加密金鑰，以及編輯 IAM 政策，設置明確的拒絕護欄（例如 IAM 或資源政策中明確的 `Deny` 陳述式、[Azure Policy 的 `denyAction` 效果](https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-deny-action)，或 [Google Cloud IAM 拒絕政策](https://cloud.google.com/iam/docs/deny-overview)），因為[明確拒絕會凌駕允許](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)。對於委派或高權限角色，請加入 [AWS IAM 權限邊界](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html)，以限制角色可被授予的最大權限。
- 在實際可行時，於正式環境中淘汰範圍廣泛的角色，改用[依工作職能或任務界定範圍的角色](https://learn.microsoft.com/en-us/azure/role-based-access-control/best-practices)，並避免唯讀的疑難排解角色（如 `ReadOnlyAccess` 或 `Reader`）讀取機密或原始憑證。
- 透過基礎設施即程式碼（IaC）管線管理例行的基礎設施變更，並把破壞性（`Delete*`、`Purge*`）或 IAM 變更，限制在需要多因素驗證（MFA）與核准的緊急（break-glass）角色之後。
- 優先使用明確的允許清單，而不是 [`NotAction` 排除](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_notaction.html)，並驗證當缺少情境金鑰時，[政策條件](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html)會預設拒絕（fail closed）。

另請參閱[授權 Cheat Sheet](Authorization_Cheat_Sheet.md)、[工作負載身分聯邦 Cheat Sheet](Workload_Identity_Federation_Cheat_Sheet.md)，以及[基礎設施即程式碼安全 Cheat Sheet](Infrastructure_as_Code_Security_Cheat_Sheet.md)。

## 信任邊界

信任邊界是系統內各元件之間的連線，元件必須在此做出信任決定。換個說法，這個邊界是兩個可能具有不同信任等級的元件相遇的地方。這些邊界的規模可大可小，從給予與應用程式互動之使用者的信任程度，到信任或驗證雲端架構內各程式碼函式或元件之間的特定宣告。不要僅因某個元件位於內部或由同一組織擁有，就授予存取權。[NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) 要求對受保護的資源進行明確的驗證與授權，而不是僅憑網路位置或所有權就給予信任。請在雲端元件之間，以及與終端使用者及其他廠商的連線處，識別這些檢查。

舉例來說，請考慮下方的架構。一個 API 閘道連接到一個運算實例（短暫或持久），而該實例接著存取一個持久儲存資源。另外，還有一台伺服器可以驗證呼叫者的驗證、授權和／或身分。這是 OAuth、IAM 或目錄系統的通用表示，用來控制對這些資源的存取。此外，還有一台短暫（Ephemeral）IAM 伺服器，控制對所儲存資源的存取（使用類似上面 [IAM 存取](#iam-access)一節的做法）。如虛線所示，信任邊界存在於每個運算元件、API 閘道與驗證／身分伺服器之間，即使許多或所有元素可能都在同一個應用程式中。

![Trust Boundaries](../assets/Secure_Cloud_Architecture_Trust_Boundaries_1.png)

### 探討不同層級的信任

架構師必須選擇元件之間的信任設定，使用風險分數／容忍度、專案速度等量化因素，以及主觀的安全目標。下方每個範例都詳述了信任邊界關係，以更好地說明信任某項資源的影響。特定資源的威脅等級以從綠色（安全）到紅色（危險）的顏色表示，標示出哪些資源不應被信任。

#### 1. 無信任範例

如下圖所示，這個範例描繪了一種模型，其中沒有任何元件信任任何其他元件，無論其關鍵性或威脅等級為何。這類信任設定可能會用於風險極高的應用程式，其中包含非常私人的資料或重要的業務資料，或整個應用程式具有極高的業務關鍵性。

請注意，API 閘道與運算元件都會呼叫驗證／身分伺服器。這意味著在這些元件之間傳遞的任何資料，即使在應用程式「內部」彼此緊鄰，也不被視為可信。因此，運算實例必須假定一個短暫身分來存取儲存，因為即使使用者被該實例所信任，運算實例也不被信任可存取特定資源。

另請注意，驗證／身分伺服器與短暫 IAM 伺服器，與各元件之間也缺乏信任。雖然圖中未顯示，但這會帶來額外的影響，例如驗證前更嚴格的檢查，以及可能有更多負擔用於密碼學運算。

![No Trust Across Boundaries](../assets/Secure_Cloud_Architecture_Trust_Boundaries_2.png)

對於金融、軍事或關鍵基礎設施系統中的應用程式，這可能是必要的做法。然而，在倡議這個模型時，安全人員必須謹慎，因為它會有顯著的效能與維護缺點。

|              優點                |         缺點          |
|:--------------------------------:|:---------------------:|
| 資料完整性有高度保證 | 緩慢且沒有效率  |
|         縱深防禦         |      複雜      |
|                                  | 很可能更昂貴 |

#### 2. 高度信任範例

接著，請考慮相反的做法，也就是一切都被信任。在這個例子中，「危險」的使用者輸入被信任，並且基本上直接交給高關鍵性的業務元件。驗證／身分資源完全沒被使用。在這個例子中，系統遭到成功攻擊的可能性較高，因為沒有任何控制措施可防止它。此外，這種設置也可說是浪費，因為驗證／身分伺服器與短暫 IAM 伺服器不一定在執行其預期的功能。*（這些可能是共用的企業資源，沒有被充分利用。）*

![Complete Trust Across Boundaries](../assets/Secure_Cloud_Architecture_Trust_Boundaries_3.png)

除了最簡單且風險最低的應用程式之外，這是不太可能的架構。**除非沒有敏感內容需要保護，或效率是成功的唯一指標，否則請不要使用這種信任邊界設定**。即使在低風險的應用程式中，也絕不建議信任使用者輸入。

| 優點      | 缺點                    |
|:---------:|:-----------------------:|
| 有效率 |        不安全         |
|  簡單   |   可能造成浪費  |
|           | 遭入侵的風險高 |

#### 3. 部分信任範例

使用風險分析來放置與設定存取控制，而不是省略對內部請求的驗證。閘道可以執行共用的驗證檢查，而服務則強制執行需要資源或業務情境的授權。請參閱[閘道與服務層級的授權](Microservices_Security_Cheat_Sheet.md#service-level-authorization)。

在這個範例中，運算實例必須驗證呼叫端的閘道、驗證所傳遞的使用者情境，並對所請求的操作強制執行權限。要防止繞過閘道檢查的直接存取。該實例使用自己的最小權限身分存取儲存；已通過驗證的使用者並不會自動授權每一項儲存操作。

![Some Trust Across Boundaries](../assets/Secure_Cloud_Architecture_Trust_Boundaries_4.png)

就性質而言，這種做法限制了前兩個範例的優缺點。除非上述範例的好處是滿足業務需求所必需的，否則大多數應用程式很可能會採用這個模型。

|                   優點                   |          缺點          |
|:----------------------------------------:|:----------------------:|
|           依風險來保護          | 已知的安全缺口 |
| 成本／效率取決於關鍵性 |                        |

*注意：這種信任方法論與零信任（Zero Trust）不同。若要更深入了解該主題，請參閱 [CISA 的零信任成熟度模型](https://www.cisa.gov/sites/default/files/2023-04/zero_trust_maturity_model_v2_508.pdf)*。

## 安全工具

### 網頁應用程式防火牆

網頁應用程式防火牆（WAF）用於監控或封鎖常見的攻擊酬載（如 [XSS](https://owasp.org/www-community/attacks/xss/) 與 [SQLi](https://owasp.org/www-community/attacks/SQL_Injection)），或僅允許特定的請求類型與模式。應用程式應將它們作為第一道防線，把它們附加到負載平衡器或 API 閘道等入口點，在潛在的惡意內容到達應用程式程式碼之前先行處理。雲端服務供應商會維護基礎規則集，用以封鎖或監控常見的惡意酬載：

- [AWS 託管規則](https://docs.aws.amazon.com/waf/latest/developerguide/aws-managed-rule-groups-list.html)
- [GCP WAF 規則](https://cloud.google.com/armor/docs/waf-rules)
- [Azure 核心規則集](https://learn.microsoft.com/en-us/azure/web-application-firewall/ag/application-gateway-crs-rulegroups-rules?tabs=owasp32)

這些規則集在設計上是通用的，無法涵蓋應用程式將面臨的每一種攻擊類型。請考慮建立符合應用程式特定安全需求的自訂規則，例如：

- 將路由過濾到可接受的端點（封鎖網頁爬取）
- 為所選技術與關鍵應用程式端點加入特定的保護
- 對敏感 API 進行速率限制

### 記錄與監控

要讓應用程式真正安全，記錄與監控是必需的。開發者應確切知道他們的環境中發生什麼事，並利用警示機制在系統未如預期運作時通知工程師。此外，在發生安全事件時，記錄應足夠詳盡，能夠追蹤威脅行為者在整個應用程式中的行蹤，並提供足夠的資訊讓應變人員了解對哪些資源採取了哪些動作。請注意，適當的記錄與監控可能很昂貴，在實施記錄時，應討論風險／成本的取捨。

#### 記錄

為了適當記錄，請考慮：

- 使用允許清單的事件結構描述來記錄 HTTP 請求結果，例如方法、路由範本、狀態、關聯 ID，以及非機密的行為者識別碼
    - 在收集之前，排除憑證、工作階段 cookie、存取權杖，以及敏感的請求或回應內容。[HTTP 驗證欄位包含憑證](https://www.rfc-editor.org/rfc/rfc9110.html#section-11.4)；預設不要擷取所有標頭或本文。請遵循[記錄 Cheat Sheet 的資料排除項目](Logging_Cheat_Sheet.md#data-to-exclude)。
- 記錄內部動作，並包含行為者與權限資訊
- 在整個請求生命週期中傳遞追蹤 ID，以追蹤錯誤或惡意動作
- 遮罩或移除敏感資料
    - SSN、敏感的健康資訊與其他 PII 不應儲存在日誌中

*法務與法規遵循代表應就特定應用程式的日誌保留時間表示意見。*

#### 監控

為了適當監控，請考慮加入：

- 異常警示：
    - HTTP 4xx 與 5xx 錯誤超過正常百分比
    - 記憶體、儲存或 CPU 使用量高於／低於正常的百分比
    - 資料庫寫入／讀取高於／低於正常的百分比
    - 無伺服器運算的呼叫次數超過正常百分比
- 針對健康檢查失敗的警示
- 針對部署錯誤或容器開／關循環的警示
- 針對成本上限的警示或切斷機制

異常的數量與類型，在不同應用程式之間可能差異極大。要適當了解什麼構成異常，需要特定於環境的基線。因此，上述百分比應依據該基線選擇，並考量風險與團隊的回應能力等因素。

WAF 也可以附加監控或警示，用來計算惡意酬載，或（在某些情況下）偵測異常活動。

### DDoS 防護

雲端服務供應商依應用程式的需求，提供從簡單到進階的各種 DDoS 防護產品。簡單的 DDoS 防護通常可以使用帶有速率限制與路由封鎖規則的 WAF 來實作。更進階的防護可能需要雲端服務供應商提供的特定託管工具。例子包括：

- [AWS Shield](https://aws.amazon.com/shield/)
- [GCP Cloud Armor 託管防護](https://cloud.google.com/armor/docs/managed-protection-overview)
- [Azure DDoS 防護](https://learn.microsoft.com/en-us/azure/ddos-protection/ddos-protection-overview)

是否為特定應用程式啟用進階 DDoS 防護的決定，應依據應用程式的風險與業務關鍵性，並考量緩解因素與成本（相對於大公司的預算，這些服務可能非常便宜）。

### 東西向流量檢查與 TLS 解密

多 VPC 與 landing-zone 架構經常將內部（東西向）流量，透過[網路區段](Network_Segmentation_Cheat_Sheet.md)之間的集中式防火牆或入侵防禦系統（IPS）進行路由。由於 [TLS 會在端點之間加密應用程式資料](https://www.rfc-editor.org/rfc/rfc8446.html#section-1)，且 [TLS 1.3 的前向保密可防止被動解密](https://csrc.nist.gov/pubs/sp/1800/37/final)，沒有主動 TLS 檢查的防火牆[無法看到加密通道內部](https://learn.microsoft.com/en-us/azure/firewall/premium-features#tls-inspection)。它對 IP 位址與連接埠強制執行第 3 層與第 4 層的規則，但無法檢查 HTTPS 酬載，以偵測遠端程式碼執行或命令與控制流量等應用層的橫向移動。

主動 TLS 解密（在防火牆終止並重新加密流量）可恢復第 7 層的可見度，但它是一種取捨，而不是預設控制。每個參與的工作負載都必須信任防火牆的[檢查憑證授權單位（CA）](https://docs.aws.amazon.com/network-firewall/latest/developerguide/tls-inspection-configurations.html)，因此信任存放區的缺口或輪替錯誤，可能會破壞內部呼叫。解密也會增加延遲與運算成本，可能對 [HTTP/2 或 HTTP/3 造成協定上的限制](https://docs.cloud.google.com/firewall/docs/about-tls-inspection)，並破壞憑證綁定（certificate pinning）與雙向 TLS（mTLS）客戶端驗證（請參閱[傳輸層安全 Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md#client-certificates-and-mutual-tls)）。

請選擇與你的環境如何終止 TLS 相符的做法：

- 在未使用 mTLS 與憑證綁定的高風險跨區域或跨帳號邊界，選擇性地啟用防火牆 TLS 解密，並為不相容的流量維護明確的略過規則。
- 當 mTLS、延遲或 CA 管理使防火牆解密不可行時，請嚴格將防火牆視為第 3/4 層的[網路分段政策](Network_Segmentation_Cheat_Sheet.md#network-security-policy)控制，並依賴工作負載層級的遙測，以及[主機型入侵偵測與防禦系統（IDPS）](https://csrc.nist.gov/pubs/sp/800/94/final)，來偵測主機上的橫向移動。
- 如果架構已在內部 API 閘道或服務網格（service-mesh）代理處終止 TLS，則請在這些端點強制執行第 7 層的檢查與授權，而不是在中間設備再次解密流量（請參閱[微服務安全 Cheat Sheet](Microservices_Security_Cheat_Sheet.md#service-to-service-authentication)）。

## 共同責任模型

共同責任模型是一個框架，供雲端服務供應商（CSP）以及銷售雲端服務的人，適當識別並區分開發者與供應商的責任。它依技術堆疊不同元素／層級所對應的控制層級來劃分。一般而言，像實體運算裝置與資料中心空間這類元件，是 CSP 的責任。依[管理](#self-managed-tooling)層級而定，開發者可能要負責從作業系統往上的整個堆疊，或僅負責一些輔助功能、程式碼或管理。

這個責任模型通常被分為三種服務層級，稱為：

- 基礎設施即服務（Infrastructure as a Service，[IaaS](#iaas)）
- 平台即服務（Platform as a Service，[PaaS](#paas)）
- 軟體即服務（Software as a Service，[SaaS](#saas)）

*還有許多其他服務分類，但為求簡單扼要而未列出。*

如各名稱所示，CSP 所承擔的責任層級，就是他們所提供的「服務」層級。每個層級都有自己的優缺點，於下方討論。

### IaaS

在 IaaS 的情況下，基礎設施由 CSP 維護，其他一切則由開發者維護。這包括：

- 驗證與授權
- 資料儲存、存取與管理
- 某些網路任務（連接埠、NACL 等）
- 應用程式軟體

這個模型偏重開發者的可設定性與彈性，同時也比其他服務模型更複雜，一般成本也更高。它也最接近在大公司中逐漸失寵的地端模型。因此，將某些應用程式遷移到雲端 IaaS，可能比用更雲端原生的架構重新設計要容易。

|             優點             |            缺點           |
|:----------------------------:|:-------------------------:|
| 能控制大部分元件 |        成本最高       |
|   彈性高  | 需要更多維護 |
| 容易從地端轉移 |  複雜度高 |

**責任幾乎完全由開發者承擔，也必須據此來保護**。在制定 IaaS 安全策略時，必須考慮從網路存取控制、作業系統漏洞、應用程式漏洞、資料存取，到驗證／授權的一切。如上所述，這在技術堆疊的幾乎所有部分都提供高度的控制，但如果沒有足夠的資源投入版本升級或終止支援（end of life）遷移等任務，可能很難維護。*（[自行管理的安全更新](#update-strategy-for-self-managed-services)將在下方更詳細地討論。）*

### PaaS

平台即服務介於 IaaS 與 SaaS 之間。開發者控制：

- 應用程式的驗證與授權
- 應用程式軟體
- 外部資料儲存

它提供整齊打包的程式碼託管與容器化選項，讓較小的開發團隊或經驗較少的開發者，能在忽略較複雜或多餘的運算任務的同時，開始建立他們的應用程式。它通常比 IaaS 便宜，同時仍保有對 SaaS 系統所不提供之元素的某些控制。然而，開發者可能會遇到所用方案之特定限制的問題，或相容性問題，因為程式碼必須能在正確的容器、框架或語言版本上運作。

此外，雖然可擴展性很依賴供應商與設置，但由於容器化選項以及常見、可重複的基礎作業系統，PaaS 通常提供較高的可擴展性。相較之下，IaaS 的可擴展性必須由開發者自行建置，而 SaaS 的效能則與平台高度相關。

|              優點              |              缺點              |
|:------------------------------:|:------------------------------:|
| 較容易上手與維護 | 可能有相容性問題 |
|       較佳的可擴展性       |  方案特定的限制 |

PaaS 解決方案中的手動安全工作同樣較不廣泛（相較於 IaaS）。應用程式特定的驗證與授權，以及對任何外部資料系統的存取，仍必須由開發者處理。然而，CSP 負責保護容器化實例、作業系統、短暫的檔案系統，以及某些網路控制。

### SaaS

軟體即服務模型的特徵是近乎完整的產品，終端使用者只需設定或自訂一些小細節，以滿足其需求。使用者通常控制：

- 產品範圍內的設定、管理和／或程式碼
- 一些使用者存取，例如指定管理員
- 透過權限或整合，與其他產品的高階連線

整個技術堆疊由供應商（雲端服務或其他軟體公司）控制，開發者只會做相對較小的調整以滿足自訂需求。這限制了成本與維護，而且問題通常可以透過供應商的客戶支援來解決，而不需要技術知識來排除整個技術堆疊的問題。

|               優點               |                缺點                |
|:--------------------------------:|:----------------------------------:|
|          維護成本低         | 受供應商限制約束 |
|            便宜           |           控制極少          |
| 客戶支援／疑難排解 |      洞察／監督極少     |

由於上述缺乏控制的情況，SaaS 的安全同時是最容易也最困難的。開發者只需管理一小部分安全功能，例如一些存取控制、與整合之間的資料信任／共享關係，以及自訂內容所帶來的任何安全影響。所有其他安全層則由供應商控制。這意味著任何安全修復都不在開發者的掌握之中，因此可能處理得不及時，或（依安全需求而定）無法達到終端使用者所滿意的安全程度。然而，這類修復不需要終端使用者的參與與資源，從成本與維護負擔的角度來看較為輕鬆。

*注意：在尋找 SaaS 解決方案時，請考慮要求公司提供證明紀錄，以及符合 [ISO 27001](https://www.iso.org/standard/27001) 等標準的證明。下方列出各主要 CSP 的證明網站連結，以便進一步了解。*

- [GCP](https://cloud.google.com/security/compliance/offerings)
- [AWS](https://aws.amazon.com/compliance/programs/)
- [Azure](https://servicetrust.microsoft.com/ViewPage/HomePageVNext)

### 自行管理的工具

另一種更通用地描述這個共同責任模型的方式，是將雲端工具依「管理程度」的光譜分類。完全託管的服務，除了一些程式撰寫或管理功能外，幾乎不需終端開發者處理（SaaS），而自行管理的系統則需要更多維護負擔（IaaS）。

AWS 提供了一個說明這種管理差異的絕佳範例，指出他們的一些不同產品落在光譜的哪些位置。

![Shared Responsibility Model](../assets/Secure_Cloud_Architecture_Shared_Responsibility_Model.png)

*注意：很難精確指出哪些方案被視為哪種類型的服務（例如：IaaS 對 PaaS）。開發者應設法了解適用於其所使用之特定工具的模型。*

#### 自行管理服務的更新策略

自行管理的工具需要開發者與支援工程師付出額外的負擔。依工具而定，可能需要基本的版本更新、像 [AMI](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/AMIs.html) 或[運算映像檔（Compute Images）](https://cloud.google.com/compute/docs/images)這類映像檔的升級，或其他作業系統層級的維護。請使用自動化定期更新次要版本或[映像檔](https://docs.aws.amazon.com/systems-manager/latest/userguide/automation-tutorial-update-patch-golden-ami.html)，並在開發週期中安排時間來更新過時的資源。

#### 避免託管服務安全中的缺口

託管服務會提供某種程度的安全，例如更新並保護執行應用程式程式碼的底層硬體。然而，開發團隊仍然要為系統中安全的許多面向負責。請確保開發者了解，根據所選工具，哪些安全將是他們的責任。以下事項很可能部分或全部是開發者的責任：

- 驗證與授權
- 記錄與監控
- 程式碼安全（[OWASP Top 10](https://owasp.org/www-project-top-ten/)）
- 第三方函式庫修補

請參閱雲端服務供應商提供的文件，以了解根據所選服務，安全的哪些面向由各方負責。例如，以無伺服器函式為例：

- [AWS Lambda](https://docs.aws.amazon.com/lambda/latest/dg/lambda-security.html)
- [GCP Cloud Functions](https://cloud.google.com/functions/docs/securing)
- [Azure Functions](https://learn.microsoft.com/en-us/azure/architecture/serverless-quest/functions-app-security)

## 參考資料

- [CISA：雲端安全技術參考架構](https://www.cisa.gov/sites/default/files/publications/Cloud%20Security%20Technical%20Reference%20Architecture.pdf)
- [CISA：零信任成熟度模型 2.0 版](https://www.cisa.gov/sites/default/files/2023-04/zero_trust_maturity_model_v2_508.pdf)
- [NIST SP 1800-37：解決企業內 TLS 1.3 的可見度挑戰](https://csrc.nist.gov/pubs/sp/1800/37/final)
