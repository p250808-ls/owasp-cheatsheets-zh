---
title_zh: Kubernetes 安全
category: cloud
level: 進階
summary: 從主機、API、etcd，到映像檔建置、部署與執行期的 Kubernetes 叢集防護重點。
---

## 一句話重點

鎖好 API 與 etcd，限制 Pod 權限與網路，並貫穿建置、部署、執行三階段。

## 白話解釋

Kubernetes（簡稱 K8s）是自動管理大量容器的平台。你可以把它想成一座大型貨櫃碼頭：有指揮中心（控制平面，包含 kube-apiserver、etcd 等）、有搬運工（節點上的 kubelet）、還有成百上千個貨櫃（容器）。碼頭的彈性很高，但也代表可能被攻擊的入口很多：指揮中心對外開放、管理介面權限過大、貨櫃來路不明，任何一處都可能被突破。

原文舉了一個案例：Tesla 等公司因為 Kubernetes Dashboard 設定不當（使用權限很高的服務帳戶）而被入侵、拿去挖礦。另外 etcd 儲存叢集所有狀態與機密，能寫入 etcd 就等於取得整個叢集的 root。

原文依生命週期把防護分為：主機與元件、建置階段、部署階段、執行階段，最後還有託管雲服務（EKS、AKS、GKE）與供應鏈。

## 核心觀念

- **保持更新**：用最新穩定版；容器有漏洞時，更新來源映像檔再重新部署，不要直接改執行中的容器。
- **保護管理介面**：Dashboard 專案已封存不再修補，應移除或改用維護中的 UI（如 Headlamp）；不可無額外驗證地暴露給公網，也不要給服務帳戶 cluster-admin。
- **etcd 是重點中的重點**：用 TLS 用戶端憑證做雙向驗證，並以防火牆只讓 API server 存取。
- **控管 API 存取**：關閉匿名驗證；建議用 OIDC 等外部驗證加 MFA，不建議靜態權杖檔或 X509 用戶端憑證；以 RBAC 授權，預設拒絕。
- **限制 kubelet 與敏感連接埠**：啟用 kubelet 驗證與授權；不要授予 nodes/proxy 權限，因為直接打 kubelet 不會留下稽核紀錄。
- **建置階段**：使用核准的基底映像、在 CI 管線掃描漏洞、只推送到私有倉庫；用 distroless 或空映像縮小攻擊面。
- **部署階段**：用 ImagePolicyWebhook 擋掉未核准映像；設定 securityContext（非 root、唯讀根檔案系統）；用 Pod Security Standards（Privileged、Baseline、Restricted）強制執行，至少 Baseline，盡量 Restricted。
- **隔離與配額**：用命名空間分區、ResourceQuota 與 LimitRange 限制資源、NetworkPolicy 限制 Pod 間流量（需網路外掛支援才會生效）。
- **機密處理**：以唯讀磁碟區掛載而非環境變數；API server 預設不加密 etcd 中的 Secret，要主動設定靜態加密；可考慮外部機密管理。
- **執行期**：監控行程與網路活動（如 Falco）、啟用稽核日誌並傳到叢集外、遭入侵時把可疑 Pod 縮到零；憑證要頻繁輪替。
- **託管服務**：限制 API 端點的網路存取、檢查雲端 IAM、給每個工作負載獨立雲端身分、阻擋 Pod 存取節點中繼資料端點、開啟控制平面稽核日誌。

## 實際例子

情境：團隊用教學範例安裝 Dashboard，給它 cluster-admin，並放在公網。攻擊者找到入口，就能直接部署挖礦容器。

```yaml
# ✅ 較安全：命名空間強制 Restricted 標準，不符合的 Pod 無法部署
apiVersion: v1
kind: Namespace
metadata:
  name: policy-test
  labels:
    pod-security.kubernetes.io/enforce: restricted
```

```yaml
# ✅ 容器層級的防護：非 root、唯讀根檔案系統
securityContext:
  runAsNonRoot: true
  readOnlyRootFilesystem: true
```

另一個情境：沒設 NetworkPolicy 時所有 Pod 彼此都能連線，一個被入侵的前端 Pod 可以直接去連資料庫 Pod。

## 自我檢查清單

- [ ] 叢集與節點作業系統是否在支援版本且已修補？
- [ ] 管理介面是否未暴露公網，且服務帳戶不是 cluster-admin？
- [ ] etcd 是否只允許 API server 以 TLS 雙向驗證存取？
- [ ] 是否關閉匿名驗證、啟用 RBAC，並使用外部驗證加 MFA？
- [ ] kubelet 是否啟用驗證，且沒有授予 nodes/proxy？
- [ ] 映像是否來自私有倉庫、經過掃描與簽章驗證？
- [ ] 命名空間是否強制 Pod Security Standard（至少 Baseline）？
- [ ] 是否設定 NetworkPolicy、ResourceQuota，且網路外掛確實會執行？
- [ ] Secret 是否啟用 etcd 靜態加密，並避免用環境變數？
- [ ] 是否啟用稽核日誌並傳送到叢集外？
- [ ] 託管雲叢集的 API 端點是否限制來源，且阻擋 Pod 取得節點憑證？

## 常見誤解

- **誤解**：建立了 NetworkPolicy 就自動生效。
  **事實**：叢集必須使用會執行 NetworkPolicy 的網路外掛，否則沒有作用。
- **誤解**：Pod Security 的 Restricted 已涵蓋所有加固項目。
  **事實**：Pod Security Standards 不強制 readOnlyRootFilesystem，要另外在 securityContext 設定。
- **誤解**：用託管 Kubernetes（如 EKS）就不用管安全。
  **事實**：廠商管控制平面，但叢集設定、工作負載與多數節點安全仍是你的責任，且預設值各家不同。

## 延伸閱讀

- [Docker 安全](Docker_Security_Cheat_Sheet.md)
- [機密管理](Secrets_Management_Cheat_Sheet.md)
- [軟體供應鏈安全](Software_Supply_Chain_Security_Cheat_Sheet.md)
- [網路分段](Network_Segmentation_Cheat_Sheet.md)
- [基礎設施即程式碼安全](Infrastructure_as_Code_Security_Cheat_Sheet.md)
