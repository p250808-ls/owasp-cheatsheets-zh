# Node.js Docker Cheat Sheet

以下的 Cheat Sheet 提供用於建構最佳化且[安全的 Node.js Docker](https://snyk.io/blog/10-best-practices-to-containerize-nodejs-web-applications-with-docker/) 映像檔的正式環境等級指引。不論你打算建構哪一種 Node.js 應用程式，它都會對你有幫助。如果符合下列情況，這篇文章會對你有幫助：

- 你的目標是使用 Node.js 的伺服器端算繪（SSR）能力，為 React 建構前端應用程式。
- 你正在尋找如何為你的微服務（執行 Fastify、NestJS 或其他應用程式框架）正確建構 Node.js Docker 映像檔的建議。

## 1) 使用明確且具確定性的 Docker 基底映像檔標籤

（1）使用明確且確定性的 Docker 基底映像檔標籤

以 `node` Docker 映像檔為基礎來建構你的映像檔，看似是理所當然的選擇，但你在建構映像檔時，實際上拉取（pull）的是什麼？Docker 映像檔一律以標籤（tag）來引用，而當你沒有指定標籤時，會使用預設的 `:latest` 標籤。

因此，實際上，只要在你的 Dockerfile 中指定以下內容，你每次建構的都是由 **Node.js Docker working group** 所建構的最新版 Docker 映像檔：

### FROM node

以預設的 `node` 映像檔為基礎來建構，缺點如下：

1. Docker 映像檔的建構不一致。就像我們使用 `lockfiles` 讓每次安裝 npm 套件時都獲得確定性的 [`npm ci`](https://cheatsheetseries.owasp.org/cheatsheets/NPM_Security_Cheat_Sheet.html#2-enforce-the-lockfile) 行為一樣，我們也希望 Docker 映像檔的建構是確定性的。如果我們從 node 建構映像檔（實際上就是 `node:latest` 標籤），那麼每次建構都會拉取一個新建構的 `node` Docker 映像檔。我們不希望引入這種非確定性的行為。
2. node Docker 映像檔是以完整的作業系統為基礎，裡面充滿了你執行 Node.js 網頁應用程式可能需要、也可能用不到的函式庫與工具。這有兩個缺點。第一，較大的映像檔意味著較大的下載大小，除了增加儲存需求之外，也意味著下載與重新建構映像檔需要更多時間。第二，這意味著你可能將這些函式庫與工具中可能存在的安全漏洞引入映像檔中。

事實上，`node` Docker 映像檔相當龐大，包含數百個不同類型與嚴重程度的安全漏洞。如果你使用它，那麼預設情況下，你的起點就是 642 個安全漏洞的基準，以及每次拉取與建構都要下載的數百 MB 映像檔資料。

建構更好 Docker 映像檔的建議是：

1. 使用小型的 Docker 映像檔 — 這會讓 Docker 映像檔上的軟體足跡較小，減少潛在的漏洞向量，同時體積較小也能加快映像檔建構的速度
2. 使用 Docker 映像檔摘要（digest），也就是映像檔固定的 SHA256 雜湊值。這可確保你從基底映像檔取得確定性的 Docker 映像檔建構。

基於此，讓我們確保使用 Node.js 的長期支援（LTS）版本，以及最精簡的 `alpine` 映像檔類型，使映像檔具有最小的體積與軟體足跡：

### FROM node:lts-alpine

儘管如此，這個基底映像檔指令仍然會拉取該標籤的新建構。我們可以在[此 Node.js 標籤的 Docker Hub](https://hub.docker.com/layers/node/library/node/lts-alpine/images/sha256-51e341881c2b77e52778921c685e711a186a71b8c6f62ff2edfc6b6950225a2f?context=explore)中找到它的 `SHA256` 雜湊值，或者在本機拉取此映像檔之後執行下列指令，並在輸出中找出 `Digest` 欄位：

    $ docker pull node:lts-alpine
    lts-alpine: Pulling from library/node
    0a6724ff3fcd: Already exists
    9383f33fa9f3: Already exists
    b6ae88d676fe: Already exists
    565e01e00588: Already exists
    Digest: sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    Status: Downloaded newer image for node:lts-alpine
    docker.io/library/node:lts-alpine

找出 `SHA256` 雜湊值的另一種方式，是執行下列指令：

    $ docker images --digests
    REPOSITORY                     TAG              DIGEST                                                                    IMAGE ID       CREATED             SIZE
    node                           lts-alpine       sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a   51d926a5599d   2 weeks ago         116MB

現在我們可以像這樣更新這個 Node.js Docker 映像檔的 Dockerfile：

    FROM node@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    WORKDIR /usr/src/app
    COPY . /usr/src/app
    RUN npm ci
    CMD "npm" "start"

然而，上述的 Dockerfile 只指定了 Node.js Docker 映像檔名稱而沒有映像檔標籤，這使得確切使用的是哪個映像檔標籤變得含糊不清 — 它不易閱讀、難以維護，也不會帶來良好的開發人員體驗。

讓我們修正它，更新 Dockerfile，提供與該 `SHA256` 雜湊值相對應的 Node.js 版本之完整基底映像檔標籤：

    FROM node:lts-alpine@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    WORKDIR /usr/src/app
    COPY . /usr/src/app
    RUN npm ci
    CMD "npm" "start"

## 2) 在 Node.js Docker 映像檔中只安裝正式環境的相依套件

（2）在 Node.js Docker 映像檔中只安裝正式環境的相依套件

下列的 Dockerfile 指令會在容器中安裝所有的相依套件，包括 `devDependencies`，而這些對於讓應用程式正常運作並不需要。它會因為作為開發相依套件的套件而增加不必要的安全風險，同時也會讓映像檔大小不必要地膨脹。

**`RUN npm ci`**

使用 `npm ci` 強制執行確定性的建構。這可以避免在持續整合（CI）流程中出現意外，因為只要與 lockfile 有任何偏差，它就會中止。

在為正式環境建構 Docker 映像檔時，我們希望確保以確定性的方式只安裝正式環境的相依套件，這引導我們得出在容器映像檔中安裝 npm 相依套件的最佳實務建議：

**`RUN npm ci --omit=dev`**

此階段更新後的 Dockerfile 內容如下：

    FROM node:lts-alpine@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    WORKDIR /usr/src/app
    COPY . /usr/src/app
    RUN npm ci --omit=dev
    CMD "npm" "start"

## 3) 為正式環境最佳化 Node.js 工具

（3）為正式環境最佳化 Node.js 工具

當你為正式環境建構 Node.js Docker 映像檔時，你要確保所有的框架與函式庫都使用在效能與安全性上最佳的設定。

這讓我們要加入下列的 Dockerfile 指令：

**`ENV NODE_ENV production`**

乍看之下，這似乎是多餘的，因為我們已經在 `npm ci` 階段只指定了正式環境的相依套件 — 那麼為什麼還需要這個？

開發人員大多把 `NODE_ENV=production` 環境變數設定與安裝正式環境相關的相依套件聯想在一起，然而這個設定還有其他我們需要了解的效果。

有些框架與函式庫，只有在 `NODE_ENV` 環境變數被設為 `production` 時，才會開啟適合正式環境的最佳化設定。先不論我們對框架採取這種做法是好是壞的看法，了解這一點是很重要的。

舉例來說，[Express 文件](https://expressjs.com/en/advanced/best-practice-performance.html#set-node_env-to-production)概述了設定此環境變數對於啟用與效能及安全性相關之最佳化的重要性：

`NODE_ENV` 變數對效能的影響可能非常顯著。

你所依賴的許多其他函式庫也可能預期此變數已被設定，因此我們應該在 Dockerfile 中設定它。

更新後的 Dockerfile 現在應如下所示，並已內建 `NODE_ENV` 環境變數的設定：

    FROM node:lts-alpine@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    ENV NODE_ENV production
    WORKDIR /usr/src/app
    COPY . /usr/src/app
    RUN npm ci --omit=dev
    CMD "npm" "start"

## 4) 不要以 root 身分執行容器

（4）不要以 root 身分執行容器

最小權限原則是自 Unix 早期就有的長久安全控制措施，在執行容器化的 Node.js 網頁應用程式時，我們應該始終遵循它。

威脅評估相當簡單明瞭 — 如果攻擊者能夠以允許[命令注入](https://owasp.org/www-community/attacks/Command_Injection)或[目錄路徑遍歷](https://owasp.org/www-community/attacks/Path_Traversal)的方式入侵網頁應用程式，那麼這些攻擊會以擁有該應用程式行程的使用者身分被呼叫。如果該行程剛好是 root，那麼他們幾乎可以在容器內做任何事，包括[嘗試容器逃逸或[權限提升](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/05-Authorization_Testing/03-Testing_for_Privilege_Escalation)。我們為什麼要冒這個險？你說得對，我們不該冒險。

請跟我一起複誦：**「好朋友不會讓好朋友以 root 身分執行容器！」**

官方的 `node` Docker 映像檔，以及它的變體（如 `alpine`），都包含一個同名的最小權限使用者：`node`。然而，僅僅以 `node` 身分執行行程是不夠的。例如，以下做法對於讓應用程式正常運作可能並不理想：

    USER node
    CMD "npm" "start"

原因在於 `USER` Dockerfile 指令只確保行程由 `node` 使用者擁有。那麼我們先前以 `COPY` 指令複製的所有檔案呢？它們是由 root 擁有的。這是 Docker 預設的運作方式。

完整且正確的降低權限方式如下，同時也展示了我們到目前為止最新的 Dockerfile 實務：

    FROM node:lts-alpine@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    ENV NODE_ENV production
    WORKDIR /usr/src/app
    COPY --chown=node:node . /usr/src/app
    RUN npm ci --omit=dev
    USER node
    CMD "npm" "start"

## 5) 妥善處理事件，以安全地終止 Node.js Docker 網頁應用程式

（5）正確處理事件，以安全地終止 Node.js Docker 網頁應用程式

在關於容器化 Node.js 應用程式的部落格與文章中，我看到最常見的錯誤之一，就是在 Docker 容器中執行時呼叫行程的方式。以下所有這些及其變體，都是你應該避免的不良模式：

- `CMD “npm” “start”`
- `CMD [“yarn”, “start”]`
- `CMD “node” “server.js”`
- `CMD “start-app.sh”`

讓我們深入探討！我會帶你了解它們之間的差異，以及為什麼它們全都是應避免的模式。

以下幾點是了解正確執行與終止 Node.js Docker 應用程式之背景的關鍵：

1. 協調引擎（orchestration engine），例如 Docker Swarm、Kubernetes，甚至只是 Docker engine 本身，需要一種方式來向容器中的行程傳送訊號。這些訊號大多是用來終止應用程式的訊號，例如 `SIGTERM` 與 `SIGKILL`。
2. 行程可能是間接執行的，如果發生這種情況，並不一定能保證它會收到這些訊號。
3. Linux 核心對以行程識別碼 1（PID 1）執行的行程，與對其他任何行程識別碼的處理方式不同。

有了這些知識，讓我們開始探究容器呼叫行程的各種方式，先從我們正在建構的 Dockerfile 中的範例開始：

**`CMD "npm" "start"`**

這裡的注意事項有兩點。首先，我們是透過直接呼叫 npm 用戶端，來間接執行 node 應用程式。誰能保證 npm CLI 會將所有事件轉送給 node 執行環境？事實上它不會，而且我們可以輕易地測試這一點。

請確保在你的 Node.js 應用程式中，為 `SIGHUP` 訊號設定一個事件處理常式，每次你傳送事件時就會將內容記錄到主控台。一個簡單的程式碼範例如下：

    function handle(signal) {
       console.log(`*^!@4=> Received event: ${signal}`)
    }
    process.on('SIGHUP', handle)

然後執行容器，待其啟動後，使用 `docker` CLI 與特殊的 `--signal` 命令列旗標，專門向它傳送 `SIGHUP` 訊號：

**`$ docker kill --signal=SIGHUP elastic_archimedes`**

什麼都沒發生，對吧？那是因為 npm 用戶端不會把任何訊號轉送給它所衍生出的 node 行程。

另一個注意事項，與你在 Dockerfile 中可以指定 `CMD` 指令的不同方式有關。有兩種方式，而且它們並不相同：

1. shell 形式（shellform）寫法，容器會衍生出一個 shell 直譯器來包裹該行程。在這種情況下，shell 可能無法正確地將訊號轉送給你的行程。
2. exec 形式（execform）寫法，直接衍生行程而不用 shell 包裹。它使用 JSON 陣列寫法指定，例如：`CMD [“npm”, “start”]`。傳送給容器的任何訊號都會直接傳送給該行程。

基於這些知識，我們想要像這樣改進 Dockerfile 的行程執行指令：

**`CMD ["node", "server.js"]`**

現在我們直接呼叫 node 行程，確保它能收到傳送給它的所有訊號，而不會被 shell 直譯器包裹。

然而，這引入了另一個陷阱。

當行程以 PID 1 執行時，它們實際上承擔了一些初始化系統（init system）的責任，初始化系統通常負責初始化作業系統與行程。核心對待 PID 1 的方式，與對待其他行程識別碼的方式不同。核心的這種特殊處理意味著，如果行程尚未為 `SIGTERM` 訊號設定處理常式，那麼對執行中行程的 `SIGTERM` 訊號處理，不會觸發終止該行程的預設後備行為。

<!-- textlint-disable terminology -->
關於這點，請參閱[引用 Node.js Docker working group 的建議](https://github.com/nodejs/docker-node/blob/master/docs/BestPractices.md#handling-kernel-signals)：「Node.js 並非設計為以 PID 1 執行，這會導致在 Docker 內部執行時出現非預期的行為。例如，以 PID 1 執行的 Node.js 行程，不會回應 SIGINT（CTRL-C）及類似的訊號」。
<!-- textlint-enable terminology -->

因此，做法是使用一個會像 init 行程那樣運作的工具，也就是它以 PID 1 被呼叫，接著將我們的 Node.js 應用程式衍生為另一個行程，同時確保所有訊號都被代理轉送到該 Node.js 行程。如果可能，我們希望這麼做的工具足跡盡可能小，以免讓容器映像檔增加安全漏洞的風險。

[dumb-init](https://engineeringblog.yelp.com/2016/01/dumb-init-an-init-for-docker.html) 就是這樣的一個工具，它是靜態連結的，且足跡很小。以下是我們設定它的方式：

    RUN apk add dumb-init
    CMD ["dumb-init", "node", "server.js"]

這讓我們得到以下最新的 Dockerfile。你會注意到，我們把 `dumb-init` 套件的安裝放在映像檔宣告之後，這樣就能利用 Docker 對圖層的快取：

    FROM node:lts-alpine@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    RUN apk add dumb-init
    ENV NODE_ENV production
    WORKDIR /usr/src/app
    COPY --chown=node:node . .
    RUN npm ci --omit=dev
    USER node
    CMD ["dumb-init", "node", "server.js"]

值得知道的是：`docker kill` 與 `docker stop` 指令只會向 PID 為 1 的容器行程傳送訊號。如果你執行的是一個會執行你 Node.js 應用程式的 shell 腳本，請注意 shell 實例（例如 `/bin/sh`）不會將訊號轉送給子行程，這意味著你的應用程式永遠不會收到 `SIGTERM`。

## 6) 讓 Node.js 網頁應用程式平順關閉

（6）為你的 Node.js 網頁應用程式進行優雅的拆除

既然我們已經在討論終止應用程式的行程訊號，讓我們確保以適當且優雅的方式關閉它們，而不干擾使用者。

當 Node.js 應用程式收到中斷訊號，也稱為 `SIGINT` 或 `CTRL+C` 時，除非當然已設定事件處理常式以不同的行為處理它，否則它會導致行程被突然終止。這意味著連線到網頁應用程式的用戶端會立即被中斷連線。現在，想像數百個由 Kubernetes 協調的 Node.js 網頁容器，隨著擴展或處理錯誤的需求而上線與下線。這並不是最好的使用者體驗。

你可以輕易地模擬這個問題。以下是一個標準的 Fastify 網頁應用程式範例，其中一個端點有 60 秒的固有延遲回應：

    fastify.get('/delayed', async (request, reply) => {
     const SECONDS_DELAY = 60000
     await new Promise(resolve => {
         setTimeout(() => resolve(), SECONDS_DELAY)
     })
     return { hello: 'delayed world' }
    })
     
    const start = async () => {
     try {
       await fastify.listen(PORT, HOST)
       console.log(`*^!@4=> Process id: ${process.pid}`)
     } catch (err) {
       fastify.log.error(err)
       process.exit(1)
     }
    }
     
    start()

執行這個應用程式，待其執行後，向此端點傳送一個簡單的 HTTP 請求：

`$ time curl https://localhost:3000/delayed`

在執行中的 Node.js 主控台視窗按下 `CTRL+C`，你會看到 curl 請求突然結束。這模擬了容器拆除時你的使用者會得到的相同體驗。

為了提供更好的體驗，我們可以這麼做：

1. 為各種終止訊號（如 `SIGINT` 與 `SIGTERM`）設定事件處理常式。
2. 處理常式等待清理操作完成，例如資料庫連線、進行中的 HTTP 請求等等。
3. 處理常式接著終止 Node.js 行程。

特別是對 Fastify，我們可以讓處理常式呼叫 [fastify.close()](https://fastify.dev/docs/latest/Reference/Server/#close)，它會回傳一個我們將會 await 的 promise，而且 Fastify 也會負責以 HTTP 狀態碼 503 回應每個新連線，以表示應用程式無法使用。

讓我們加入事件處理常式：

    async function closeGracefully(signal) {
       console.log(`*^!@4=> Received signal to terminate: ${signal}`)
     
       await fastify.close()
       // await db.close() if we have a db connection in this app
       // await other things we should cleanup nicely
       process.exit()
    }
    process.on('SIGINT', closeGracefully)
    process.on('SIGTERM', closeGracefully)

誠然，這比較屬於一般網頁應用程式的考量，而不是與 Dockerfile 相關，但在協調式環境中更加重要。

## 7) 找出並修復 Node.js Docker 映像檔中的資安漏洞

（7）找出並修復 Node.js docker 映像檔中的安全漏洞

請參閱 [Docker Security Cheat Sheet - Use static analysis tools](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html#rule-9-integrate-container-scanning-tools-into-your-cicd-pipeline)

## 8) 使用多階段建置（multi-stage builds）

（8）使用多階段建構

多階段建構是從簡單、但可能有錯誤的 Dockerfile，轉向將 Docker 映像檔的建構分成不同步驟的絕佳方式，這樣我們就能避免洩漏敏感資訊。不僅如此，我們還可以使用較大的 Docker 基底映像檔來安裝相依套件、在需要時編譯任何原生 npm 套件，然後將所有這些產物複製到小型的正式環境基底映像檔中，就像我們的 alpine 範例一樣。

### 防止敏感資訊外洩

（防止敏感資訊洩漏）

為了避免敏感資訊洩漏而使用此做法的情境，比你想像的更常見。

如果你是為了工作而建構 Docker 映像檔，那麼你很有可能也維護私有的 npm 套件。如果是這樣，你可能需要想辦法讓那個機密的 `NPM_TOKEN` 可供 npm install 使用。

以下是我所說的例子：

    FROM node:lts-alpine@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    RUN apk add dumb-init
    ENV NODE_ENV production
    ENV NPM_TOKEN 1234
    WORKDIR /usr/src/app
    COPY --chown=node:node . .
    #RUN npm ci --omit=dev
    RUN echo "//registry.npmjs.org/:_authToken=$NPM_TOKEN" > .npmrc && \
       npm ci --omit=dev
    USER node
    CMD ["dumb-init", "node", "server.js"]

然而，這麼做會讓包含機密 npm 權杖的 `.npmrc` 檔案留在 Docker 映像檔內。你可以嘗試在事後將它刪除來改善，像這樣：

    RUN echo "//registry.npmjs.org/:_authToken=$NPM_TOKEN" > .npmrc && \
       npm ci --omit=dev
    RUN rm -rf .npmrc

然而，現在 `.npmrc` 檔案存在於 Docker 映像檔的另一個圖層中。如果這個 Docker 映像檔是公開的，或有人能以某種方式存取它，那麼你的權杖就洩漏了。更好的改進方式如下：

    RUN echo "//registry.npmjs.org/:_authToken=$NPM_TOKEN" > .npmrc && \
       npm ci --omit=dev; \
       rm -rf .npmrc

現在的問題是，Dockerfile 本身需要被當作機密資產來看待，因為它裡面包含了機密的 npm 權杖。

幸運的是，Docker 支援一種將引數傳入建構流程的方式：

    ARG NPM_TOKEN
    RUN echo "//registry.npmjs.org/:_authToken=$NPM_TOKEN" > .npmrc && \
       npm ci --omit=dev; \
       rm -rf .npmrc

然後我們像這樣建構它：

**`$ docker build . -t nodejs-tutorial --build-arg NPM_TOKEN=1234`**

我知道你可能以為到此就大功告成了，但很抱歉要讓你失望了 🙂

安全就是這樣 — 有時候顯而易見的做法，卻只是另一個陷阱。

你會想，現在的問題是什麼？以這種方式傳給 Docker 的建構引數，會被保留在歷史記錄中。讓我們親眼看看。執行這個指令：

**`$ docker history nodejs-tutorial`**

它會印出以下內容：

    IMAGE          CREATED              CREATED BY                                      SIZE      COMMENT
    b4c2c78acaba   About a minute ago   CMD ["dumb-init" "node" "server.js"]            0B        buildkit.dockerfile.v0
    <missing>      About a minute ago   USER node                                       0B        buildkit.dockerfile.v0
    <missing>      About a minute ago   RUN |1 NPM_TOKEN=1234 /bin/sh -c echo "//reg…   5.71MB    buildkit.dockerfile.v0
    <missing>      About a minute ago   ARG NPM_TOKEN                                   0B        buildkit.dockerfile.v0
    <missing>      About a minute ago   COPY . . # buildkit                             15.3kB    buildkit.dockerfile.v0
    <missing>      About a minute ago   WORKDIR /usr/src/app                            0B        buildkit.dockerfile.v0
    <missing>      About a minute ago   ENV NODE_ENV=production                         0B        buildkit.dockerfile.v0
    <missing>      About a minute ago   RUN /bin/sh -c apk add dumb-init # buildkit     1.65MB    buildkit.dockerfile.v0

你有看到那裡的機密 npm 權杖嗎？這就是我的意思。

有一種很棒的方式可以管理容器映像檔的機密，但現在正是引入多階段建構的時機，作為此問題的緩解措施，同時也展示我們如何建構最精簡的映像檔。

### 為 Node.js Docker 映像檔導入多階段建置

（為 Node.js Docker 映像檔引入多階段建構）

就像軟體開發中關注點分離（Separation of Concerns）的原則一樣，我們將套用相同的概念來建構我們的 Node.js Docker 映像檔。我們會有一個映像檔，用來建構 Node.js 應用程式執行所需的一切，在 Node.js 的世界裡，這意味著安裝 npm 套件，以及在必要時編譯原生 npm 模組。那將是我們的第一階段。

第二個 Docker 映像檔，代表 Docker 建構的第二階段，會是正式環境的 Docker 映像檔。這第二個也是最後一個階段，才是我們真正針對其進行最佳化，並（如果有的話）發布到登錄庫（registry）的映像檔。我們將稱為 `build` 映像檔的第一個映像檔，會被捨棄，並作為懸置映像檔（dangling image）留在建構它的 Docker 主機上，直到被清理為止。

以下是我們 Dockerfile 的更新，呈現我們到目前為止的進展，但分成了兩個階段：

    # --------------> The build image
    FROM node:lts-alpine AS build
    ARG NPM_TOKEN
    WORKDIR /usr/src/app
    COPY package*.json /usr/src/app/
    RUN echo "//registry.npmjs.org/:_authToken=$NPM_TOKEN" > .npmrc && \
       npm ci --omit=dev && \
       rm -f .npmrc
     
    # --------------> The production image
    FROM node:lts-alpine@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    RUN apk add dumb-init
    ENV NODE_ENV production
    USER node
    WORKDIR /usr/src/app
    COPY --chown=node:node --from=build /usr/src/app/node_modules /usr/src/app/node_modules
    COPY --chown=node:node . /usr/src/app
    CMD ["dumb-init", "node", "server.js"]

如你所見，`build` 階段是 `gcc`（GNU Compiler Collection）等工具所屬之處，如果你需要編譯原生 npm 套件或有其他需求。只有 `node_modules/` 會從中被複製出來，因此這些工具永遠不會進入正式環境的映像檔。

在第二階段中，`COPY` 指令有一種特殊的寫法，會將 `node_modules/` 資料夾從 build Docker 映像檔複製到這個新的正式環境基底映像檔中。

此外，現在，你有沒有看到作為建構引數傳給 `build` 中介 Docker 映像檔的 `NPM_TOKEN`？它在 `docker history nodejs-tutorial` 指令的輸出中不再可見，因為它並不存在於我們的正式環境 docker 映像檔中。

## 9) 讓不必要的檔案不要進入 Node.js Docker 映像檔

（9）讓不必要的檔案遠離你的 Node.js Docker 映像檔

你有一個 `.gitignore` 檔案，以避免用不必要的檔案、以及可能敏感的檔案污染 git 儲存庫，對吧？同樣的道理也適用於 Docker 映像檔。

Docker 有 `.dockerignore`，它會確保 Docker 略過傳送其中任何符合 glob 模式的檔案給 Docker daemon。以下是一份檔案清單，讓你了解你可能把哪些東西放進 Docker 映像檔，而這些理想上是我們想避免的：

    .dockerignore
    node_modules
    npm-debug.log
    Dockerfile
    .git
    .gitignore

如你所見，略過 `node_modules/` 其實相當重要，因為如果我們沒有忽略它，那麼我們一開始使用的簡單 Dockerfile 版本，就會導致本機的 `node_modules/` 資料夾被原封不動地複製到容器中。

    FROM node@sha256:b2da3316acdc2bec442190a1fe10dc094e7ba4121d029cb32075ff59bb27390a
    WORKDIR /usr/src/app
    COPY . /usr/src/app
    RUN npm ci
    CMD "npm" "start"

事實上，當你實踐多階段 Docker 建構時，擁有 `.dockerignore` 檔案更為重要。為了喚起你對第二階段 Docker 建構外觀的記憶：

    # --------------> The production image
    FROM node:lts-alpine
    RUN apk add dumb-init
    ENV NODE_ENV production
    USER node
    WORKDIR /usr/src/app
    COPY --chown=node:node --from=build /usr/src/app/node_modules /usr/src/app/node_modules
    COPY --chown=node:node . /usr/src/app
    CMD ["dumb-init", "node", "server.js"]

擁有 `.dockerignore` 的重要性在於，當我們從第二個 Dockerfile 階段執行 `COPY . /usr/src/app` 時，我們也會把任何本機的 node\_modules/ 複製到 Docker 映像檔中。這是絕對不行的，因為我們可能會複製到在 `node_modules/` 內被修改過的原始碼。

除此之外，因為我們使用萬用字元 `COPY .`，我們也可能把包含憑證或本機設定的敏感檔案複製進 Docker 映像檔。

`.dockerignore` 檔案的重點如下：

- 略過 Docker 映像檔中可能被修改過的 `node_modules/` 副本。
- 讓你免於機密暴露，例如 `.env` 或 `aws.json` 檔案內容中的憑證進入 Node.js Docker 映像檔。
- 它有助於加快 Docker 建構速度，因為它會忽略原本會導致快取失效的檔案。例如，如果日誌檔案被修改，或本機環境設定檔被修改，都會導致 Docker 映像檔快取在複製本機目錄的那一層失效。

## 10) 把機密掛載到 Docker 建置映像檔中

（10）將機密掛載到 Docker 建構映像檔中

關於 `.dockerignore` 檔案，有一點要注意：它是全有或全無的做法，無法在 Docker 多階段建構中針對各個建構階段開啟或關閉。

為什麼這很重要？理想上，我們會希望在建構階段使用 `.npmrc` 檔案，因為我們可能需要它，它包含用來存取私有 npm 套件的機密 npm 權杖。或許它還需要特定的代理伺服器或登錄庫設定來拉取套件。

這意味著讓 `.npmrc` 檔案可供 `build` 階段使用是合理的 — 然而，我們在正式環境映像檔的第二階段完全不需要它，也不希望它出現在那裡，因為它可能包含像機密 npm 權杖這樣的敏感資訊。

緩解此 `.dockerignore` 限制的一種方式，是掛載一個可供建構階段使用的本機檔案系統，但還有更好的方式。

Docker BuildKit 支援[建構機密（build secrets）](https://docs.docker.com/build/building/secrets/)，非常適合我們在 `.npmrc` 上所需要的情況。運作方式如下：

- 當我們執行 `docker build` 指令時，我們會指定命令列引數，定義新的機密 ID，並引用一個檔案作為機密的來源。
- 在 Dockerfile 中，我們會在安裝正式環境 npm 的 `RUN` 指令上加入旗標，將機密 ID 所引用的檔案掛載到目標位置 — 也就是我們希望它可用的本機目錄 `.npmrc` 檔案。
- `.npmrc` 檔案是以機密的方式掛載的，永遠不會被複製進 Docker 映像檔。
- 最後，別忘了將 `.npmrc` 檔案加入 `.dockerignore` 檔案的內容中，這樣它就完全不會進入映像檔，無論是建構映像檔或正式環境映像檔。

讓我們看看這一切如何一起運作。首先是更新後的 `.dockerignore` 檔案：

    .dockerignore
    node_modules
    npm-debug.log
    Dockerfile
    .git
    .gitignore
    .npmrc

接著是完整的 Dockerfile，其中更新後的 RUN 指令在安裝 npm 套件時指定了 `.npmrc` 的掛載點：

    # --------------> The build image
    FROM node:lts-alpine AS build
    WORKDIR /usr/src/app
    COPY package*.json /usr/src/app/
    RUN --mount=type=secret,mode=0644,id=npmrc,target=/usr/src/app/.npmrc npm ci --omit=dev
     
    # --------------> The production image
    FROM node:lts-alpine
    RUN apk add dumb-init
    ENV NODE_ENV production
    USER node
    WORKDIR /usr/src/app
    COPY --chown=node:node --from=build /usr/src/app/node_modules /usr/src/app/node_modules
    COPY --chown=node:node . /usr/src/app
    CMD ["dumb-init", "node", "server.js"]

最後是建構 Node.js Docker 映像檔的指令：

    docker build . -t nodejs-tutorial --secret id=npmrc,src=.npmrc

**注意：**[BuildKit](https://docs.docker.com/build/buildkit/) 是 Docker Desktop 以及 Docker Engine [23.0](https://docs.docker.com/engine/release-notes/23.0/) 與更新版本的預設建構器。在較舊的 Docker Engine 版本上，請明確啟用它：

    DOCKER_BUILDKIT=1 docker build . -t nodejs-tutorial --secret id=npmrc,src=.npmrc

## 參考資料

- [Node.js Docker: Best Practices](https://github.com/nodejs/docker-node/blob/main/docs/BestPractices.md)
- [Docker: Build secrets](https://docs.docker.com/build/building/secrets/)
