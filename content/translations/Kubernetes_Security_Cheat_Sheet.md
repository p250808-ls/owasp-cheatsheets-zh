# Kubernetes 安全 Cheat Sheet

## 簡介

本 Cheat Sheet 提供實用的安全指引，用於在部署、設定與執行階段操作期間保護 Kubernetes 叢集。

## 接收安全更新警報並回報漏洞

加入 kubernetes-announce 群組（<https://kubernetes.io/docs/reference/issues-security/security/>），以接收有關安全公告的電子郵件。關於如何回報漏洞的更多資訊，請參閱安全回報頁面（<https://kubernetes.io/docs/reference/issues-security/security>）。

## 什麼是 Kubernetes？

Kubernetes 是一個開源的容器編排（orchestration）引擎，用於自動化容器化應用程式的部署、擴展與管理（[Kubernetes overview](https://kubernetes.io/docs/concepts/overview/)）。這個開源專案由 Cloud Native Computing Foundation（CNCF）託管。

當你部署 Kubernetes 時，會得到一個叢集（cluster）。Kubernetes 叢集由一組稱為節點（node）的工作機器組成，用來執行容器化的應用程式。控制平面（control plane）管理叢集中的工作節點與 Pod。

### 控制平面元件

控制平面的元件負責針對叢集做出全域性的決策，並偵測與回應叢集事件。它由 kube-apiserver、etcd、kube-scheduler、kube-controller-manager 與 cloud-controller-manager 等元件組成。

**元件：** kube-apiserver  
**說明：** 公開 Kubernetes API。API 伺服器是 Kubernetes 控制平面的前端。

**元件：** etcd  
**說明：** 一個一致且高可用的鍵值儲存庫，作為 Kubernetes 所有叢集資料的後端儲存。

**元件：** kube-scheduler  
**說明：** 監看新建立、尚未指派節點的 Pod，並為它們選擇一個執行的節點。

**元件：** kube-controller-manager  
**說明：** 執行控制器（controller）程序。邏輯上，每個控制器都是獨立的程序，但為了降低複雜度，它們被編譯成單一的二進位檔，並在單一程序中執行。

**元件：** cloud-controller-manager  
**說明：** 雲端控制器管理器讓你能將叢集連結到雲端供應商的 API，並將與該雲端平台互動的元件，與只和你的叢集互動的元件分開。

### 節點元件

節點元件在每個節點上執行，維持執行中的 Pod，並提供 Kubernetes 執行環境。它由 kubelet、kube-proxy 與容器執行階段（container runtime）等元件組成。

**元件：** kubelet  
**說明：** 在叢集中每個節點上執行的代理程式。它確保容器在 Pod 中執行。

**元件：** kube-proxy  
**說明：** 在叢集中每個節點上執行的網路代理，實作 Kubernetes Service 概念的一部分。

**容器：** runtime  
**說明：** 容器執行階段是負責執行容器的軟體 |

## 保護 Kubernetes 主機

Kubernetes 可以用不同方式部署：裸機（bare metal）、地端（on-premise）與公有雲（在虛擬機器上自建的 Kubernetes，或使用託管服務）。由於 Kubernetes 被設計為高度可移植，客戶可以輕鬆遷移其工作負載，並在多個安裝之間切換。

由於 Kubernetes 可以被設計來適應各式各樣的情境，這種彈性在保護 Kubernetes 叢集時反而成為弱點。負責部署 Kubernetes 平台的工程師，必須了解其叢集所有潛在的攻擊途徑與漏洞。

為了強化 Kubernetes 叢集底層的主機，我們建議你安裝最新版本的作業系統、強化作業系統、實施必要的修補管理與組態管理系統、實施重要的防火牆規則，並採取資料中心層級的特定安全措施。

### 更新 Kubernetes

由於沒有人能追蹤你的 Kubernetes 叢集所有潛在的攻擊途徑，第一道也是最好的防禦，就是一律執行最新的穩定版 Kubernetes。

如果在執行中的容器裡發現漏洞，建議一律更新來源映像檔並重新部署容器。**請盡量避免直接更新執行中的容器，因為這可能破壞映像檔與容器之間的關係。**

```
Example: apt-update
```

**使用 Kubernetes 的滾動更新（rolling updates）功能，升級容器非常容易，它可透過將映像檔升級到最新版本，逐步更新執行中的應用程式。**

#### Kubernetes 的發行時程

Kubernetes 專案為最近三個次要版本維護發行分支，並依嚴重程度與可行性，將適用的修補（包括安全修補）向後移植到這三個發行分支。修補版本會依固定節奏從這些分支切出，並在需要時額外發行緊急版本。因此一律建議將 Kubernetes 叢集升級到最新可用的穩定版。建議參閱版本偏差政策（version skew policy）以了解更多細節：[Kubernetes version-skew policy](https://kubernetes.io/releases/version-skew-policy/)。

有數種技術，例如滾動更新與節點池（node pool）遷移，可讓你以最小的中斷與停機時間完成更新。

## 保護 Kubernetes 元件

本節討論如何保護 Kubernetes 元件。內容涵蓋下列主題：

- 保護叢集的 Web UI，例如 Kubernetes Dashboard
- 限制對 etcd 的存取（重要）
- 控制對敏感連接埠的網路存取
- 控制對 Kubernetes API 的存取
- 在 Kubernetes 中實作角色型存取控制
- 限制對 Kubelet 的存取

### 保護叢集 Web UI

用於管理叢集的 Web UI 並不屬於 Kubernetes 本身，必須由叢集擁有者自行安裝。許多教學文件使用具有極高權限的服務帳號來安裝它們。這導致 Tesla 與其他一些公司，因設定不當的 Kubernetes Dashboard 而遭駭。（參考：Tesla cloud resources are hacked to run cryptocurrency-mining malware - <https://arstechnica.com/information-technology/2018/02/tesla-cloud-resources-are-hacked-to-run-cryptocurrency-mining-malware/>）

Kubernetes Dashboard 專案現已封存且不再維護，因此不會收到安全修補（[kubernetes/dashboard](https://github.com/kubernetes/dashboard)）。請移除現有的 Dashboard 安裝，或將其替換為持續維護的 UI，例如 Dashboard 專案所推薦的 [Headlamp](https://github.com/kubernetes-sigs/headlamp)。

無論你執行哪一種 UI，請遵循下列提示：

- 不要在沒有額外驗證的情況下向公眾公開 UI。沒有必要從你的區域網路（LAN）之外存取如此強大的工具
- 開啟角色型存取控制（RBAC，見下文），這樣你就能限制 UI 所使用的服務帳號
- 不要授予 UI 的服務帳號高權限
- 依使用者授予權限，讓每位使用者只能看到他們應該看到的內容
- 如果你使用網路政策（network policies），即使是來自內部 Pod 的請求，也可以封鎖其對 UI 的存取（這不會影響透過 kubectl proxy 的代理通道）
- 檢查沒有任何角色繫結（role binding）將 `cluster-admin` 授予 UI 的服務帳號。
- 使用具驗證功能的反向代理部署 UI，並啟用多重要素驗證。這可以透過內嵌的 OIDC `id_tokens` 或使用 Kubernetes Impersonation 達成。這讓你能以使用者的憑證使用 UI，而不是使用特權的 `ServiceAccount`。這種方法可用於地端與託管的雲端叢集。

### 限制對 etcd 的存取（重要）

etcd 是一個關鍵的 Kubernetes 元件，儲存狀態與機密的資訊，它應該以不同於叢集其他部分的方式受到保護。對 API 伺服器之 etcd 的寫入權限，等同於取得整個叢集的 root，甚至連讀取權限也可相當輕易地被用來提升權限。

Kubernetes 排程器會在 etcd 中搜尋尚未指派節點的 pod 定義，然後將找到的 pod 傳送給可用的 kubelet 進行排程。所提交 pod 的驗證，是由 API 伺服器在將它們寫入 etcd 之前執行的，因此惡意使用者直接寫入 etcd，就能繞過許多安全機制，例如 PodSecurityPolicies。

管理員應一律使用從 API 伺服器到其 etcd 伺服器的強健憑證，例如透過 TLS 用戶端憑證的雙向驗證，並且通常建議將 etcd 伺服器隔離在只有 API 伺服器能存取的防火牆之後。

#### 限制對主要 etcd 實例的存取

允許叢集內的其他元件，以讀取或寫入權限存取主要 etcd 實例的整個鍵空間（keyspace），等同於授予 cluster-admin 存取權。強烈建議為其他元件使用獨立的 etcd 實例，或使用 etcd ACL 將讀取與寫入權限限制在鍵空間的子集。

### 控制對敏感連接埠的網路存取

強烈建議在叢集與叢集節點上設定驗證與授權。由於 Kubernetes 叢集通常監聽一系列定義明確且具有特徵的連接埠，攻擊者更容易辨識這些叢集並加以攻擊。

以下提供 Kubernetes 所使用預設連接埠的概覽。請確保你的網路會封鎖對這些連接埠的存取，且應認真考慮將對 Kubernetes API 伺服器的存取限制在受信任的網路。

**控制平面節點：**

| Protocol | Port Range | Purpose                 |
| -------- | ---------- | ----------------------- |
| TCP      | 6443       | Kubernetes API Server   |
| TCP      | 2379-2380  | etcd server client API  |
| TCP      | 10250      | Kubelet API             |
| TCP      | 10259      | kube-scheduler          |
| TCP      | 10257      | kube-controller-manager |
| TCP      | 10255      | Read-Only Kubelet API   |

**工作節點：**

| Protocol | Port Range  | Purpose                |
| -------- | ----------- | ---------------------- |
| TCP      | 10248       | Kubelet Healthz API    |
| TCP      | 10249       | Kube-proxy Metrics API |
| TCP      | 10250       | Kubelet API            |
| TCP      | 10255       | Read-Only Kubelet API  |
| TCP      | 10256       | Kube-proxy Healthz API |
| TCP      | 30000-32767 | NodePort Services      |

### 控制對 Kubernetes API 的存取

Kubernetes 針對攻擊者的第一道防線，是限制並保護對 API 請求的存取，因為這些請求被用來控制 Kubernetes 平台。更多資訊請參閱 <https://kubernetes.io/docs/reference/access-authn-authz/controlling-access/> 的文件。

請停用對 API 伺服器的匿名驗證（`--anonymous-auth=false`）；如果確實有東西需要它，請使用[驗證設定檔](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#anonymous-authenticator-configuration)，將匿名請求限制在健康檢查端點 `/healthz`、`/livez` 與 `/readyz`，而不是整個 API。

這一部分包含下列主題：

- Kubernetes 如何處理 API 授權
- Kubernetes 的外部 API 驗證（建議）
- Kubernetes 內建的 API 驗證（不建議）
- 在 Kubernetes 中實作角色型存取
- 限制對 Kubelet 的存取

#### Kubernetes 如何處理 API 授權

在 Kubernetes 中，你的請求必須先通過驗證（authenticated，登入），才能被授權（authorized，被授予存取權限），而且 Kubernetes 預期 REST API 請求常見的屬性。這表示現有、可能處理其他 API 的組織層級或雲端供應商層級的存取控制系統，可以與 Kubernetes 授權搭配運作。

當 Kubernetes 透過 API 伺服器授權 API 請求時，預設會拒絕權限。它會依據所有政策評估請求的所有屬性，並允許或拒絕該請求。API 請求的所有部分都必須被某項政策允許，才能繼續進行。

#### Kubernetes 的外部 API 驗證（建議）

由於 Kubernetes 內部的 API 驗證機制較為薄弱，我們強烈建議較大型或正式環境的叢集使用其中一種外部 API 驗證方法。

- [OpenID Connect](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#openid-connect-tokens)（OIDC）讓你可以將驗證外部化、使用短效權杖，並運用集中式群組進行授權。
- GKE、EKS 與 AKS 等託管的 Kubernetes 發行版，支援使用來自其各自 IAM 供應商的憑證進行驗證。
- [Kubernetes Impersonation](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#user-impersonation) 可用於託管的雲端叢集與地端叢集，在不需要存取 API 伺服器設定參數的情況下，將驗證外部化。

除了選擇適當的驗證系統之外，API 存取應被視為特權，並對所有使用者存取使用多重要素驗證（Multi-Factor Authentication，MFA）。

更多資訊請參閱 <https://kubernetes.io/docs/reference/access-authn-authz/authentication> 的 Kubernetes 驗證參考文件。

#### Kubernetes 內建 API 驗證的選項（不建議）

Kubernetes 為 API 伺服器驗證提供了數種內部機制，但這些通常只適合非正式環境或小型叢集。我們將簡要討論每一種內部機制，並說明為什麼不應使用它們。

- [Static Token File](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#static-token-file)：驗證使用儲存在 API 伺服器節點上 CSV 檔案中的明文權杖。警告：在 API 伺服器重新啟動之前，你無法修改此檔案中的憑證。

- [X509 Client Certs](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#x509-client-certs) 雖然可用，但不適合正式環境使用，因為 Kubernetes [不支援憑證撤銷](https://github.com/kubernetes/kubernetes/issues/18982)。因此，除非輪替根憑證授權單位（root certificate authority）金鑰並重新簽發所有叢集憑證，否則無法修改或撤銷這些使用者憑證。

- [Service Accounts Tokens](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#service-account-tokens) 也可用於驗證。它們的主要預期用途，是讓在叢集中執行的工作負載向 API 伺服器驗證，但也可用於使用者驗證。

### 在 Kubernetes 中實作角色型存取控制

角色型存取控制（Role-based access control，RBAC）是一種依據組織內個別使用者的角色，來規範對電腦或網路資源之存取的方法。幸運的是，Kubernetes 內建了整合的角色型存取控制（RBAC）元件與預設角色，讓你可以依用戶端可能想要執行的動作來定義使用者的職責。你應該將 Node 與 RBAC 授權器（authorizer）搭配 NodeRestriction 准入外掛（admission plugin）一起使用。

RBAC 元件會將傳入的使用者或群組，與連結到角色的一組權限相對應。這些權限結合動詞（get、create、delete）與資源（pods、services、nodes），並可限定於命名空間或叢集範圍。RBAC 授權使用 rbac.authorization.k8s.io API 群組來驅動授權決策，讓你可以透過 Kubernetes API 動態設定政策。

若要啟用 RBAC，請在啟動 API 伺服器時，將 --authorization-mode 旗標設為包含 RBAC 的逗號分隔清單；例如：

```bash
kube-apiserver --authorization-mode=Example,RBAC --other-options --more-options
```

關於運用 RBAC 的詳細範例，請參閱 <https://kubernetes.io/docs/reference/access-authn-authz/rbac> 的 Kubernetes 文件

### 限制對 Kubelet 的存取

Kubelet 公開的 HTTPS 端點，能對節點與容器提供強大的控制。預設情況下，Kubelet 允許對此 API 的未驗證存取。正式環境的叢集應啟用 Kubelet 驗證與授權。

不要將 `nodes/proxy` 這種包山包海的權限授予使用者或工作負載，即使只是 `get`：Kubernetes 警告它授權在節點上任何容器中執行命令，並建議改用細粒度的子資源（`nodes/log`、`nodes/metrics`、`nodes/stats`，以及在啟用[細粒度 kubelet 授權](https://kubernetes.io/docs/reference/access-authn-authz/kubelet-authn-authz/#fine-grained-authorization)時的 `nodes/pods`）（<https://kubernetes.io/docs/concepts/security/api-server-bypass-risks/#mitigations>）。由於該子資源屬於叢集範圍，命名空間範圍的 `Role` 無法授予它；如果必須授予，請以 `ClusterRoleBinding` 搭配限定範圍的 `ClusterRole`，用 `resourceNames` 限制為需要它的節點，並只列出所需的動詞。

直接傳送給 kubelet 的請求永遠不會到達 API 伺服器，因此不會被稽核，也會繞過准入控制（admission control）（<https://kubernetes.io/docs/concepts/security/api-server-bypass-risks/#kubelet-api>）。請改為限制對 kubelet 連接埠的網路存取，而不要依賴稽核日誌。

更多資訊請參閱 <https://kubernetes.io/docs/reference/access-authn-authz/kubelet-authn-authz/> 的 Kubelet 驗證／授權文件

## Kubernetes 安全最佳實務：建置階段

在建置階段，你應該透過建置安全的映像檔，並掃描這些映像檔是否有任何已知漏洞，來保護你的 Kubernetes 容器映像檔。

### 什麼是容器映像檔？

容器映像檔（container image，CI）是一個不可變、輕量、獨立的套件，包含執行應用程式所需的一切，包括應用程式程式碼、執行階段、系統函式庫、設定與系統工具。映像檔以分層、唯讀的構件形式建置，可在不同主機之間移植，但共用主機的作業系統核心。請參閱 Docker: What is a container?（<https://www.docker.com/resources/what-container>）。

你的 CI 必須建置在經核准且安全的基礎映像檔之上。這個基礎映像檔必須定期掃描與監控，以確保所有 CI 都以安全且真實的映像檔為基礎。請實施強健的治理政策，決定映像檔如何建置，以及如何儲存在受信任的映像檔登錄庫（registry）中。

#### 確保 CI 保持最新

確保你的映像檔（以及你納入的任何第三方工具）保持最新，並使用其元件的最新版本。

### 在你的環境中只使用經授權的映像檔

從未知來源下載並執行 CI 非常危險。請確保只允許遵守組織政策的映像檔執行，否則組織將面臨執行有漏洞甚至惡意容器的風險。

### 使用 CI Pipeline 控制並找出漏洞

Kubernetes 容器登錄庫是系統中所有容器映像檔的中央儲存庫。依你的需求，你可以使用公開儲存庫，或擁有私有儲存庫作為容器登錄庫。我們建議你將經核准的映像檔儲存在私有登錄庫，並只將經核准的映像檔推送到這些登錄庫，這會自動將進入你 pipeline 的潛在映像檔數量，從數十萬個公開可用的映像檔縮減為其中一小部分。

此外，我們強烈建議你加入一條 CI pipeline，將安全評估（例如漏洞掃描）整合到建置流程中。這條 pipeline 應審查所有獲准進入正式環境、且用於建置映像檔的程式碼。映像檔建置完成後，應掃描其安全漏洞。只有在沒有發現問題時，才會將映像檔推送到私有登錄庫，然後部署到正式環境。如果安全評估機制未通過任何程式碼，應在 pipeline 中產生失敗，這將協助你找出有安全問題的映像檔，並防止它們進入映像檔登錄庫。

許多原始碼儲存庫提供掃描功能（例如 [Github](https://docs.github.com/en/code-security/supply-chain-security)、[GitLab](https://docs.gitlab.com/ee/user/application_security/container_scanning/index.html)），且許多 CI 工具提供與 [Trivy](https://github.com/aquasecurity/trivy) 或 [Grype](https://github.com/anchore/grype) 等開源漏洞掃描器的整合。

目前有專案正在為 Kubernetes 開發映像檔授權外掛，以防止未經授權的映像檔上線。更多資訊請參閱 PR <https://github.com/kubernetes/kubernetes/pull/27129>。

### 將所有 CI 中的功能降到最低

作為最佳實務，Google 與其他科技巨頭多年來一直嚴格限制其執行階段容器中的程式碼。這種做法改善了掃描器（例如 CVE）的訊噪比，並將建立來源證明（provenance）的負擔，縮減到只剩你真正需要的部分。

請考慮使用最小化的 CI，例如 distroless 映像檔（見下文）。如果這不可能，請不要在 CI 中包含作業系統套件管理器或 shell，因為它們可能有未知的漏洞。如果你絕對必須包含任何作業系統套件，請在產生流程的稍後步驟中移除套件管理器。

#### 盡可能使用 distroless 或空映像檔

Distroless 映像檔因為不包含 shell，且包含的套件比其他映像檔少，可大幅縮小攻擊面。關於 distroless 映像檔的更多資訊，請參閱 <https://github.com/GoogleContainerTools/distroless>。

空映像檔（empty image）非常適合 Go 等靜態編譯的語言，因為映像檔是空的，攻擊面真正地最小，只有你的程式碼！

更多資訊請參閱 <https://hub.docker.com/_/scratch>

## Kubernetes 安全最佳實務：部署階段

一旦 Kubernetes 基礎架構就緒，你必須在部署任何工作負載之前，先安全地設定它。而且在設定基礎架構的同時，要確保你能掌握正在部署哪些 CI，以及它們是如何部署的，否則你將無法辨識並回應違反安全政策的情形。在部署之前，你的系統應該知道並能告訴你：

- **正在部署什麼**：包括所使用映像檔的資訊（例如元件或漏洞），以及將被部署的 pod。
- **要部署到哪裡**：哪些叢集、命名空間與節點。
- **如何部署**：是否以特權方式執行、可與哪些其他部署通訊、所套用的 pod 安全情境（如果有的話）。
- **它能存取什麼**：包括機密、磁碟區（volume），以及主機或編排器 API 等其他基礎架構元件。
- **是否合規？**：是否符合你的政策與安全需求。

### 使用命名空間隔離 Kubernetes 資源的程式碼

命名空間（Namespace）讓你能建立邏輯分區、強制分隔你的資源，並限制使用者權限的範圍。

#### 設定請求的命名空間

若要設定目前請求的命名空間，請使用 --namespace 旗標。請參考下列範例：

```bash
kubectl run nginx --image=nginx --namespace=<insert-namespace-name-here>
kubectl get pods --namespace=<insert-namespace-name-here>
```

#### 設定命名空間偏好

你可以使用下列方式，在該情境（context）中永久儲存所有後續 kubectl 命令所用的命名空間：

```bash
kubectl config set-context --current --namespace=<insert-namespace-name-here>
```

然後使用下列命令驗證：

```bash
kubectl config view --minify | grep namespace:
```

關於命名空間的更多資訊，請參閱 <https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces>

### 使用 ImagePolicyWebhook 管理映像檔來源

我們強烈建議你使用准入控制器 ImagePolicyWebhook，來防止使用未經核准的映像檔、拒絕使用未經核准映像檔的 pod，並拒絕符合下列條件的 CI：

- 最近未被掃描過的映像檔
- 使用未被明確允許之基礎映像檔的映像檔
- 來自不安全登錄庫的映像檔

關於 webhook 的更多資訊，請參閱 <https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#imagepolicywebhook>

### 實施持續的安全漏洞掃描

由於新的漏洞不斷被發現，你可能無法隨時知道自己的容器是否有最近揭露的漏洞（CVE）或過時的套件。為了維持強健的安全態勢，請對第一方容器（你自行建置並先前已掃描過的應用程式）以及第三方容器（來自受信任儲存庫與廠商）進行定期的正式環境掃描。

[Trivy](https://github.com/aquasecurity/trivy)、[Grype](https://github.com/anchore/grype) 與 [Clair](https://github.com/quay/clair) 等開源專案，可協助找出漏洞並排定優先順序。

### 對你的 pod 與容器套用安全情境

使用 [Pod 與容器的安全情境（security context）](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/)來限制程序權限與檔案系統存取。在每個容器的 `securityContext` 中設定 `readOnlyRootFilesystem: true`，以防止寫入其根檔案系統。這不會使掛載的磁碟區變為唯讀，也無法防止不需要寫入檔案系統的攻擊。

在為你的 pod 設定安全情境時，只授予容器與磁碟區中資源運作所需的權限。安全情境屬性中的一些重要參數如下：

安全情境設定：

1. SecurityContext->**runAsNonRoot**  
   說明：表示容器應以非 root 使用者身分執行。

2. SecurityContext->**Capabilities**  
   說明：控制指派給容器的 Linux capabilities。

3. SecurityContext->**readOnlyRootFilesystem**  
   說明：控制容器是否能寫入根檔案系統。

4. PodSecurityContext->**runAsNonRoot**  
   說明：防止以 'root' 使用者身分作為 pod 的一部分執行容器 |

#### 安全情境範例：包含安全情境參數的 pod 定義

這個示意性的 manifest 假設應用程式映像檔已設定為以數字型的非 root 使用者執行，且不寫入根檔案系統。請將範例映像檔替換為你的應用程式映像檔。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hello-world
spec:
  securityContext:
    runAsNonRoot: true
  containers:
    - name: app
      image: registry.example.com/app:tag
      securityContext:
        readOnlyRootFilesystem: true
```

關於 Pod 安全情境的更多資訊，請參閱 <https://kubernetes.io/docs/tasks/configure-pod-container/security-context> 的文件

### 持續評估容器所使用的權限

我們強烈建議你所有的容器都遵守最小權限原則，因為你的安全風險深受授予容器的 capabilities、角色繫結與權限影響。每個容器都應只擁有使其能執行預期功能的最低權限與 capabilities。

#### 利用 Pod Security Standards 與內建的 Pod Security Admission 控制器強制執行容器權限等級

[Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) 結合 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 控制器，讓叢集管理員能對 pod 的 `securityContext` 與 pod 規格欄位強制執行要求。共有三種 Pod Security Standard 設定檔（profile）：

- **Privileged**：不受限制，允許已知的權限提升。適用於需要特權才能正常運作的系統與基礎架構層級的工作負載。允許所有 securityContext 設定。
- **Baseline**：限制程度最低的政策，設計用於常見的容器化工作負載，同時防止已知的權限提升。它限制最危險的設定：強制預設（遮罩）的 `/proc` 掛載、限制 SELinux 選項，並禁止特權容器（`securityContext.privileged`）、`hostPath` 磁碟區，以及主機網路或程序命名空間（`hostNetwork`、`hostPID`、`hostIPC`）。
- **Restricted**：除了 Baseline 的限制之外，還要求以非 root 身分執行（`runAsNonRoot: true`）。對於 Linux Pod，它還要求停用權限提升（`allowPrivilegeEscalation: false`）、使用 `RuntimeDefault` 或 `Localhost` 的 seccomp 設定檔，並丟棄 `ALL` capabilities；只允許加回 `NET_BIND_SERVICE`。

對於使用[使用者命名空間（user namespaces）](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/#integration-with-pod-security-admission-checks)的 Pod，非 root 檢查會放寬；Baseline 也會放寬其 `/proc` 遮罩檢查。

每個設定檔都有已定義的設定基準，可在 [Pod Security Standards profile definitions](https://kubernetes.io/docs/concepts/security/pod-security-standards/#profile-details) 中找到更詳細的說明。

Pod Security Admission 控制器讓你能在違反已定義政策時，選擇強制執行（enforce）、稽核（audit）或警告（warn）。`audit` 與 `warn` 模式可用來判斷，若設為 `enforce` 模式，某個特定的 Pod Security Standard 是否通常會阻止 pod 的部署。

以下是一個命名空間範例，它只允許部署符合 restricted Pod Security Standard 的 Pod：

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: policy-test
  labels:    
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

叢集管理員應妥善組織叢集的命名空間並對其強制執行政策，只在絕對需要的命名空間（例如需要存取底層主機的關鍵叢集服務）中允許 privileged 政策。命名空間應設定為可被強制執行、且能支持其風險等級的最嚴格 Pod Security Standard 設定檔。

除了准入層級的設定檔強制執行之外，工作負載還應在其 pod 與容器規格中實作縱深防禦的強化控制：

- 對於 Linux 容器，請依照[安全情境指引](#apply-security-context-to-your-pods-and-containers)設定 [`readOnlyRootFilesystem: true`](https://kubernetes.io/docs/reference/kubernetes-api/core/pod-v1/#SecurityContext)。[Pod Security Standards 並不會強制執行這項設定](https://kubernetes.io/docs/reference/access-authn-authz/psp-to-pod-security-standards/)。
- 使用 SELinux 選項進行更細粒度的程序控制。
- 為每個應用程式提供其專屬的 Kubernetes Service Account。
- 如果 Pod 不需要 Kubernetes API 憑證，請使用 [`spec.automountServiceAccountToken: false`](https://kubernetes.io/docs/concepts/security/service-accounts/#assign-to-pod) 停用自動掛載權杖。

如果在三種設定檔（Privileged、Baseline、Restricted）之外還需要更細粒度的政策強制執行，可以使用 OPA Gatekeeper 或 Kyverno 等第三方准入控制器，或內建的 Validating Admission Policy。

### 以服務網格（service mesh）提供額外的安全

服務網格是一個基礎架構層，能快速、安全且可靠地處理應用程式中服務之間的通訊，有助於降低管理微服務與部署的複雜度。它們提供一致的方式來保護、連接與監控微服務，而且服務網格非常擅長解決執行這些容器與微服務時的營運挑戰與問題。

#### 服務網格的優點

服務網格提供下列優點：

1. 可觀測性

它會產生追蹤與遙測指標，讓你容易了解自己的系統，並快速找出任何問題的根本原因。

2. 專門的安全功能

它提供的安全功能能迅速識別進入你叢集的任何有害流量，且若正確實作，還能保護網路內的服務。它也可以協助你透過 mTLS、ingress 與 egress 控制等來管理安全。

3. 以 mTLS 保護微服務的能力

由於保護微服務很困難，有許多工具處理微服務安全。然而，對於處理網路內傳輸中流量的加密，服務網格是最優雅的解決方案。

它以服務之間流量的雙向 TLS（mutual TLS，mTLS）加密提供防禦，網格可以自動加密與解密請求與回應，讓應用程式開發人員免於這項負擔。網格也可以透過優先重複使用既有的持久連線來提升效能，減少建立運算成本高昂之新連線的需求。有了服務網格，你可以保護傳輸中的流量，也能為每個微服務建立強健的、以身分為基礎的驗證與授權。

我們看到服務網格對企業公司很有價值，因為網格讓你能看到各服務之間的 mTLS 是否已啟用並正常運作。此外，如果安全狀態改變，你可以立即收到警報。

4. Ingress 與 egress 控制

它讓你能在有害流量通過網格時加以監控與處理。例如，如果 Istio 以 ingress 控制器的身分與 Kubernetes 整合，它可以負責 ingress 的負載平衡。這讓防禦者能在邊界以 ingress 規則加上一層安全，而 egress 控制則讓你能看到並管理外部服務，並控制你的服務如何與流量互動。

5. 營運控制

它可以協助安全與平台團隊設定正確的宏觀控制來強制執行存取控制，同時讓開發人員能在這些護欄之內進行所需的自訂，以快速推進。

6. 管理 RBAC 的能力

服務網格可協助防禦者實作強健的角色型存取控制（RBAC）系統，這可說是大型工程組織中最關鍵的需求之一。即使是安全的系統，也可能輕易被權限過大的使用者或員工繞過，而 RBAC 系統可以：

- 將特權使用者限制在執行工作職責所需的最小權限
- 確保對系統的存取預設設為「全部拒絕（deny all）」
- 協助開發人員確保已備有詳述角色與職責的適當文件，這是企業中最關鍵的安全考量之一。

#### 安全網格的缺點

雖然服務網格有許多優點，它們也帶來一組獨特的挑戰，以下列出其中幾項：

- 增加一層新的複雜度

當代理（proxy）、sidecar 與其他元件被引入已經很精密的環境時，會大幅增加開發與營運的複雜度。

- 需要額外的專業知識

如果在 Kubernetes 等編排器之上加入 Istio 這類網格，營運人員需要成為這兩種技術的專家。

- 基礎架構可能被拖慢

由於服務網格是一種侵入性且錯綜複雜的技術，它可能大幅拖慢架構。

- 需要採用另一個平台

由於服務網格具侵入性，它們迫使開發人員與營運人員適應一個高度主觀的（opinionated）平台，並遵循其規則。

### 實作集中式政策管理

有許多專案能為 Kubernetes 叢集提供集中式政策管理，包括 [Open Policy Agent](https://www.openpolicyagent.org/)（OPA）專案、[Kyverno](https://kyverno.io/)，或 [Validating Admission Policy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/)（一項在 1.30 正式發行（GA）的內建功能）。為了提供有一定深度的範例，本 Cheat Sheet 將著重於 OPA。

OPA 始於 2016 年，目的是在不同技術與系統之間統一政策的強制執行，並且可用來在 Kubernetes 等平台上強制執行政策。目前，OPA 是 CNCF 的孵化中專案。它可以建立一種統一的方法，在整個技術堆疊中強制執行安全政策。雖然開發人員可以用 RBAC 與 Pod security policies 對叢集施加細粒度的控制，但這些技術只適用於叢集，而不適用於叢集之外。

由於 OPA 是通用、與領域無關的政策強制執行工具，且不以任何其他專案為基礎，其政策查詢與決策並不遵循特定格式。因此它可以與 API、Linux SSH daemon、Ceph 等物件儲存整合，而且只要能提供所需的資料，你就可以使用任何有效的 JSON 資料作為請求屬性。OPA 讓你選擇什麼是輸入、什麼是輸出，例如，你可以選擇讓 OPA 回傳 True 或 False 的 JSON 物件、數字、字串，甚至是複雜的資料物件。

#### OPA 最常見的使用案例

##### 用於應用程式授權的 OPA

OPA 可為開發人員提供一項已開發完成的授權技術，讓團隊不必從頭開發。它使用專為撰寫與強制執行規則而打造的宣告式政策語言，例如「Alice 可以寫入這個儲存庫」或「Bob 可以更新這個帳戶」。這項技術提供一套豐富的工具，讓開發人員能將政策整合到其應用程式中，也讓終端使用者能為其租戶建立政策。

如果你已經有自行開發的應用程式授權解決方案，你可能不想換成 OPA。但如果你想透過改用能隨微服務擴展、並讓你分解單體式應用程式的解決方案來提升開發效率，你將需要一個分散式授權系統，而 OPA（或相關的競爭產品之一）可能就是答案。

##### 用於 Kubernetes 准入控制的 OPA

由於 Kubernetes 讓開發人員對傳統上各自獨立的「運算、網路與儲存」擁有極大的控制權，他們可以用它依自己想要的方式精確地設定網路，也依自己想要的方式精確地設定儲存。但這表示管理員與安全團隊必須確保開發人員不會搬石頭砸自己（或鄰居）的腳。

OPA 可以處理這些安全顧慮，讓安全人員建立下列政策：要求所有容器映像檔都來自受信任的來源、防止開發人員以 root 身分執行軟體、確保儲存一律標記加密位元，且儲存不會僅因 pod 被重新啟動就被刪除，以及限制網際網路存取等。

它也可以讓管理員確保政策的變更不會無意間弊大於利。OPA 直接整合到 Kubernetes API 伺服器中，對於准入政策判定不屬於叢集的任何資源（無論是與運算、網路、儲存等相關），它都有完全的權限予以拒絕。此外，政策可以在帶外（out-of-band）執行以監控結果，而且如果開發人員需要及早的回饋，OPA 的政策可以在開發生命週期的早期就公開（例如 CICD pipeline 甚至開發人員的筆電上）。

##### 用於服務網格授權的 OPA

最後，OPA 可以規範服務網格架構的使用。管理員經常透過在服務網格中建立政策，來確保符合法規遵循的要求，即使這涉及修改原始碼。即使你並未嵌入 OPA 來實作應用程式授權邏輯（上述最主要的使用案例），你也可以透過在服務網格中放入授權政策，來控制微服務的 API。但如果你的動機是安全，你可以在服務網格中實作政策，以限制微服務架構內的橫向移動。

### 限制叢集上的資源使用

使用 Kubernetes [ResourceQuota](https://kubernetes.io/docs/concepts/policy/resource-quotas/) 限制命名空間內資源請求、限制與物件數量的總量，以降低租戶之間資源耗盡的風險。這是一項內建的准入控制；不需要 OPA。

使用 [LimitRange](https://kubernetes.io/docs/concepts/policy/limit-range/) 設定每個 Pod 或每個容器的最小與最大配置，以及預設的請求或限制。ResourceQuota 不會提供這些預設值，也不會強制每個 Pod 的最小配置。

下面的範例允許命名空間中最多有四個非終止（non-terminal）的 Pod。在這些 Pod 中，CPU 請求總量不能超過 1 CPU，記憶體請求總量不能超過 1 GiB；CPU 限制總量不能超過 2 CPU，記憶體限制總量不能超過 2 GiB。這些是命名空間的總量，而不是每個 Pod 的範圍。

`compute-resources.yaml`：

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: compute-resources
spec:
  hard:
    pods: "4"
    requests.cpu: "1"
    requests.memory: 1Gi
    limits.cpu: "2"
    limits.memory: 2Gi
```

將資源配額指派給命名空間：

```bash
kubectl create -f ./compute-resources.yaml --namespace=myspace
```

關於設定資源配額的更多資訊，請參閱 <https://kubernetes.io/docs/concepts/policy/resource-quotas/> 的 Kubernetes 文件。

### 使用 Kubernetes 網路政策控制 pod 與叢集之間的流量

遭入侵的應用程式可能攻擊相鄰的應用程式。預設情況下，Pod 在 ingress 與 egress 上都是非隔離的。請為你需要限制的每個方向設定政策；允許入站流量本身並不會設定出站政策。

強烈建議開發人員實作網路分段（network segmentation），因為它是一項關鍵的安全控制，可確保容器只能與其他經核准的容器通訊，並防止攻擊者在容器之間進行橫向移動。然而，由於容器網路身分（IP）的「動態」特性，在雲端中套用網路分段頗具挑戰。

請使用目前的 [`networking.k8s.io/v1` NetworkPolicy API](https://kubernetes.io/docs/concepts/services-networking/network-policies/)。你的叢集必須使用會強制執行 NetworkPolicy 的網路外掛；若沒有這種外掛，單獨建立該資源不會有任何效果。

請注意，[`hostNetwork` Pod 的 NetworkPolicy 行為取決於網路外掛](https://kubernetes.io/docs/concepts/services-networking/network-policies/#networkpolicy-and-hostnetwork-pods)；請驗證其強制執行情況，而不要假設這些 Pod 會獲得與其他 Pod 相同的隔離。

這個示意性的 ingress 政策選取 `tenant-a` 中的 `segment=backend` Pod，並允許來自同一命名空間中 `segment=frontend` Pod 的 TCP 連接埠 80。政策是累加的：另一項政策可以允許額外的流量。此政策並不限制 egress，且來自 Pod 自身節點的流量仍然被允許。

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol1
  namespace: tenant-a
spec:
  podSelector:
    matchLabels:
      segment: backend
  policyTypes:
    - Ingress
  ingress:
    - from:
        - podSelector:
            matchLabels:
              segment: frontend
      ports:
        - port: 80
          protocol: TCP
```

關於設定網路政策的更多資訊，請參閱 <https://kubernetes.io/docs/concepts/services-networking/network-policies> 的 Kubernetes 文件。

### 保護資料

#### 讓機密維持為機密

了解憑證與金鑰等敏感資料在你的基礎架構中如何儲存與存取，是很重要的。Kubernetes 將它們保存在「secret」中，這是一個包含密碼或權杖等敏感資料的小型物件。

最好將機密掛載到容器中的唯讀磁碟區，而不是以環境變數的方式公開。此外，機密必須與映像檔或 pod 分開保存，否則任何能存取映像檔的人也能存取機密，即使 pod 無法存取另一個 pod 的機密。處理多個程序且對外公開的複雜應用程式，在這方面特別脆弱。

#### 靜態加密機密

請一律使用經過充分審查的備份與加密解決方案來加密你的備份，並在可能時考慮使用全磁碟加密，因為 etcd 資料庫包含所有可透過 Kubernetes API 存取的資訊。對此資料庫的存取，可能讓攻擊者對你叢集的狀態有重大的可見度。

Kubernetes [支援靜態加密](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) etcd 中的 Secret 資源，但 API 伺服器預設儲存資源時並沒有靜態加密。請將非 `identity` 的加密提供者設定為 Secret 的第一個提供者，並[重寫現有的 Secret](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/#ensure-all-secrets-are-encrypted)，以加密先前儲存的資料。這有助於保護機密免於遭到對 etcd 或備份的讀取存取，但如果攻擊者同時取得解密金鑰，就無法保護它們。

#### Kubernetes Secret 資源的替代方案

由於外部機密管理器可以儲存與管理你的機密，而不是將它們儲存在 Kubernetes Secrets 中，你可能想考慮這個安全替代方案。相較於使用 Kubernetes Secrets，管理器提供許多好處，包括能夠跨多個叢集（或雲端）處理機密，以及集中控制與輪替機密的能力。

關於 Secrets 及其替代方案的更多資訊，請參閱 <https://kubernetes.io/docs/concepts/configuration/secret/> 的文件。

另請參閱 [Secrets Management](Secrets_Management_Cheat_Sheet.md) cheat sheet，了解管理機密的更多細節與最佳實務。

#### 找出外洩的機密

我們強烈建議你依據「最小權限」原則審視容器上存在的機密資料，並評估遭入侵所帶來的風險。

請記住，[Trivy](https://github.com/aquasecurity/trivy) 與 [Gitleaks](https://github.com/gitleaks/gitleaks) 等開源工具，可以掃描容器檔案系統中的敏感資源，例如 API 權杖、密碼與金鑰。任何能存取未加密容器檔案系統的使用者，無論是在建置期間、靜態存放於登錄庫或備份中，還是執行時，都可以存取這類資源。

## Kubernetes 安全最佳實務：執行階段

當 Kubernetes 基礎架構進入執行階段時，容器化的應用程式會面臨一連串新的安全挑戰。你必須取得對執行中環境的可見度，才能在威脅出現時偵測並回應。

如果你在建置與部署階段就主動保護你的容器與 Kubernetes 部署，就能大幅降低執行階段發生安全事件的可能性，以及後續回應所需的心力。

首先，監控與安全最相關的容器活動，包括：

- 程序活動
- 容器化服務之間的網路通訊
- 容器化服務與外部用戶端和伺服器之間的網路通訊

由於容器與 Kubernetes 的宣告式特性，透過觀察容器行為來偵測異常，通常比在虛擬機器中更容易。這些屬性讓人更容易洞察你部署了什麼，以及預期的活動為何。

### 使用 Pod Security Admission 防止部署有風險的容器／Pod

[Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 讓叢集管理員能對 Kubernetes 叢集中的 pod 強制執行 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)。

建議將 `baseline` 等級作為所有 pod 的最低安全要求，以確保整個叢集有標準的安全水準。然而，叢集應努力套用遵循 pod 強化最佳實務的 `restricted` 等級。

關於設定 Pod Security Admission 的更多資訊，請參閱 <https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-admission-controller/> 的文件。

### 容器執行階段安全

如果容器在執行階段已被強化，安全團隊就有能力在容器或工作負載處於執行狀態時，偵測並回應威脅與異常。通常，這是透過攔截底層系統呼叫並尋找可能顯示遭入侵的事件來進行。應觸發警報的事件範例包括：

- 在容器內執行 shell
- 容器掛載主機上的敏感路徑，例如 /proc
- 在執行中的容器內意外讀取敏感檔案，例如 /etc/shadow
- 建立對外的網路連線

Sysdig 的 Falco 等開源工具，可為防禦者提供大量現成的偵測規則，也能建立自訂規則，協助營運人員快速上手容器執行階段安全。

### 容器沙箱（Container Sandboxing）

當容器執行階段被允許直接呼叫主機核心時，核心通常會與硬體和裝置互動來回應請求。雖然 Cgroups 與命名空間為容器提供一定程度的隔離，核心仍然呈現很大的攻擊面。當防禦者必須處理多租戶且高度不受信任的叢集時，他們通常會加入額外的沙箱層，以確保不存在容器逃逸與核心漏洞利用。以下我們將探討幾種有助於進一步將執行中容器與主機核心隔離的開源技術：

- Kata Containers：Kata Containers 是一個開源專案，使用精簡的 VM 來維持最小的資源占用並最大化效能，最終將容器進一步隔離。
- gVisor：gVisor 是比 VM（即使是精簡過的）更輕量的核心。它是以 Go 撰寫的獨立核心，位於容器與主機核心之間。它是強大的沙箱：gVisor 支援來自容器的約 70% Linux 系統呼叫，但對主機核心僅使用約 20 個系統呼叫。
- Firecracker：它是在使用者空間執行的超輕量 VM。由於它被 seccomp、cgroup 與命名空間政策鎖定，系統呼叫非常有限。Firecracker 是以安全為考量打造的，但它可能無法支援所有 Kubernetes 或容器執行階段的部署。

### 防止容器載入不需要的核心模組

由於 Linux 核心在某些情況下（例如附加硬體或掛載檔案系統時）會在需要時自動從磁碟載入核心模組，這可能成為重大的攻擊面。與 Kubernetes 特別相關的是，即使是非特權程序，也只要建立適當類型的 socket，就能導致載入某些與網路協定相關的核心模組。這種情況可能讓攻擊者利用管理員以為沒在使用的核心模組中的安全漏洞。

若要防止特定模組被自動載入，你可以從節點解除安裝它們，或加入規則來封鎖它們。在大多數 Linux 發行版上，你可以建立像 `/etc/modprobe.d/kubernetes-blacklist.conf` 這樣的檔案，內容如下：

```conf
# DCCP is unlikely to be needed, has had multiple serious
# vulnerabilities, and is not well-maintained.
blacklist dccp

# SCTP is not used in most Kubernetes clusters, and has also had
# vulnerabilities in the past.
blacklist sctp
```

若要更一般性地封鎖模組載入，你可以使用 Linux Security Module（例如 SELinux），完全拒絕容器的 module_request 權限，使核心在任何情況下都不會為容器載入模組。（Pod 仍然可以使用手動載入的模組，或由核心代表某個權限更高的程序所載入的模組。）

### 比較並分析同一部署之 pod 中不同的執行階段活動

當容器化的應用程式為了高可用性、容錯或擴展的原因而被複製時，這些副本的行為應該幾乎完全相同。如果某個副本與其他副本有顯著的偏差，防禦者會想要進一步調查。你的 Kubernetes 安全工具應與其他外部系統（電子郵件、PagerDuty、Slack、Google Cloud Security Command Center、SIEM [security information and event management] 等）整合，並運用部署的標籤或註解，在偵測到潛在威脅時，警示負責特定應用程式的團隊。如果你選擇使用商業的 Kubernetes 安全廠商，它們應支援與外部工具的各種整合。

### 監控網路流量以限制不必要或不安全的通訊

容器化的應用程式通常大量使用叢集網路，因此觀察作用中的網路流量，是了解應用程式之間如何互動並找出非預期通訊的好方法。你應該觀察作用中的網路流量，並將該流量與你的 Kubernetes 網路政策所允許的內容進行比較。

同時，將作用中的流量與所允許的內容比較，也能提供你有關「並未發生、但被允許」之事的寶貴資訊。有了這些資訊，你可以進一步收緊所允許的網路政策，移除多餘的連線並縮小整體攻擊面。

<https://github.com/kinvolk/inspektor-gadget> 或 <https://github.com/deepfence/PacketStreamer> 等開源專案可能對此有幫助，而商業安全解決方案則提供程度不一的容器網路流量分析。

### 如果遭入侵，將可疑的 pod 縮減為零

使用 Kubernetes 原生的控制，將可疑的 pod 縮減（scale）為零，或終止後重新啟動遭入侵應用程式的實例，以遏止成功的入侵。

### 經常輪替基礎架構憑證

機密或憑證的存活期越短，攻擊者就越難利用該憑證。請為憑證設定較短的存活期，並自動化其輪替。使用能控制所簽發權杖有效時間的驗證提供者，並盡可能使用較短的存活期。如果你在外部整合中使用服務帳號權杖，請規劃經常輪替這些權杖。例如，一旦引導（bootstrap）階段完成，用於設定節點的引導權杖就應被撤銷，或移除其授權。

### 日誌

Kubernetes 並未提供原生的持久日誌儲存解決方案。應用程式應寫入標準輸出與標準錯誤串流；kubelet 會擷取這些串流，並由叢集層級的日誌傳送代理程式（常見的是 [Fluent Bit](https://fluentbit.io/) 或 Fluentd）將它們轉送到集中式後端。完整的概況（包括節點與 sidecar 模式）請參閱 Kubernetes 文件中的 [Logging Architecture](https://kubernetes.io/docs/concepts/cluster-administration/logging/)。

#### 啟用稽核日誌

[Kubernetes 稽核日誌](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)會依據稽核政策記錄對 kube-apiserver 的請求：誰發出請求、請求了什麼，以及何時。請啟用稽核日誌，並將稽核日誌傳送到叢集外部安全、僅可附加（append-only）的目的地，這樣取得叢集存取權的攻擊者就無法竄改稽核軌跡。

稽核日誌僅涵蓋對 API 伺服器的請求。`nodes/proxy` 權限賦予的是[繞過稽核日誌與准入控制的 kubelet API 權限](https://kubernetes.io/docs/concepts/security/rbac-good-practices/#access-to-proxy-subresource-of-nodes)：直接傳送給 kubelet 的請求永遠不會出現在稽核日誌中。不要依賴稽核日誌偵測以這種方式執行的命令；請避免授予 proxy 權限，並限制對 kubelet 連接埠的網路存取（請見[限制對 Kubelet 的存取](#limiting-access-to-the-kubelets)）。

請監控稽核日誌中的授權失敗（`responseStatus.code` 403，原因 `Forbidden`）。授權失敗的暴增，可能表示攻擊者正在測試遭竊或權限過廣的憑證。

#### 定義稽核政策

請使用 `--audit-policy-file` 旗標將稽核政策檔案傳給 kube-apiserver。如果省略該旗標，就不會記錄任何事件。政策由上而下評估；第一個相符的規則會設定該事件的稽核層級。

四種稽核層級，直接取自[稽核文件](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)，如下：

- **None** - 不記錄符合此規則的事件
- **Metadata** - 記錄事件及其中繼資料（請求的使用者、時間戳記、資源、動詞等），但不記錄請求或回應本體
- **Request** - 記錄事件及請求中繼資料與本體，但不記錄回應本體；這不適用於非資源請求
- **RequestResponse** - 記錄事件及請求中繼資料、請求本體與回應本體；這不適用於非資源請求

請僅以 `Metadata` 層級記錄 `secrets` 與 `configmaps`。`Request` 與 `RequestResponse` 會記錄請求與回應本體，這會將機密值寫入稽核日誌。由於第一個相符的規則優先，請將此規則放在任何更廣泛的 `Request` 或 `RequestResponse` 規則之上，就像文件中的[範例政策](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/#audit-policy)對 `secrets` 所做的那樣。

#### 事件

[Kubernetes Events](https://kubernetes.io/docs/reference/kubernetes-api/cluster-resources/event-v1/) 記錄整個叢集的狀態變更與錯誤（超出資源配額、映像檔拉取失敗、探測失敗、排程器決策），並可使用 `kubectl get events -n <namespace>` 查詢。事件預設在一小時後過期（由 [kube-apiserver](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/) 上的 `--event-ttl` 旗標控制），並不能取代稽核日誌，但它們是偵測異常工作負載行為的有用訊號。

## 在雲端供應商上保護託管的 Kubernetes 服務

Amazon EKS、Google Kubernetes Engine（GKE）與 Azure Kubernetes Service（AKS）等託管服務會為你執行控制平面。你仍然擁有叢集設定、工作負載與大部分節點的安全，且各供應商的預設值不同。關於共同責任模型，請參閱[避免託管服務安全的缺口](Secure_Cloud_Architecture_Cheat_Sheet.md#avoid-gaps-in-managed-service-security)，並依照[保護 Kubernetes 主機](#securing-kubernetes-hosts)所述讓節點池保持修補。

- **限制對 API 伺服器的網路存取。**除非你加以限制，否則這三家供應商的控制平面都可從網際網路連到。網路控制限制誰能連到它，但[驗證與 RBAC](#controlling-access-to-the-kubernetes-api) 仍決定他們能做什麼。
    - **EKS：**API 伺服器端點[預設為公開](https://docs.aws.amazon.com/eks/latest/userguide/cluster-endpoint.html)。請啟用私有端點，並關閉公開存取，或將其限制在受信任的公開存取 CIDR。
    - **AKS：**API 伺服器[預設會取得公開 IP 位址](https://learn.microsoft.com/en-us/azure/aks/api-server-authorized-ip-ranges)。請使用私有叢集，或只允許經授權的 IP 範圍。
    - **GKE：**Google 建議使用[以 DNS 為基礎的端點](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/network-isolation#dns-based_endpoint)，它預設可從公開網際網路連到，並由 IAM 控制。僅將存取權授予需要的身分，並加入 VPC Service Controls 進行以網路為基礎的限制。若使用以 IP 為基礎的端點，請使用[授權網路](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/network-isolation#how_authorized_networks_work)，或僅公開內部端點。
- **檢查誰能透過雲端 IAM 管理叢集。**
    - **EKS：**以[存取項目（access entries）](https://docs.aws.amazon.com/eks/latest/userguide/access-entries.html)審查 IAM 存取，包括授予叢集建立者的 cluster-admin 存取權。如果叢集仍使用 `aws-auth` ConfigMap，也請審查這些對應，因為自訂對應不會自動遷移到存取項目。
    - **AKS：**[停用本機帳號](https://learn.microsoft.com/en-us/azure/aks/local-accounts)。否則即使整合了 Microsoft Entra，`--admin` 憑證仍會作為無法稽核的後門持續可用。在既有的叢集上，也要輪替叢集憑證，因為停用本機帳號並不會撤銷已經簽發的憑證。
    - **GKE：**即使沒有 RBAC 權限，僅憑 IAM 權限就足以操作叢集資源（[GKE access control](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/access-control)）。
- **為每個工作負載提供其專屬的雲端身分。**在 EKS 上使用 [EKS Pod Identity](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html) 或 [IAM roles for service accounts](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html)，在 GKE 上使用 [Workload Identity Federation for GKE](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/workload-identity)，在 AKS 上使用 [Microsoft Entra Workload ID](https://learn.microsoft.com/en-us/azure/aks/workload-identity-overview)。不要將工作負載權限授予節點身分，因為該節點上的每個 pod 都能使用它們。
- **封鎖 pod 對節點中繼資料端點的存取。**能連到它的 pod 可以使用節點的雲端憑證（請見 [IMDSv2 in AWS](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#imdsv2-in-aws)）。使用 `hostNetwork: true` 的 Pod 在 [EKS](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html) 與 [GKE](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/workload-identity#restrictions) 上仍保有中繼資料存取，且[網路政策可能不適用於它們](https://kubernetes.io/docs/concepts/services-networking/network-policies/#networkpolicy-and-hostnetwork-pods)，所以請以 [Baseline 設定檔](#utilize-pod-security-standards-and-the-built-in-pod-security-admission-controller-to-enforce-container-privilege-levels)對不受信任的工作負載禁止使用主機網路。
    - **EKS：**依照 [EKS 最佳實務指南](https://docs.aws.amazon.com/eks/latest/best-practices/identity-and-access-management.html)的建議，僅要求 IMDSv2，且 hop count 為 1。這會讓仍在讀取 IMDS 的 pod 與附加元件（add-on）失效，因為它們的權杖請求會逾時。在應用程式需要 IMDS 的地方，AWS 建議 hop limit 為 2，這能讓這些節點上的 pod 再次連到它。不要停用執行個體中繼資料，因為節點元件依賴它。
    - **AKS：**所有 pod [預設](https://learn.microsoft.com/en-us/azure/aks/imds-restriction)都可連到 IMDS。依照 [AKS 叢集安全最佳實務](https://learn.microsoft.com/en-us/azure/aks/operator-best-practices-cluster-security#restrict-access-to-instance-metadata-api)的建議，在每個使用者命名空間中加入網路政策，封鎖 pod 對 `169.254.169.254` 的 egress。這需要在叢集上啟用[網路政策引擎](https://kubernetes.io/docs/concepts/services-networking/network-policies/#prerequisites)；沒有它，該政策不會有任何效果。
    - **GKE：**[GKE 中繼資料伺服器](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/workload-identity#restrictions)會阻止 pod 連到 Compute Engine 中繼資料伺服器，但僅限於啟用它的節點池。請在每個節點池上都啟用它。
- **開啟控制平面稽核日誌**，並依照[啟用稽核日誌](#enable-audit-logging)所述使用它們。
    - **EKS：**[控制平面日誌](https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html)預設不會傳送到 CloudWatch Logs。請啟用 `audit` 日誌類型。
    - **AKS：**控制平面日誌僅透過[診斷設定](https://learn.microsoft.com/en-us/azure/aks/monitor-aks#aks-control-plane-resource-logs)收集。請啟用 `kube-audit` 類別。`kube-audit-admin` 成本較低，但它排除了 get 與 list 事件，例如讀取 Secret。
    - **GKE：**大致上，create、update 與 delete 請求會進入永遠啟用的 Admin Activity 稽核日誌，而 get 與 list 請求則進入預設關閉的 [Data Access 稽核日誌](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/audit-policy#gke-audit-policy)，因此請[啟用它們](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/audit-logging#enabling_audit_logging)。
- **對叢集進行基準測試。**[CIS](https://www.cisecurity.org/benchmark/kubernetes) 發布了 EKS、GKE 與 AKS 的基準。[kube-bench](https://github.com/aquasecurity/kube-bench) 可以執行它們，但在託管叢集上，它只檢查工作節點，而不檢查由供應商執行的控制平面（[kube-bench docs](https://github.com/aquasecurity/kube-bench/blob/main/docs/running.md)）。對於 EKS，[hardeneks](https://github.com/aws-samples/hardeneks) 會依據 EKS 最佳實務檢查叢集，而 DataDog 的 [Managed Kubernetes Auditing Toolkit](https://github.com/DataDog/managed-kubernetes-auditing-toolkit) 可找出常見的安全問題。

## 供應鏈安全

容器供應鏈安全對於防止利用軟體交付流程漏洞的攻擊至關重要。遭入侵的供應鏈可能導致惡意程式碼被部署到正式環境，進而可能影響數千個容器與應用程式。更廣泛的指引請參閱 [OWASP Software Supply Chain Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Software_Supply_Chain_Security_Cheat_Sheet.html)。

Kubernetes 環境中的供應鏈攻擊通常針對：

- 基礎映像檔與相依套件
- 建置流程與 CI/CD pipeline
- 容器登錄庫
- 部署 manifest 與 Helm chart
- 第三方函式庫與套件

近期備受矚目的攻擊（SolarWinds、Codecov、ua-parser-js）顯示了供應鏈遭入侵的嚴重衝擊。

### 保護容器供應鏈的最佳實務

1. 使用受信任的基礎映像檔：從信譽良好來源的最小化、經驗證的基礎映像檔開始，以減少漏洞。
2. 實施映像檔掃描：使用 Clair、Trivy 或 Aqua Security 等工具，定期掃描容器映像檔的漏洞。
3. 保護 CI/CD pipeline：確保建置流程是安全的，並具備適當的存取控制與監控。
4. 簽署並驗證映像檔：遵循[程式碼簽章指引](Software_Supply_Chain_Security_Cheat_Sheet.md#enforce-code-signing)，並使用 Notary 或 Cosign 等映像檔簽章工具，確保容器映像檔的完整性。
5. 使用私有登錄庫：將容器映像檔儲存在具存取控制的私有登錄庫中，以防止未經授權的存取。
6. 監控漏洞：持續監控相依套件與基礎映像檔中的新漏洞。
7. 實作執行階段安全：使用工具監控容器在執行階段的行為並偵測異常。

## 結語

### 儘早將安全嵌入容器生命週期

你必須將安全更早地整合到容器生命週期中，並確保安全與 DevOps 團隊之間的一致與共同目標。安全可以（也應該）成為推動者，讓你的開發人員與 DevOps 團隊能有信心地建置並部署在擴展性、穩定性與安全性上都已準備好上線的應用程式。

### 使用 Kubernetes 原生的安全控制以降低營運風險

只要有可用，就善用 Kubernetes 內建的原生控制來強制執行安全政策，讓你的安全控制不會與編排器發生衝突。與其使用第三方代理或 shim 來強制執行網路分段，你可以使用 [Kubernetes 網路政策](https://kubernetes.io/docs/concepts/services-networking/network-policies/)來控制被允許的第 3/4 層 ingress 與 egress 流量。請注意，NetworkPolicy 需要一個實作並強制執行 NetworkPolicy 的網路外掛，而且它們不提供加密或驗證。

### 運用 Kubernetes 提供的情境來排定修補工作的優先順序

請注意，在蔓延的 Kubernetes 環境中，手動分類（triage）安全事件與政策違規非常耗時。

例如，含有嚴重度分數為 7 或更高之漏洞的部署，如果該部署包含特權容器且對網際網路開放，就應提高其修補優先順序；但如果它位於測試環境並支援非關鍵的應用程式，則應調降優先順序。

![Kubernetes Architecture](../assets/Kubernetes_Architecture.png)

## 參考資料

- [Kubernetes: Securing a Cluster](https://kubernetes.io/docs/tasks/administer-cluster/securing-a-cluster)
- [Kubernetes Security Checklist](https://kubernetes.io/docs/concepts/security/security-checklist/)
