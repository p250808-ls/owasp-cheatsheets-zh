---
title_zh: Docker 容器安全
category: cloud
level: 中級
summary: 從更新、權限、網路到機密與供應鏈，逐項加固你的 Docker 容器。
---

## 一句話重點

容器預設不等於安全，要最小權限、保持更新、別暴露 Docker 守護程序。

## 白話解釋

容器像公寓裡的一間間房，但大家共用同一棟建築的地基，也就是主機的核心（kernel）。如果地基有裂縫，再堅固的房門也擋不住。所以原文第一條就是：主機和 Docker 都要保持更新，否則像 Dirty COW 這種核心漏洞，在容器裡執行也能取得主機 root 權限。

另一個大陷阱是 Docker 的 socket（`/var/run/docker.sock`）。能連到它的人，等於拿到主機的 root。很多人為了方便把它掛進另一個容器裡，結果該容器一被攻破，整台主機就失守。

此外，預設的容器常以 root 執行、權限（capabilities）過多、網路互通、檔案系統可寫入，這些都讓攻擊者一旦進入容器就能橫向移動或擴大破壞。

## 核心觀念

- **規則 0：更新主機與 Docker**：映像檔內的套件要靠重建並重新部署才會更新；舊映像要定期清理。
- **規則 1：不要暴露 Docker socket**：不開 tcp daemon、不把 `docker.sock` 掛進容器；唯讀掛載並不會讓 API 變唯讀。
- **規則 2：用非 root 使用者**：`-u`、Dockerfile 的 `USER`、user namespace 或 rootless 模式。
- **規則 3、4：限制權限**：`--cap-drop all` 再只加必要的；不用 `--privileged`；加 `--security-opt=no-new-privileges`。
- **規則 5：控制容器間連線**：用自訂網路取代全部互通；注意 Docker 會繞過 UFW 防火牆，埠號應綁定 `127.0.0.1`。
- **規則 6：使用 seccomp、AppArmor、SELinux**：不要關掉預設設定，並用 Falco 等工具監控異常行為。
- **規則 7、8：資源限制與唯讀檔案系統**：限制記憶體、CPU、行程數；`--read-only` 搭配 `--tmpfs`。
- **規則 9、12、13：掃描、機密、供應鏈**：CI/CD 加入映像掃描；機密不放進 `ARG`／`ENV`，用 Docker Secrets 或 BuildKit secret mount；做簽章、SBOM、來源證明。
- **進階**：rootless 模式、Podman，以及 Kata Containers 等以微型虛擬機隔離的方案。

## 實際例子

情境：開發者用 UFW 防火牆擋掉 8000 埠，卻用 `docker run -p 8000:8000` 啟動資料庫管理介面。因為 Docker 自己改 iptables 規則，該埠仍對全世界開放。

```bash
# ❌ 不安全：對所有網卡開放
docker run -p 8000:8000 myimage

# ✅ 安全：只綁本機
docker run -p 127.0.0.1:8000:8000 myimage
```

加固的執行方式：

```bash
docker run --read-only --tmpfs /tmp \
  --cap-drop all --security-opt=no-new-privileges \
  -u 4000 myimage
```

## 自我檢查清單

- [ ] 主機核心與 Docker Engine 是否保持更新？映像檔是否定期重建？
- [ ] 有沒有容器掛載 `/var/run/docker.sock` 或開了 tcp daemon？
- [ ] 容器是否以非 root 使用者執行？
- [ ] 是否 `--cap-drop all` 並加上 `no-new-privileges`，且沒有 `--privileged`？
- [ ] 發佈的埠是否只綁需要的網卡，並確認不被 Docker 繞過防火牆？
- [ ] 是否設定了記憶體、CPU 與行程數限制？
- [ ] 檔案系統是否唯讀，掛載的磁碟區是否能用 `:ro`？
- [ ] 映像檔是否經過掃描，且機密沒有寫進映像層？

## 常見誤解

- **誤解**：把 `docker.sock` 以唯讀方式掛載就安全了。
  **事實**：唯讀掛載不會讓 API 變唯讀，能連到 socket 的程序仍可送出修改請求。
- **誤解**：UFW 擋掉的埠，Docker 容器就不會對外開放。
  **事實**：Docker 直接管理 iptables／nftables，會繞過 UFW。
- **誤解**：在映像檔裡 `COPY` 機密再 `rm` 掉就沒事。
  **事實**：前一層的檔案仍可被取回，應使用 BuildKit 的 secret mount。

## 延伸閱讀

- [Kubernetes 安全](Kubernetes_Security_Cheat_Sheet.md)
- [CI/CD 安全](CI_CD_Security_Cheat_Sheet.md)
- [機密管理](Secrets_Management_Cheat_Sheet.md)
- [軟體供應鏈安全](Software_Supply_Chain_Security_Cheat_Sheet.md)
- [Node.js Docker 安全](NodeJS_Docker_Cheat_Sheet.md)
