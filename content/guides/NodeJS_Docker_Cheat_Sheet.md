---
title_zh: Node.js Docker 容器化安全
category: cloud
level: 中級
summary: 建置精簡、可重現、不洩漏機密且能正常關閉的 Node.js Docker 映像檔。
---

## 一句話重點

用固定的精簡映像檔、非 root、多階段建置，並別讓機密留在映像檔裡。

## 白話解釋

Docker 映像檔就像一個寄出去的「整箱行李」：你打包進去的所有東西（包括你不小心放進去的鑰匙）都會跟著送出去，而且每一層都留有紀錄。Node.js 應用在容器中常見的問題有：基底映像檔用 `node`（也就是 `latest`），每次建置結果都不同，還附帶大量用不到的工具和已知漏洞；以 root 身分執行，一旦被攻破就能做幾乎任何事；把私有 npm 套件的 token 寫進 Dockerfile，結果在映像檔歷史中永遠留存。

另外還有一個容易被忽略的是「訊號處理」：容器要被停止時，Docker 或 Kubernetes 會送出 `SIGTERM`，如果你用 `npm start` 或 shell 形式啟動，訊號可能根本到不了 Node.js 程序，應用程式就無法優雅關閉，使用者的連線會被硬切斷。

原文給出 10 項實務，核心思想是：精簡、可重現、最小權限、不留機密。

## 核心觀念

- **使用明確且可重現的基底映像檔**：不要用 `FROM node`（等於 latest）。使用 LTS 與 `alpine` 之類的小映像檔，並以映像檔摘要（SHA256 digest）固定版本，例如 `node:lts-alpine@sha256:...`。原文指出完整 `node` 映像檔基準就帶有 642 個已知漏洞。
- **只安裝正式環境相依套件**：用 `npm ci --omit=dev`，保持可重現且不帶開發用套件。
- **設定 `NODE_ENV=production`**：有些框架（如 Express）只有在這個值下才啟用正式環境的最佳化。
- **不要以 root 執行**：加上 `USER node`，同時用 `COPY --chown=node:node` 讓檔案屬於該使用者。
- **正確處理訊號**：用 exec 形式 `CMD ["node", "server.js"]`，並用 `dumb-init` 這類小工具當作 PID 1 轉送訊號；不要用 `npm start` 或 shell 形式。
- **優雅關閉**：在 `SIGINT`、`SIGTERM` 處理器中等待進行中的請求與資料庫連線收尾，再結束程序。
- **掃描映像檔漏洞**：整合容器掃描到 CI/CD（見 Docker 安全）。
- **多階段建置**：在建置階段安裝套件與編譯，只把需要的結果複製到精簡的正式映像檔，避免把 token 與工具帶進去。注意：用 `ARG` 傳 token 仍會留在 `docker history`。
- **`.dockerignore`**：排除 `node_modules`、`.git`、`.npmrc`、`.env` 等，避免機密與本機檔案進入映像檔。
- **用 BuildKit 掛載機密**：`RUN --mount=type=secret,...` 在建置時暫時提供 `.npmrc`，不會寫入映像檔。

## 實際例子

情境：公司有私有 npm 套件，需要 token 才能安裝。

```dockerfile
# ❌ 不安全：token 經由 ARG 傳入，會留在 docker history，且最終映像檔可能含 .npmrc
ARG NPM_TOKEN
RUN echo "//registry.npmjs.org/:_authToken=$NPM_TOKEN" > .npmrc && npm ci --omit=dev

# ✅ 安全：用 BuildKit 機密掛載，不寫入任何一層
RUN --mount=type=secret,mode=0644,id=npmrc,target=/usr/src/app/.npmrc npm ci --omit=dev
```

建置指令：`docker build . -t app --secret id=npmrc,src=.npmrc`。再搭配多階段建置與 `.dockerignore`，正式映像檔就不會含有 token。

## 自我檢查清單

- [ ] 基底映像檔是否指定版本，並以 digest 固定？
- [ ] 是否使用精簡映像檔（如 alpine），而非完整 `node`？
- [ ] 是否使用 `npm ci --omit=dev` 並設定 `NODE_ENV=production`？
- [ ] 容器是否以 `USER node` 執行，檔案擁有者是否正確？
- [ ] `CMD` 是否為 exec 形式，並有 PID 1 的訊號轉送（如 dumb-init）？
- [ ] 應用程式是否在收到 `SIGTERM`／`SIGINT` 後優雅關閉？
- [ ] 是否使用多階段建置，且有 `.dockerignore` 排除 `.env`、`.npmrc`、`.git`？
- [ ] token 是否以 BuildKit secret 傳入，而非 ARG／ENV／寫入 Dockerfile？

## 常見誤解

- **誤解**：建置時把 `.npmrc` 刪掉，機密就不見了。
  **事實**：它仍存在於先前的映像檔層中，必須使用多階段建置或 BuildKit 機密掛載。
- **誤解**：只要寫 `USER node` 就已經夠安全。
  **事實**：先前以 root 複製進去的檔案仍屬於 root，需搭配 `COPY --chown`。
- **誤解**：`CMD "npm" "start"` 跟直接跑 node 沒差別。
  **事實**：npm 不會把訊號轉送給 node 程序，容器無法被優雅地停止。

## 延伸閱讀

- [Node.js 安全](Nodejs_Security_Cheat_Sheet.md)
- [NPM 安全](NPM_Security_Cheat_Sheet.md)
- [Docker 安全](Docker_Security_Cheat_Sheet.md)
- [機密管理](Secrets_Management_Cheat_Sheet.md)
