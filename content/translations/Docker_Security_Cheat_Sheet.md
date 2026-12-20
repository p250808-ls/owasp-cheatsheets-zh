# Docker 安全 Cheat Sheet

## 簡介

Docker 是最受歡迎的容器化技術。若使用得當，相較於直接在主機系統上執行應用程式，它能提升安全性。然而，某些錯誤的設定可能降低安全等級，或引入新的漏洞。

本 cheat sheet 的目的，是提供一份簡明的常見安全錯誤與最佳實務清單，協助你保護 Docker 容器的安全。

## 規則

### 規則 \#0：保持主機與 Docker 為最新版本

為了防範已知的容器逃逸漏洞，例如 [Leaky Vessels](https://snyk.io/blog/cve-2024-21626-runc-process-cwd-container-breakout/)（通常會讓攻擊者取得主機的 root 存取權），保持主機與 Docker 為最新版本至關重要。這包括定期更新主機核心以及 Docker Engine。

這是因為容器與主機共用核心。如果主機的核心有漏洞，容器也會有漏洞。例如，核心權限提升的攻擊程式 [Dirty COW](https://github.com/scumjr/dirtycow-vdso)，即使在隔離良好的容器內執行，仍會在有漏洞的主機上取得 root 存取權。

僅更新主機與 Docker 並不足夠。容器映像檔內的軟體（基底映像檔、作業系統套件與應用程式相依套件），只有在映像檔被重新建置並重新部署時才會被修補；執行中的容器不會就地更新（[NIST SP 800-190](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf) §3.1.1）。應有明確定義的流程，定期重新建置映像檔，並重新部署更新後的版本。也要淘汰過時的映像檔：[NIST SP 800-190](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf) §4.2.2 建議從登錄庫（registry）中清除有漏洞的映像檔，並部署特定的映像檔版本，因為陳舊的映像檔會讓意外部署已知有漏洞版本的可能性增加（§3.2.2）。關於偵測映像檔中的漏洞，請見[規則 \#9](#rule-9-integrate-container-scanning-tools-into-your-cicd-pipeline)與[規則 \#13](#rule-13-enhance-supply-chain-security)。

### 規則 \#1：不要公開 Docker 守護行程（daemon）的 socket（即使是對容器）

Docker socket _/var/run/docker.sock_ 是 Docker 所監聽的 UNIX socket。這是 Docker API 的主要入口。此 socket 的擁有者是 root。讓某人存取它，等同於給予他對你主機不受限制的 root 存取權。

**不要啟用 _tcp_ Docker 守護行程 socket。** 如果你以 `-H tcp://0.0.0.0:XXX` 或類似方式執行 docker 守護行程，你就公開了未加密且未驗證的、對 Docker 守護行程的直接存取；如果主機連上網際網路，這意味著你電腦上的 docker 守護行程可被公開網際網路上的任何人使用。
如果你真的、**真的**必須這麼做，你應該保護它。請依照 [Docker 官方文件](https://docs.docker.com/engine/reference/commandline/dockerd/#daemon-socket-option)了解如何做。

**不要將 _/var/run/docker.sock_ 公開給其他容器**。如果你以 `-v /var/run/docker.sock://var/run/docker.sock` 或類似方式執行你的 docker 映像檔，你應該更改它。以唯讀方式掛載 socket 並不會讓 Docker API 變成唯讀：能連上 socket 的行程仍可傳送修改容器或主機的請求。Docker 預設授予對所有守護行程指令的存取權；檔案系統掛載旗標無法取代 [API 授權](https://docs.docker.com/engine/extend/plugins_authorization/)。在 docker compose 檔案中的對應寫法類似這樣：

```yaml
volumes:
  - "/var/run/docker.sock:/var/run/docker.sock"
```

### 規則 \#2：設定使用者

將容器設定為使用非特權使用者，是防止權限提升攻擊的最佳方式。這可以用以下三種不同方式完成：

1. 在執行時使用 `docker run` 指令的 `-u` 選項，例如：

```bash
docker run -u 4000 alpine
```

2. 在建置時。只要在 Dockerfile 中新增使用者並使用它即可。例如：

```dockerfile
FROM alpine
RUN groupadd -r myuser && useradd -r -g myuser myuser
#    <HERE DO WHAT YOU HAVE TO DO AS A ROOT USER LIKE INSTALLING PACKAGES ETC.>
USER myuser
```

3. 在 [Docker 守護行程](https://docs.docker.com/engine/security/userns-remap/#enable-userns-remap-on-the-daemon)中啟用使用者命名空間（user namespace）支援（`--userns-remap=default`）

關於此主題的更多資訊，請見 [Docker 官方文件](https://docs.docker.com/engine/security/userns-remap/)。為了額外的安全性，你也可以在 rootless 模式下執行，這在[規則 \#11](#rule-11-run-docker-in-rootless-mode)中討論。

在 Kubernetes 中，這可以在 [Security Context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) 中使用 `runAsUser` 欄位搭配使用者 ID 來設定，例如：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: example
spec:
  containers:
    - name: example
      image: gcr.io/google-samples/node-hello:1.0
      securityContext:
        runAsUser: 4000 # <-- This is the pod user ID
```

身為 Kubernetes 叢集管理者，你可以使用內建的 [Pod Security admission controller](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 搭配 [`Restricted` 等級](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted)來設定強化的預設值；如果想要更高的客製化程度，可考慮使用 [Admission Webhooks](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-admission-webhooks) 或[第三方替代方案](https://kubernetes.io/docs/concepts/security/pod-security-standards/#alternatives)。

### 規則 \#3：限制能力（capabilities）（只授予容器所需的特定能力）

[Linux 核心能力（capabilities）](http://man7.org/linux/man-pages/man7/capabilities.7.html)是一組可由特權程序使用的權限。Docker 預設只以其中一部分能力執行。
你可以更改它，並捨棄某些能力（使用 `--cap-drop`）以強化你的 docker 容器，或在需要時新增某些能力（使用 `--cap-add`）。
切記不要以 `--privileged` 旗標執行容器——這會將所有 Linux 核心能力加到容器上。

最安全的設定是以 `--cap-drop all` 捨棄所有能力，然後只加入所需的能力。例如：

```bash
docker run --cap-drop all --cap-add CHOWN alpine
```

**請記住：不要以 _--privileged_ 旗標執行容器！！！**

在 Kubernetes 中，這可以在 [Security Context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) 中使用 `capabilities` 欄位來設定，例如：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: example
spec:
  containers:
    - name: example
      image: gcr.io/google-samples/node-hello:1.0
      securityContext:
        capabilities:
          drop:
            - ALL
          add: ["CHOWN"]
```

身為 Kubernetes 叢集管理者，你可以使用內建的 [Pod Security admission controller](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 搭配 [`Restricted` 等級](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted)來設定強化的預設值；如果想要更高的客製化程度，可考慮使用 [Admission Webhooks](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-admission-webhooks) 或[第三方替代方案](https://kubernetes.io/docs/concepts/security/pod-security-standards/#alternatives)。

### 規則 \#4：防止容器內的權限提升

務必以 `--security-opt=no-new-privileges` 執行你的 docker 映像檔，以防止權限提升。這會防止容器透過 `setuid` 或 `setgid` 二進位檔取得新的權限。

在 Kubernetes 中，這可以在 [Security Context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) 中使用 `allowPrivilegeEscalation` 欄位來設定，例如：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: example
spec:
  containers:
    - name: example
      image: gcr.io/google-samples/node-hello:1.0
      securityContext:
        allowPrivilegeEscalation: false
```

身為 Kubernetes 叢集管理者，你可以使用內建的 [Pod Security admission controller](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 搭配 [`Restricted` 等級](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted)來設定強化的預設值；如果想要更高的客製化程度，可考慮使用 [Admission Webhooks](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-admission-webhooks) 或[第三方替代方案](https://kubernetes.io/docs/concepts/security/pod-security-standards/#alternatives)。

### 規則 \#5：留意容器間的連線能力

容器間連線能力（Inter-Container Connectivity，icc）預設為啟用，允許所有容器透過 [`docker0` 橋接網路](https://docs.docker.com/network/drivers/bridge/)彼此通訊。與其對 Docker 守護行程使用會完全停用容器間通訊的 `--icc=false` 旗標，不如考慮定義特定的網路設定。這可以透過建立自訂的 Docker 網路，並指定哪些容器應連接到這些網路來達成。此方法能對容器通訊提供更細緻的控制。

關於設定容器通訊所用之 Docker 網路的詳細指引，請參考 [Docker 文件](https://docs.docker.com/network/#communication-between-containers)。

在 Kubernetes 環境中，可以使用 [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 定義規範叢集內 pod 之間互動的規則。這些政策提供了穩固的框架，用以控制 pod 彼此之間以及與其他網路端點之間如何通訊。此外，[Network Policy Editor](https://networkpolicy.io/) 簡化了網路政策的建立與管理，讓人更容易透過友善的使用者介面定義複雜的網路規則。

### 規則 \#5a：在使用 UFW 等防火牆時，將容器連接埠對應到主機要特別小心

[UFW（Uncomplicated Firewall）](https://ubuntu.com/server/docs/how-to/security/firewalls/#ufw-uncomplicated-firewall)是 Linux 上常用的主機型防火牆。一個常見的誤解是，防火牆規則會保護所有進入的流量——包括目的地為 Docker 容器的流量。然而，**Docker 直接管理它自己的 `iptables` 與 `nftables` 規則，並完全繞過 UFW**。請注意，其他使用 `iptables` 或 `nftables` 的工具也可能發生類似 UFW 的衝突。如果你使用其他防火牆工具，應檢查它們是否正常運作。

當你以 `-p 8000:8000` 發布連接埠時，Docker 會插入 `iptables` 規則，將該連接埠開放給**所有介面與所有來源位址**，而這些規則通常會在套用明確的防火牆 `DENY` 規則之前就被接受。因此，無論你設定了什麼 `DENY` 規則，流量都可能被放行，這可能在無意間將容器服務暴露到公開網際網路。

#### 建議的緩解措施

**選項 1 — 僅將發布的連接埠綁定到 localhost：**

將連接埠對應的主機端綁定到 `127.0.0.1`，使服務只能在本機存取，而不能從外部網路存取：

```bash
# Vulnerable: exposes port on all interfaces
docker run -p 8000:8000 myimage

# Safe: binds only to localhost
docker run -p 127.0.0.1:8000:8000 myimage
```

在 Docker Compose 檔案中：

```yaml
services:
  web:
    image: myimage
    ports:
      - "127.0.0.1:8000:8000"  # safe — localhost only
```

**選項 2 — 使用 `ufw-docker`（或同等工具），對 Docker 網路強制執行防火牆規則：**

具體針對 UFW，[ufw-docker](https://github.com/chaifeng/ufw-docker) 專案提供了一個指令碼與補充的 `iptables` 規則，修補 Docker 的網路，使其遵守 UFW 政策，讓你可以使用標準的 UFW 指令來控制往容器的流量：

```bash
# Install ufw-docker integration rules
sudo ufw-docker install

# Allow external access to a specific container port
sudo ufw-docker allow mycontainer 8000/tcp
```

關於 Docker 如何與主機防火牆互動的更深入說明，請參考 [Docker 與 iptables 文件](https://docs.docker.com/engine/network/packet-filtering-firewalls/)。

#### Docker Swarm

選項 1 不適用於 Swarm 服務：以 `docker service create --publish` 或 `docker stack deploy` 發布的連接埠，無法綁定到單一主機 IP（[moby/moby#26696](https://github.com/moby/moby/issues/26696)）。

- **發布：** 在預設的 ingress 路由網格（routing mesh）下，發布的連接埠會在 swarm 中每個節點的每個 IP 位址上監聽（[Docker 文件，routing mesh](https://docs.docker.com/engine/swarm/ingress/)）；`mode=host` 會繞過路由網格，但仍會在執行該任務之節點的所有介面上開放連接埠。只需要被其他服務存取的服務，不應被發布：請將它連接到 overlay 網路（可選用 [`--internal`](https://docs.docker.com/reference/cli/docker/network/create/)），並以服務名稱存取它。
- **防火牆：** 如果必須發布某個服務，節點上剩下的控制手段就是主機防火牆。兩種發布模式的進入 IPv4 流量都會經過 NAT，因此請在 [`DOCKER-USER` 鏈](https://docs.docker.com/engine/network/firewall-iptables/#add-iptables-policies-before-dockers-rules)中過濾，並以 conntrack 的 `--ctorigdstport` 比對發布的連接埠（[比對原始 IP 與連接埠](https://docs.docker.com/engine/network/firewall-iptables/#match-the-original-ip-and-ports-for-requests)），這對兩種模式都有效，或比對進入的介面或來源。不要依賴 `--dport`：在 `DOCKER-USER` 中，對於 `mode=host` 它看到的是容器連接埠，但對於 ingress 路由網格則是發布的連接埠，因為路由網格稍後會在任務的網路命名空間內改寫連接埠，所以寫在錯誤連接埠上的規則不會比對到任何東西，並讓服務保持暴露。
- **IPv6：** 路徑取決於任務的網路。如果網路沒有 IPv6，使用者空間代理（userland proxy）會在主機的 IPv6 位址上提供 `mode=host` 的連接埠（[連接埠發布](https://docs.docker.com/engine/network/port-publishing/)），且該流量會經過 `INPUT` 鏈。如果網路有 IPv6 且 `ip6tables` 已啟用，Docker 同樣會對它做 NAT，並在 ip6tables 的 `DOCKER-USER` 鏈中過濾。請檢查你的主機使用哪條路徑（在 `ip6tables -t nat -S` 中查看 DNAT 規則），並過濾該路徑。
- **節點之間的連接埠：** 預設情況下，Swarm 在每個節點上監聽 7946/tcp+udp（節點探索）與 4789/udp（overlay 網路流量，VXLAN），並在管理節點上監聽 2377/tcp（叢集管理）；4789 可以用 `docker swarm init --data-path-port` 更改，2377 則可用 `--listen-addr`。只允許來自其他 Swarm 節點的、你的 swarm 實際使用的連接埠（[Docker 文件，overlay 網路連接埠](https://docs.docker.com/engine/network/drivers/overlay/)、[Swarm 網路](https://docs.docker.com/engine/swarm/networking/)）。
- **Overlay 加密：** overlay 流量預設不加密，且 VXLAN 沒有驗證，所以開放的 4789/udp 會讓任何能連上它的人，將乙太網路框架（Ethernet frames）注入 overlay 網路（[GHSA-vwm3-crmr-xfxw](https://github.com/moby/moby/security/advisories/GHSA-vwm3-crmr-xfxw)）。當節點透過不受信任的連結通訊時，請以 `--opt encrypted` 建立 overlay 網路、允許節點之間的 IP 協定 50（ESP），並且仍然絕不接受來自不受信任來源的 4789/udp。
- **`ingress` 網路不在涵蓋範圍內：** `--opt encrypted` 只適用於它所設定的網路；路由網格使用的預設 `ingress` 網路仍保持未加密，除非[以加密重新建立](https://docs.docker.com/engine/swarm/networking/#customize-ingress)。
- **有漏洞的版本：** 在 Docker Engine 23.0.3 與 20.10.24 之前，加密的 overlay 網路可能會默默接受明文的 VXLAN 封包，例如缺少 `xt_u32` 核心模組時，或在只有單一端點的節點上（[CVE-2023-28840](https://github.com/advisories/GHSA-232p-vwff-86mp)、[CVE-2023-28842](https://github.com/advisories/GHSA-6wrf-mxfj-pf5p)）。

### 規則 \#6：使用 Linux 安全模組（seccomp、AppArmor 或 SELinux）進行執行階段安全

**首先，不要停用預設的安全設定檔！** 一律以 Docker 或你主機的預設設定檔作為基準。

**安全設定檔建議：**

- **Seccomp**：將系統呼叫（syscalls）限制在你的容器所需的最低限度。以 Docker 的預設 seccomp 設定檔為起點，並依工作負載客製化。[Docker Seccomp](https://docs.docker.com/engine/security/seccomp/)

- **AppArmor**：套用每個容器專屬的 AppArmor 設定檔，以強制執行強制存取控制。[Docker AppArmor](https://docs.docker.com/engine/security/apparmor/)

- **SELinux**：在主機上啟用 SELinux，並確保容器被正確標記。強制執行 SELinux 政策，以防止未經授權存取主機資源。[SELinux Guide for Docker](https://docs.docker.com/engine/security/)

**執行階段安全的改進：**

- **行為監控**：使用像 [Falco](https://falco.org/)、[Tetragon](https://tetragon.io/) 或 [Cilium eBPF](https://cilium.io/) 這類工具，偵測非預期或惡意的容器活動。例如：非預期的 exec 呼叫、權限提升嘗試、不尋常的網路連線。  

- **異常偵測**：持續監控容器的行程、檔案系統變更與網路活動，以即時辨識異常的模式。  

- **Kubernetes Security Context**：在 Kubernetes 中為 pod 或容器設定 seccomp 與 AppArmor 設定檔。[Configure a Security Context for a Pod or Container](https://kubernetes.io/docs/tutorials/security/seccomp/)

### 規則 \#7：限制資源（記憶體、CPU、檔案描述元、行程、重新啟動）

避免 DoS 攻擊的最佳方式是限制資源。你可以限制[記憶體](https://docs.docker.com/config/containers/resource_constraints/#memory)、[CPU](https://docs.docker.com/config/containers/resource_constraints/#cpu)、最大重新啟動次數（`--restart=on-failure:<number_of_restarts>`）、最大檔案描述元數量（`--ulimit nofile=<number>`）以及最大行程數量（`--ulimit nproc=<number>`）。

[請查閱文件以了解更多關於 ulimits 的細節](https://docs.docker.com/engine/reference/commandline/run/#set-ulimits-in-container---ulimit)

你也可以在 Kubernetes 中這樣做：[Assign Memory Resources to Containers and Pods](https://kubernetes.io/docs/tasks/configure-pod-container/assign-memory-resource/)、[Assign CPU Resources to Containers and Pods](https://kubernetes.io/docs/tasks/configure-pod-container/assign-cpu-resource/) 以及 [Assign Extended Resources to a Container](https://kubernetes.io/docs/tasks/configure-pod-container/extended-resource/)

### 規則 \#8：將檔案系統與磁碟區（volumes）設為唯讀

**使用 `--read-only` 旗標，以唯讀檔案系統執行容器。** 例如：

```bash
docker run --rm --read-only alpine sh -c 'echo "whatever" > /tmp/file'
```

如果容器內的應用程式必須暫時儲存某些東西，請將 `--read-only` 旗標與 `--tmpfs` 搭配使用，如下：

```bash
docker run --read-only --tmpfs /tmp alpine sh -c 'echo "whatever" > /tmp/file'
```

Docker Compose `compose.yml` 的對應寫法為：

```yaml
services:
  alpine:
    image: alpine
    read_only: true
```

在 Kubernetes 的 [Security Context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) 中的對應寫法：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: example
spec:
  containers:
    - name: example
      image: gcr.io/google-samples/node-hello:1.0
      securityContext:
        readOnlyRootFilesystem: true
```

此外，如果磁碟區只用於讀取，**請以唯讀方式掛載它們**。
這可以透過在 `-v` 後面加上 `:ro` 來做到，如下：

```bash
docker run -v volume-name:/path/in/container:ro alpine
```

或使用 `--mount` 選項：

```bash
docker run --mount source=volume-name,destination=/path/in/container,readonly alpine
```

### 規則 \#9：將容器掃描工具整合到你的 CI/CD 管線

[CI/CD 管線](CI_CD_Security_Cheat_Sheet.md)是軟體開發生命週期中至關重要的一環，應包含各種安全檢查，例如 lint 檢查、靜態程式碼分析與容器掃描。

撰寫 Dockerfile 時遵循一些最佳實務，可以預防許多問題。然而，在建置管線中加入安全 linter 作為其中一個步驟，能大大避免後續的麻煩。一些常被檢查的問題包括：

- 確保有指定 `USER` 指示詞
- 確保基底映像檔版本已被固定
- 確保作業系統套件版本已被固定
- 避免使用 `ADD`，改用 `COPY`
- 避免在 `RUN` 指示詞中使用 curl bashing（直接把下載內容管線給 bash 執行）

參考資料：

- [Docker Baselines on DevSec](https://dev-sec.io/baselines/docker/)
- [Use the Docker command line](https://docs.docker.com/engine/reference/commandline/cli/)
- [Overview of Docker Compose v2 CLI](https://docs.docker.com/compose/reference/overview/)
- [Configuring Logging Drivers](https://docs.docker.com/config/containers/logging/configure/)
- [View logs for a container or service](https://docs.docker.com/config/containers/logging/)
- [Dockerfile Security Best Practices](https://cloudberry.engineering/article/dockerfile-security-best-practices/)

容器掃描工具作為成功的安全策略的一部分，尤其重要。它們可以偵測容器映像檔中的已知漏洞、機密與錯誤設定，並提供包含修復建議的發現報告。一些常見的容器掃描工具範例如下：

- 免費
    - [Clair](https://github.com/quay/clair)
    - [Grype](https://github.com/anchore/grype)
    - [Trivy](https://github.com/aquasecurity/trivy)
- 商用
    - [Snyk](https://snyk.io/) **（有開放原始碼與免費選項）**
    - [Anchore](https://github.com/anchore/grype/) **（有開放原始碼與免費選項）**
    - [Docker Scout](https://www.docker.com/products/docker-scout/) **（有開放原始碼與免費選項）**
    - [JFrog XRay](https://jfrog.com/xray/)
    - [Qualys](https://www.qualys.com/apps/container-security/)

偵測映像檔中的機密：

- [ggshield](https://github.com/GitGuardian/ggshield) **（有開放原始碼與免費選項）**
- [Gitleaks](https://github.com/gitleaks/gitleaks) **（開放原始碼）**
- [TruffleHog](https://github.com/trufflesecurity/trufflehog) **（開放原始碼）**

偵測 Kubernetes 中的錯誤設定：

- [kubeaudit](https://github.com/Shopify/kubeaudit)
- [kubesec.io](https://kubesec.io/)
- [kube-bench](https://github.com/aquasecurity/kube-bench)

偵測 Docker 中的錯誤設定：

- [inspec.io](https://www.inspec.io/docs/reference/resources/docker/)
- [dev-sec.io](https://dev-sec.io/baselines/docker/)
- [Docker Bench for Security](https://github.com/docker/docker-bench-security)

在部署前偵測 Docker Compose 檔案中的錯誤設定：

- [DockSec](https://github.com/OWASP/DockSec)（搭配 `--compose`）
- [KICS](https://github.com/Checkmarx/kics)

建置時的掃描只反映當天已知的情況。[NIST SP 800-190](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf) 建議採用涵蓋映像檔整個生命週期的漏洞管理，從建置、經由登錄庫到執行階段（§4.1.1），因此也要重新掃描你登錄庫中與正式環境中的映像檔。定義一項政策，說明哪些發現必須修復，以及要多快透過重新建置並重新部署映像檔來修復（請見[規則 \#0](#rule-0-keep-host-and-docker-up-to-date)）。固定基底映像檔版本能讓建置可重現，但它們不會自行更新，所以要定期審查並更新。

### 規則 \#10：將 Docker 守護行程的日誌等級保持在 `info`

預設情況下，Docker 守護行程設定的基本日誌等級為 `info`。可以透過檢查守護行程設定檔 `/etc/docker/daemon.json` 中的 `log-level` 鍵來驗證。如果沒有這個鍵，預設的日誌等級就是 `info`。此外，如果 docker 守護行程是以 `--log-level` 選項啟動的，設定檔中 `log-level` 鍵的值會被覆寫。要檢查 Docker 守護行程是否以不同的日誌等級執行，可以使用下列指令：

```bash
ps aux | grep '[d]ockerd.*--log-level' | awk '{for(i=1;i<=NF;i++) if ($i ~ /--log-level/) print $i}'
```

設定適當的日誌等級，會讓 Docker 守護行程記錄你之後想要檢視的事件。基本日誌等級 'info' 以上會擷取除了除錯日誌之外的所有日誌。除非有需要，否則你不應該以 'debug' 日誌等級執行 docker 守護行程。

### 規則 \#11：以 rootless 模式執行 Docker

[Rootless 模式](https://docs.docker.com/engine/security/rootless/#how-it-works)在沒有主機 root 權限的情況下執行 Docker 守護行程與容器，降低守護行程或執行階段遭入侵的影響。它並不保證能防範透過[核心漏洞](https://docs.docker.com/desktop/troubleshoot-and-support/faqs/linuxfaqs/#why-does-docker-desktop-for-linux-run-a-vm)造成的主機權限提升；共用的核心仍屬於安全邊界的一部分。與 rootless 模式不同，`userns-remap` 會讓守護行程仍以 root 權限執行。

評估你環境的[具體需求](Attack_Surface_Analysis_Cheat_Sheet.md)與[安全態勢](Threat_Modeling_Cheat_Sheet.md)，以判斷 rootless 模式是否是你的最佳選擇。對於把安全視為最高優先，且 [rootless 模式的限制](https://docs.docker.com/engine/security/rootless/#known-limitations)不會干擾營運需求的環境，強烈建議採用此設定。或者，可考慮使用 [Podman](#podman-as-an-alternative-to-docker) 作為 Docker 的替代方案。

> Rootless 模式允許以非 root 使用者執行 Docker 守護行程與容器，以緩解守護行程與容器執行階段中潛在的漏洞。
> 只要符合[先決條件](https://docs.docker.com/engine/security/rootless/#prerequisites)，即使在安裝 Docker 守護行程期間，Rootless 模式也不需要 root 權限。

關於 rootless 模式及其限制、安裝與使用說明的更多內容，請見 [Docker 文件](https://docs.docker.com/engine/security/rootless/)頁面。

### 規則 \#12：運用 Docker Secrets 管理敏感資料

Docker Secrets 提供安全的方式來儲存與管理敏感資料，例如密碼、權杖與 SSH 金鑰。使用 Docker Secrets 有助於避免敏感資料暴露在容器映像檔或執行階段指令中。

```bash
docker secret create my_secret /path/to/super-secret-data.txt
docker service create --name web --secret my_secret nginx:latest
```

對於本機的 Docker Compose，[以檔案為基礎的機密是 bind mount](https://docs.docker.com/compose/how-tos/use-secrets/#use-secrets)。請以適當的存取權限與儲存加密來保護主機上的來源檔案；宣告 Compose 機密並不會加密這些檔案。這與[由 Swarm 管理的機密](https://docs.docker.com/engine/swarm/secrets/#how-docker-manages-secrets)不同，後者是透過雙向 TLS（mutual TLS）分發，並儲存在加密的 Raft 日誌中：

```yaml
secrets:
  my_secret:
    file: ./super-secret-data.txt
services:
  web:
    image: nginx:latest
    secrets:
      - my_secret
```

雖然 Docker Secrets 一般而言提供了在 Docker 環境中管理敏感資料的安全方式，但不建議在 Kubernetes 中採用此做法，因為 Kubernetes 預設以明文儲存機密。在 Kubernetes 中，請考慮使用額外的安全措施，例如 etcd 加密，或第三方工具。更多資訊請參考 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md) 與 [Kubernetes Security Cheat Sheet](Kubernetes_Security_Cheat_Sheet.md)。

#### 建置時機密

不要使用 `ARG`、`ENV`，或 `COPY` 之後再 `rm` 的方式，將憑證傳給建置。Docker 警告，建置引數與環境變數會[保留在最終映像檔中](https://docs.docker.com/build/building/secrets/)，而且在某一層加入的檔案，即使之後的層刪除了它，仍然可以被取回。[NIST SP 800-190](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf) 將內嵌的明文機密列為映像檔風險（§3.1.4），並指出機密應保存在映像檔之外（§4.1.4）。

請改用 BuildKit 機密掛載（`RUN --mount=type=secret,id=<id>`）。機密只在該 `RUN` 期間可用，以檔案（預設為 `/run/secrets/<id>`，或自訂的 `target=`）或環境變數（`env=`）的形式提供，且不會儲存在映像檔中。該指令仍可能將其洩漏到映像檔檔案、快取或日誌中，所以不要把它寫到其他地方，也不要印出來。多階段建置（multi-stage build）本身並不能解決這個問題：要讓憑證遠離每個階段，並使用 `.dockerignore`，讓 `COPY . .` 不會把 `.env` 或憑證檔案帶進來。關於 npm 的實際範例，請見 [Node.js Docker Cheat Sheet](NodeJS_Docker_Cheat_Sheet.md#10-mounting-secrets-into-the-docker-build-image)。

### 規則 \#13：強化供應鏈安全

在[規則 \#9](#rule-9-integrate-container-scanning-tools-into-your-cicd-pipeline)的原則之上，強化供應鏈安全涉及實施額外的措施，以保護容器映像檔從建立到部署的整個生命週期。一些主要的做法包括：

- [映像檔來源證明（Image Provenance）](https://slsa.dev/spec/v1.0/provenance)：記錄容器映像檔的來源與歷程，以確保可追溯性與完整性。
- [SBOM 產生](https://cyclonedx.org/guides/CycloneDX%20One%20Pager.pdf)：為每個映像檔建立軟體物料清單（SBOM），詳列所有元件、函式庫與相依套件，以利透明度與漏洞管理。
- [映像檔簽署](https://github.com/notaryproject/notary)：簽署映像檔，並在部署前驗證其簽章。請遵循[程式碼簽署指引](Software_Supply_Chain_Security_Cheat_Sheet.md#enforce-code-signing)。
- [受信任的登錄庫](https://snyk.io/learn/container-security/container-registry-security/)：將已記錄、已簽署的映像檔連同其 SBOM，儲存在強制執行嚴格[存取控制](Access_Control_Cheat_Sheet.md)並支援中繼資料管理的安全登錄庫中。
- [安全部署](https://www.openpolicyagent.org/docs/latest/#overview)：實施安全部署政策，例如映像檔驗證、執行階段安全與持續監控，以確保已部署映像檔的安全。
- 持續漏洞管理：將每個已部署映像檔的 SBOM 與新揭露的漏洞比對，並重新建置與重新部署已修補的映像檔。請見 [Vulnerable Dependency Management Cheat Sheet](Vulnerable_Dependency_Management_Cheat_Sheet.md)。

## Podman 作為 Docker 的替代方案

[Podman](https://podman.io/) 是由 [Red Hat](https://www.redhat.com/en) 開發、符合 OCI 規範的開放原始碼容器管理工具，提供與 Docker 相容的命令列介面，以及用於管理容器的桌面應用程式。它被設計為更安全、更輕量的 Docker 替代方案，尤其適用於偏好安全預設值的環境。Podman 的一些安全優點包括：

1. 無守護行程架構：與需要中央守護行程（dockerd）來建立、執行與管理容器的 Docker 不同，Podman 直接採用 fork-exec 模型。當使用者要求啟動容器時，Podman 會從目前的行程 fork，然後子行程再 exec 進入容器的執行階段。
2. Rootless 容器：fork-exec 模型讓 Podman 能在不需要 root 權限的情況下執行容器。當非 root 使用者啟動容器時，Podman 會在該使用者的權限下 fork 並 exec。
3. SELinux 整合：Podman 的設計可與 SELinux 搭配運作，透過對容器及其與主機系統的互動強制執行強制存取控制，提供額外的一層安全。

## 以虛擬機器為基礎的容器提供更強的隔離

標準的 Linux 容器共用主機核心，所以核心漏洞或容器逃逸可能會讓主機以及其上的所有其他容器暴露。對於需要強隔離邊界的工作負載，例如不受信任或多租戶的程式碼，或由 AI 代理所撰寫並執行的程式碼，請將每個容器或 pod 執行在它自己的 microVM 中，使其擁有自己的客體（guest）核心：

- [Kata Containers](https://katacontainers.io/) 是開放原始碼的執行階段，會將每個容器或 pod 執行在它自己的輕量級 VM 中。它透過 containerd 與 CRI-O 與 Kubernetes 整合。
- [Docker Sandboxes](https://docs.docker.com/ai/sandboxes/architecture/) 為每個沙箱在 microVM 內執行獨立的 Docker 守護行程，目標是隔離 AI 編碼代理。同一個沙箱中的容器共用該 VM 的核心。

請牢記下列考量：

- VM 邊界能限制容器逃逸的影響：攻擊者即使入侵了客體核心，仍必須突破虛擬機器監視器（hypervisor）才能到達主機。
- 當多個容器共用同一個 VM 時（如單一 Docker Sandbox 或 [Podman machine](https://docs.podman.io/en/latest/markdown/podman-machine.1.html)），它們之間並沒有 VM 邊界。它們彼此之間的隔離仍取決於容器控制措施。
- VM 並不保護你與它共用的東西。可讀寫的主機掛載、暴露的憑證，或允許的網路存取，依設計就會跨越邊界，所以應將這些降到最低，並在於主機上使用之前，先審查工作負載所更改的檔案（請見 [Docker Sandboxes 隔離層](https://docs.docker.com/ai/sandboxes/security/isolation/)）。
- VM 隔離不會取代本 cheat sheet 中的其他規則。最小權限、唯讀檔案系統、映像檔掃描與機密管理，在 VM 內仍然適用。
- 其取捨是啟動較慢、每個工作負載使用更多記憶體，以及一些效能開銷，特別是對 I/O 密集的工作負載。視主機而定，也可能需要巢狀虛擬化（nested virtualization）。

## 參考資料

- [Docker Engine Security](https://docs.docker.com/engine/security/)
- [Docker Build Attestations](https://docs.docker.com/build/metadata/attestations/)
- [Docker Build Secrets](https://docs.docker.com/build/building/secrets/)
- [NIST SP 800-190: Application Container Security Guide](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf)
