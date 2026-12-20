# NPM 安全最佳實務

以下 Cheat Sheet 涵蓋數項 npm 安全最佳實務與生產力技巧，對 JavaScript 與 Node.js 開發者很有用。這份清單最初是根據 Snyk 部落格的 [10 項 npm 安全最佳實務](https://snyk.io/blog/ten-npm-security-best-practices)。

## 1) 避免將機密發布到 npm 登錄庫

無論你使用的是 API 金鑰、密碼或其他機密，它們都很容易洩漏到原始碼控制中，甚至洩漏到公開 npm 登錄庫上已發布的套件。你的工作目錄中可能有放在專屬檔案中的機密，例如 `.env`，它應該被加入 `.gitignore`，以避免提交到 SCM，但當你從專案目錄發布 npm 套件時會發生什麼事？

npm CLI 會把專案打包成 tar 封存檔（tarball），以便推送到登錄庫。下列條件決定哪些檔案與目錄會被加入 tarball：

- 如果存在 `.gitignore` 或 `.npmignore` 檔案，則在準備發布套件時，該檔案的內容會被用作忽略模式。
- 如果兩個忽略檔案都存在，則所有不在 `.npmignore` 中的內容都會被發布到登錄庫。這個情況是常見的混淆來源，也是可能導致機密洩漏的問題。

開發者可能更新了 `.gitignore` 檔案，卻忘了同時更新 `.npmignore`，這可能導致某個可能敏感的檔案沒有被推送到原始碼控制，卻仍被包含在 npm 套件中。

另一個值得採用的好做法是使用 `package.json` 中的 `files` 屬性，它的作用像允許清單，指定要包含在將被建立與安裝之套件中的檔案陣列（而忽略檔案的作用則像拒絕清單）。`files` 屬性與忽略檔案可以一起使用，以決定哪些檔案應明確地被包含在套件中，或被排除在外。當兩者並用時，`package.json` 中的 `files` 屬性優先於忽略檔案。

發布套件時，npm CLI 會詳細顯示正在建立的封存檔。為了格外小心，請在你的發布指令中加入 `--dry-run` 命令列參數，以便先檢視 tarball 是如何建立的，而不實際將其發布到登錄庫。

關於撤銷存取權杖的詳細資訊，請參閱官方文件：[撤銷存取權杖](https://docs.npmjs.com/revoking-access-tokens)。

## 2) 強制使用鎖定檔

我們張開雙臂歡迎套件鎖定檔（lockfile）的誕生，它帶來了：跨不同環境的確定性安裝，以及在團隊協作中強制執行相依套件的預期。生活真美好！至少我曾這麼以為……如果我在專案的 `package.json` 檔案中悄悄加了一個變更，卻忘了連同提交鎖定檔，會發生什麼事？

Yarn 與 npm 在安裝相依套件時的行為相同。當它們偵測到專案的 `package.json` 與鎖定檔之間不一致時，會以 `package.json` 資訊清單為準來補償這項變更，安裝與鎖定檔中所記錄不同的版本。

這種情況對建置與正式環境可能有危險，因為它們可能拉入非預期的套件版本，使鎖定檔的所有好處都化為烏有。

幸運的是，有辦法讓 Yarn 與 npm 都遵守一組指定的相依套件及其版本，方法是從鎖定檔參照它們。任何不一致都會中止安裝。命令列應如下：

- 如果你使用 Yarn，請執行 `yarn install --frozen-lockfile`。
- 如果你使用 npm，請執行 `npm ci`。

## 3) 透過忽略 run-scripts 來最小化攻擊面

npm CLI 與套件的 run-scripts 搭配運作。如果你曾經執行過 `npm start` 或 `npm test`，那麼你也用過套件的 run-scripts。npm CLI 建立在套件可宣告的腳本之上，並允許套件定義在專案中安裝該套件期間、於特定進入點執行的腳本。例如，其中一些[腳本掛鉤](https://docs.npmjs.com/misc/scripts)項目可能是 `postinstall` 腳本，供正被安裝的套件執行，以處理一些善後雜務。

有了這項能力，惡意行為者可以建立或更改套件，在其套件被安裝時執行任意指令，以進行惡意行為。我們已經看到的幾個案例，包括收集 npm 權杖的知名 [eslint-scope 事件](https://snyk.io/vuln/npm:eslint-scope:20180712)，以及 [crossenv 事件](https://snyk.io/vuln/npm:crossenv:20170802)，還有另外 36 個在 npm 登錄庫上濫用 typosquatting 攻擊的套件。

套用這些 npm 安全最佳實務，以最小化惡意模組的攻擊面：

- 對你安裝的第三方模組，務必進行審查與盡職調查，以確認其健全性與可信度。
- 不要立即升級到新版本；讓新的套件版本有一些時間流通後再試用。
- 升級前，務必檢視升級版本的變更記錄與發行說明。
- 安裝套件時，務必加上 `--ignore-scripts` 後綴，以停用第三方套件執行任何腳本。
- 考慮在你的 `.npmrc` 專案檔，或在全域 npm 設定中加入 `ignore-scripts=true`。
- 在 npm workspaces monorepo 中，請把這個設定放在儲存庫根目錄的 `.npmrc`。npm [不會讀取](https://github.com/npm/cli/issues/4605) workspace 資料夾內的 `.npmrc`。在根目錄執行 `npm install` 時，會不帶警告地忽略該檔案。從 workspace 內部執行的指令只會記錄 `ignoring workspace config at <path>/.npmrc`（[來源](https://github.com/npm/cli/blob/9741b645b011ae83c9dda66c9b0d5fe0dce9c766/workspaces/config/lib/index.js#L839)）。

### 對生命週期腳本使用允許清單

在你的 `.npmrc` 檔案中加入 `ignore-scripts=true`，預設停用生命週期腳本，是最安全的選項。如果你使用的套件有正當理由需要依賴生命週期腳本，可以使用像 [`@lavamoat/allow-scripts`](https://github.com/LavaMoat/LavaMoat/tree/main/packages/allow-scripts) 這樣的外掛，建立一份被授權執行生命週期腳本之套件的_允許清單_。

以下是在使用熱門影像處理套件 [sharp](https://www.npmjs.com/package/sharp) 的專案中，允許清單在 `package.json` 檔案裡的樣子：

```json
{
  "lavamoat": {
    "allowScripts": {
      "sharp": true
    }
  }
}
```

### 檢查你並非自己撰寫的專案

假的求職面試可能會把整個專案交給應徵者，並要求他們安裝。[FBI](https://www.ic3.gov/PSA/2024/PSA240903) 將執行不明 Node.js 套件或 GitHub 儲存庫的「僱用前測驗」列為警訊，而 [Unit 42](https://unit42.paloaltonetworks.com/two-campaigns-by-north-korea-bad-actors-target-job-hunters/) 描述了面試官要求受害者安裝一個託管在 GitHub 上、帶有惡意程式的 npm 套件。在這裡，有風險的程式碼就在專案本身，而不是在你所選擇的相依套件中。在第一次安裝之前：

- 在一次性的虛擬機器（VM）中執行，最好是遠端的，而不是在你自己的機器或區域網路上，且該 VM 沒有憑證、SSH 金鑰或錢包，並在可能時沒有網路存取，或僅有受限且被記錄的存取。FBI [建議](https://www.ic3.gov/PSA/2024/PSA240903)，當測驗需要執行程式碼時，堅持使用 VM。VM 才是真正的控制措施：下列步驟只能減少在其中執行的內容。
- 以 [VS Code 受限模式](https://code.visualstudio.com/docs/editing/workspaces/workspace-trust)開啟該資料夾，這會在你信任該資料夾之前阻擋工作（tasks）。
- 檢查專案的 [`.npmrc`](https://docs.npmjs.com/cli/v11/configuring-npm/npmrc) 是否有 `registry` 行，在 Yarn 專案中則檢查 [`.yarnrc.yml`](https://yarnpkg.com/configuration/yarnrc#npmRegistryServer) 的 `npmRegistryServer` 設定。這些會改變套件的取得來源。同時也要檢查 `.yarnrc.yml` 中的 [`yarnPath`](https://yarnpkg.com/configuration/yarnrc#yarnPath)：對於專案中的任何指令，Yarn 都會執行該檔案而不是它自己，所以在你執行任何 `yarn` 之前，要先閱讀它。
- 檢查相依套件中是否有來自登錄庫之外的 [git URL、tarball URL 與 `file:` 路徑](https://docs.npmjs.com/cli/v11/configuring-npm/package-json)，在 Yarn 專案中還要檢查 [`link:` 路徑](https://yarnpkg.com/protocol/link)。這只能抓出顯而易見的情況：被 typosquatting 的套件名稱（請參閱[第 10 節](#10-understanding-typosquatting-and-slopsquatting-attacks)）或遭竄改的鎖定檔，則難以用人工發現得多。
- 使用 `npm install --ignore-scripts` 安裝，使一般 `npm install` 會[執行](https://docs.npmjs.com/cli/v11/using-npm/scripts)的 `preinstall`、`install`、`postinstall` 與 `prepare` 腳本，在第一次安裝時不會被執行。這只是延後：[`npm run`、`npm start` 與 `npm test`](https://docs.npmjs.com/cli/v11/using-npm/config#ignore-scripts) 仍會執行其腳本，而且應用程式本身也可能是惡意的。在 npm 10 與更早版本上，這個旗標也無法涵蓋從 git 安裝的相依套件：npm 在打包它們時會[執行其 `prepare` 腳本](https://docs.npmjs.com/cli/v10/configuring-npm/package-json#git-urls-as-dependencies)，只有 npm 11 [在 `--ignore-scripts` 下會略過它](https://github.com/npm/pacote/pull/407)。請檢查 `npm --version`，並將任何 git 相依套件視為會被執行的程式碼。Yarn 的 [`enableScripts`](https://yarnpkg.com/configuration/yarnrc#enableScripts) 設定並不涵蓋這種情況：它會略過第三方套件的腳本，但仍會執行專案自己的腳本。

## 4) 評估 npm 專案的健康狀況

### npm outdated 指令

在沒有檢視發行說明、程式碼變更，以及整體上沒有全面測試新升級的情況下，急著不斷把相依套件升級到最新版本，不一定是好的做法。話雖如此，維持過時、完全不升級，或隔很久才升級，同樣是麻煩的來源。

npm CLI 可以提供你所使用之相依套件在語意化版本偏移方面的新舊程度資訊。透過執行 `npm outdated`，你可以看到哪些套件已過時。黃色的相依套件對應於 `package.json` 資訊清單中所指定的語意化版本，而紅色的相依套件則表示有可用的更新。此外，輸出也會顯示每個相依套件的最新版本。

### npm doctor 指令

在各式各樣的 Node.js 套件管理器，以及你路徑中可能安裝的不同版本 Node.js 之間，你要如何驗證 npm 的安裝與工作環境是否健康？無論你是在開發環境中使用 npm CLI，還是在 CI 中，評估一切是否如預期運作都很重要。

請醫生來！npm CLI 內建一個健康評估工具，可診斷你的環境是否適合順暢的 npm 互動。執行 `npm doctor` 來檢視你的 npm 設定：

- 檢查官方 npm 登錄庫是否可連線，並顯示目前設定的登錄庫。
- 檢查 Git 是否可用。
- 檢視已安裝的 npm 與 Node.js 版本。
- 對各個資料夾執行權限檢查，例如本機與全域的 `node_modules`，以及用於套件快取的資料夾。
- 檢查本機 npm 模組快取的校驗碼是否正確。

## 5) 稽核開源相依套件中的漏洞

在所有語言生態系中，npm 生態系是應用程式函式庫最大的單一儲存庫。登錄庫與其中的函式庫是 JavaScript 開發者的核心，因為他們能夠運用別人已經建好的成果，並將其納入自己的程式碼庫。話雖如此，應用程式中越來越多地採用開源函式庫，也帶來引入安全漏洞的風險增加。

許多熱門的 npm 套件都被發現有漏洞，如果沒有對你專案的相依套件進行適當的安全稽核，可能帶有重大風險。一些例子有 npm 的 [request](https://snyk.io/vuln/npm:request:20160119)、[superagent](https://snyk.io/vuln/search?q=superagent&type=npm)、[mongoose](https://snyk.io/vuln/search?q=mongoose&type=npm)，甚至包括與安全相關的套件，如 [jsonwebtoken](https://snyk.io/vuln/npm:jsonwebtoken:20150331) 與 [validator](https://snyk.io/vuln/search?q=validator&type=npm)。

安全不會只因為在安裝套件時掃描安全漏洞就結束，還應該與開發者的工作流程整合，以便在整個軟體開發生命週期中有效採用，並在程式碼部署後持續監控：

- 掃描[第三方開源專案](https://owasp.org/www-community/Component_Analysis)中的安全漏洞
- 監控你專案資訊清單的快照，以便在新的 CVE 影響它們時收到警示 [OWASP Dependency-Track](https://owasp.org/www-project-dependency-track/)

## 6) 產物治理與供應鏈保護

### 使用本機 npm 代理

npm 登錄庫是所有 JavaScript 開發者都能使用的最大套件集合，也是大多數網頁開發者之開源專案的所在。但有時你可能在安全、部署或效能方面有不同的需求。在這種情況下，npm 允許你切換到不同的登錄庫：

當你執行 `npm install` 時，它會自動開始與主要登錄庫通訊以解析你所有的相依套件；如果你希望使用不同的登錄庫，這也相當簡單：

- 設定 `npm set registry` 以設定預設登錄庫。
- 使用參數 `--registry` 指定單一次使用的登錄庫。

[Verdaccio](https://verdaccio.org/) 是一個簡單、輕量、不需設定的私有登錄庫，安裝方式很簡單：`$ npm install --global verdaccio`。

架設你自己的登錄庫從未如此簡單！讓我們來看看這個工具最重要的功能：

- 它支援 npm 登錄庫格式，包括私有套件功能、scope 支援、套件存取控制，以及網頁介面中的已驗證使用者。
- 它提供掛接遠端登錄庫的能力，以及將相依套件路由到不同登錄庫並快取其 tarball 的功能。為了在你的本機開發與 CI 伺服器中減少重複下載並節省頻寬，你應該代理所有相依套件。
- 作為驗證提供者，它預設使用 htpasswd 安全機制，但也支援 GitLab、Bitbucket 與 LDAP。你也可以使用自己的。
- 使用不同的儲存提供者，很容易擴展。
- 如果你的專案以 Docker 為基礎，使用官方映像檔是最佳選擇。
- 它能讓測試環境的啟動非常快速，並且對於測試大型 mono-repo 專案很方便。

### 治理與驗證步驟

供應鏈攻擊越來越常以建置產物、登錄庫與 CI 憑證為目標。加入輕量的治理與驗證步驟，以降低風險並改善回應時間：

- 追蹤來源（provenance），並為建置產生 SBOM（CycloneDX/SPDX），讓你能追溯建置了什麼，以及輸入來自何處。

  CycloneDX 範例：

  ```bash
  # Generate SBOM
  npm install @cyclonedx/cyclonedx-npm
  npx @cyclonedx/cyclonedx-npm --validate > sbom.json # Use the flag `--omit dev` to exclude dev dependencies from SBOM if needed
  ```

- 遵循[程式碼簽署指引](Software_Supply_Chain_Security_Cheat_Sheet.md#enforce-code-signing)，對產物與建置來源進行簽署（例如使用 Sigstore / cosign 或類似的簽署工具），讓使用者能在安裝前驗證完整性。

  示意性的 [Sigstore 5 驗證範例](https://github.com/sigstore/sigstore-js/tree/main/packages/client#verifybundle-payload-options)，假設使用 [GitHub Actions 簽署工作流程](https://docs.sigstore.dev/quickstart/verification-cheat-sheet/#verifying-a-signature-created-by-a-workflow)。請將預留位置的儲存庫與工作流程，替換成你信任的發行政策。請同時驗證預期的簽發者與憑證身分；身分模式是正規表示式，所以要加上錨點並跳脫字面上的點。絕不要從不受信任的 bundle 推導這項政策。

  ```javascript
  // sign-and-verify.mjs
  // npm install sigstore@5

  import * as fs from 'fs';
  import * as sigstore from 'sigstore';

  // Path to your built npm package (via `npm pack`)
  const artifact = 'my-lib-1.0.0.tgz';

  // --- Sign ---
  const payload = fs.readFileSync(artifact);
  const bundle = await sigstore.sign(payload);
  fs.writeFileSync(`${artifact}.sigstore.json`, JSON.stringify(bundle, null, 2));
  console.log('Signed:', artifact);

  // --- Verify ---
  await sigstore.verify(bundle, payload, {
    certificateIssuer: 'https://token.actions.githubusercontent.com',
    certificateIdentityURI:
      '^https://github\\.com/OWNER/REPOSITORY/\\.github/workflows/release\\.yml@refs/heads/main$',
  });
  console.log('Verified OK!');
  ```

- 優先使用不可變、有存取控制的登錄庫或經過審核的鏡像（私有登錄庫、帶有上游快取的 Verdaccio，或[核准的鏡像](#use-a-local-npm-proxy)），並在可用時啟用保留／不可變政策。
- 限制、限定範圍並輪替 CI 與發布者權杖。將發布者權杖綁定到工作流程或 IP 範圍，並將權限降到最低。
- 在 CI 中驗證套件：檢查簽章或來源證明、驗證 SBOM、[執行 SCA 與靜態分析](#5-audit-for-vulnerabilities-in-open-source-dependencies)，以及[從已固定的鎖定檔解析結果安裝](#2-enforce-the-lockfile)。
- 自動化監控並對異常的發布、權杖使用或相依套件變更發出警示，並保留一份有文件記載的補救手冊（撤銷權杖、棄用／撤下已遭入侵的套件、發布修復並通知使用者）。

這些措施可逐步採用且風險低。結合起來，它們能讓供應鏈攻擊更困難，並在發生入侵時加快識別與復原的速度。

## 7) 負責任地揭露安全漏洞

當發現安全漏洞時，如果在事前沒有警告、也沒有為無法自我保護的使用者採取適當補救措施的情況下就公開，它們可能構成嚴重的威脅。

建議資安研究人員遵循負責任揭露計畫，這是一套流程與指引，旨在讓研究人員與有漏洞資產的廠商或維護者建立聯繫，以傳達漏洞、其影響與適用性。一旦漏洞被正確分流，廠商與研究人員會協調修復與漏洞的發布日期，致力於在安全問題被公開之前，為受影響的使用者提供升級路徑或補救措施。

## 8) 啟用 2FA

啟用雙因素驗證（2FA）是一項關鍵的 npm 安全最佳實務。npm 要求發布套件時必須使用 2FA，或使用設定為可繞過 2FA 的細粒度存取權杖。對於互動式發布，請要求 2FA，並在可行時不允許以權杖發布。

npm 為帳號支援兩種 2FA 模式：

- 僅授權（Authorization-only）— 當使用者透過網站或 CLI 登入 npm，或執行其他一組動作（例如變更個人資料）時。
- 授權與寫入模式（Authorization and write-mode）— 個人資料與登入動作，以及寫入動作（例如管理權杖與套件），並對團隊與套件可見性資訊提供少量支援。

開始之前，請參閱[設定 2FA](https://docs.npmjs.com/configuring-two-factor-authentication/)與[要求發布套件時使用 2FA](https://docs.npmjs.com/requiring-2fa-for-package-publishing-and-settings-modification/)的官方文件。

準備一個驗證應用程式，例如可安裝在行動裝置上的 Google Authenticator，你就可以開始了。為你的帳號啟用 2FA 延伸保護，一個簡單的方式是透過 npm 的使用者介面，它讓啟用變得非常容易。如果你偏好命令列，在使用受支援的 npm 客戶端版本（>=5.5.1）時，要啟用 2FA 也很容易：

```sh
npm profile enable-2fa auth-and-writes
```

請依照命令列指示啟用 2FA，並儲存緊急驗證碼。如果你只想為登入與個人資料變更啟用 2FA 模式，可以把上方程式碼中的 `auth-and-writes` 換成 `auth-only`。

## 其他安全資源

- [關於機密掃描](https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning)
- [保護帳號的最佳實務](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure)

## 9) 最小化 npm 存取權杖的使用

經典 npm 權杖已被撤銷。對於受支援的 CI/CD 發布工作流程，優先使用[搭配 OpenID Connect 的受信任發布（trusted publishing）](https://docs.npmjs.com/trusted-publishers/)，因為它避免了儲存長效的發布憑證。

當仍然需要權杖時，請使用[細粒度存取權杖](https://docs.npmjs.com/about-access-tokens/)，且僅包含所需的套件、組織與權限。安裝相依套件時使用唯讀存取，設定實際可行的最短到期時間，在來源 IP 範圍穩定時加以限制，並且僅對無法使用受信任發布的非互動式工作流程啟用繞過 2FA。將權杖存放在 CI 機密儲存中，絕不要提交它。

定期使用 `npm token list` 檢視權杖，並使用 `npm token revoke <token-id>` 立即撤銷不必要或已暴露的權杖。

## 10) 了解 typosquatting 與 slopsquatting 攻擊

### Typosquatting 攻擊

Typosquatting 是一種依賴使用者錯誤（例如打字錯誤）的攻擊。透過 typosquatting，惡意行為者會把名稱與既有熱門模組非常相似的惡意模組發布到 npm 登錄庫。這些惡意套件利用常見的打字錯誤或視覺上的相似之處，欺騙開發者安裝它們，而不是他們原本打算使用的合法套件。

Snyk 安全團隊已追蹤到 npm 生態系中數十個利用 typosquatting 欺騙使用者安裝的惡意套件；在 PyPi Python 登錄庫上也觀察到類似的攻擊。一些最值得注意的事件包括 [cross-env](https://snyk.io/vuln/npm:crossenv:20170802)、[event-stream](https://snyk.io/vuln/SNYK-JS-EVENTSTREAM-72638) 與 [eslint-scope](https://snyk.io/vuln/npm:eslint-scope:20180712)。

Typosquatting 攻擊的主要目標之一是使用者憑證，因為任何套件都能透過全域變數 `process.env` 存取環境變數。其他例子包括 event-stream 案例，攻擊者以開發者為目標，希望[將惡意程式碼注入](https://snyk.io/blog/a-post-mortem-of-the-malicious-event-stream-backdoor)應用程式的原始碼中。

### Slopsquatting 攻擊

Slopsquatting 是一種利用 AI 程式碼助理的較新攻擊向量。當開發者請 ChatGPT 或 GitHub Copilot 這類 AI 工具建議套件時，這些模型可能會幻想出實際上並不存在的套件名稱。攻擊者監控這些幻想出來的內容，並以這些確切的名稱發布惡意套件，因為他們知道開發者可能盲目信任並安裝 AI 建議的套件。

與利用人類打字錯誤的 typosquatting 不同，slopsquatting 利用的是 AI 傾向於產生看似合理但並不存在的套件名稱 — 這讓它更難被偵測，因為所建議的名稱看起來完全合法。

例如，AI 助理可能建議 `node-fetch-promise`，而不是真正的套件 `node-fetch`。如果攻擊者已經以該幻想出來的名稱發布了惡意套件，安裝它就會悄悄危及你的系統。

為防範 slopsquatting：

- 在安裝任何 AI 建議的套件之前，先執行 `npm view <package-name>` 以確認它存在。
- 檢查套件的下載次數 — 合法套件有數千或數百萬次下載，而新發布的惡意套件則很少。
- 驗證該套件有真實的 GitHub 儲存庫，且有真正的程式碼、提交與貢獻者。
- 對剛建立、沒有發行歷史的套件保持懷疑。
- 絕不要在沒有獨立驗證的情況下，盲目對 AI 工具建議的套件執行 `npm install`。
- 在團隊環境中，將 `npm view <package-name>` 加入 CI 檢查，對任何新的 AI 建議相依套件，在它們進入正式環境之前進行檢查。

## 11) 使用受信任的發布者進行安全的套件發布

傳統的 npm 發布依賴長效權杖，這些權杖可能遭入侵或意外暴露。搭配 OpenID Connect（OIDC）的受信任發布提供了更安全的替代方案，使用在 CI/CD 流程中自動產生的、短效且針對特定工作流程的憑證。請查閱[官方受信任發布文件](https://docs.npmjs.com/trusted-publishers/)，了解目前支援的供應商與 runner 限制。

### 受信任發布如何運作

受信任發布使用 OIDC 在 npm 與你的 CI/CD 供應商之間建立信任關係。當你為套件設定受信任的發布者後，除了傳統的驗證方式（如 npm 權杖與手動發布）之外，npm 也會接受來自你所授權之特定工作流程的發布。npm CLI 會自動偵測 OIDC 環境，並在退回使用傳統權杖之前先使用它們進行驗證。

這種做法消除了與長效寫入權杖相關的安全風險，這類權杖可能遭入侵、意外暴露在日誌中，或需要手動輪替。取而代之的是，每次發布都使用短效、經密碼學簽署、專屬於你的工作流程的權杖，且無法被擷取或重複使用。

### 自動產生來源證明

透過受信任發布進行發布時，npm 會自動產生來源證明（provenance attestation），提供套件真實性的密碼學證明。這有助於使用者驗證套件來自合法來源，且未被竄改。

更多資訊請參閱 [npm 受信任發布文件](https://docs.npmjs.com/trusted-publishers)。

## 12) 防止相依性混淆攻擊

相依性混淆攻擊發生於攻擊者在公開 npm 登錄庫上，以與你的內部私有套件相同的名稱，但較高的版本號碼，發布惡意套件。當你執行 `npm install` 時，npm 可能因為較高的版本，而解析公開的惡意套件，而不是你的內部套件。

攻擊者通常透過以下方式發現內部套件名稱：

- 意外推送到公開 GitHub 儲存庫的外洩 `package.json` 檔案
- 提及內部工具或套件名稱的徵才啟事
- 揭露內部相依套件名稱的錯誤訊息或堆疊追蹤

為防範相依性混淆：

- 內部套件一律使用**帶 scope 的套件名稱**（例如 `@yourorg/package-name`，而不是 `package-name`）
- 設定你的 `.npmrc`，透過設定 `@yourorg:registry=https://your-private-registry.example.com`，明確地將帶 scope 的套件指向你的私有登錄庫
- 在公開 npm 登錄庫上發布一個空的預留套件，以保留你的內部套件名稱，防止攻擊者搶註這些名稱。

## 13) 在複製到正式環境之前，先驗證文件範例

函式庫的 README 檔案與官方範例，經常被直接複製到正式環境的程式碼中。雖然函式庫本身在內部可能使用安全的預設值，但它們的文件範例有時會展示不安全的模式，破壞了這些預設值。這就形成了「文件攻擊面」— 一類漏洞，其安全風險並非來自函式庫的程式碼，而是來自其文件教導開發者如何使用它的方式。

### 這個模式

函式庫在內部實作了強大的安全性，但其 README 範例為了簡潔或向後相容，使用了較弱的設定。開發者逐字複製這些範例，不知不覺地引入了函式庫原本設計要防止的漏洞。與供應鏈攻擊不同，這些漏洞能通過所有稽核工具，因為函式庫程式碼本身是安全的 — 只有被複製貼上的使用模式不安全。

### 真實案例

這個模式已在多個熱門 npm 套件中被記錄，這些套件的每週下載量合計超過 1.95 億次：

- **薄弱的金鑰衍生**：一個廣泛使用的加密函式庫，其 README 範例使用單次迭代的 MD5（EVP_BytesToKey）從密語衍生 AES 金鑰，使 GPU 每秒能測試數十億個候選密語。該函式庫自己的 PBKDF2 模組使用較強的預設值，但顯眼的 AES 範例並未使用它。
- **重新導向時的憑證暴露**：一個 HTTP 客戶端函式庫的 README 示範了一個 `beforeRedirect` 回呼，它在函式庫於協定降級（HTTPS 到 HTTP）期間已經移除授權標頭之後，又把它們重新注入，實際上繞過了函式庫自己的安全機制。
- **正規表示式錨定**：接受正規表示式模式進行驗證的函式庫（例如 JWT 受眾比對、CORS 來源比對），展示了像 `/example\.com/` 這種未加錨點的模式，它會符合 `malicious-example.com`。修正方式是 `^https:\/\/example\.com$`，但文件並未示範錨定。
- **不安全的隨機性**：一個檔案上傳函式庫的 README 使用 `Math.random()` 產生檔名，而該函式庫自己的預設值則使用 `crypto.randomBytes(16)`。依照 README 範例自訂檔名的開發者，會從密碼學級別的隨機性降級為可預測的隨機性。

### 如何保護自己

- **在沒有安全審查的情況下，絕不要把 README 範例複製到正式環境。** 將文件中的程式碼，視同你對待來自 Stack Overflow 的程式碼 — 作為起點，而不是可直接用於正式環境的解決方案。
- **檢查函式庫原始碼中的安全預設值。** 如果函式庫內部使用 `crypto.randomBytes()`、`PBKDF2` 或加了錨點的正規表示式模式，而 README 範例使用 `Math.random()`、`MD5` 或未加錨點的模式，請優先採用函式庫的內部做法。
- **驗證與安全相關的參數。** 當函式庫接受模式、金鑰或憑證作為輸入時，請確認你的用法符合該參數類型的安全最佳實務（加錨點的正規表示式、經驗證的加密、僅限 HTTPS 的憑證）。
- **回報不安全的文件。** 如果你發現某個 README 範例教導了不安全的模式，請向維護者提出 issue。文件漏洞會影響每一位複製該範例的開發者。

關於這個模式的更多背景，請參閱 [Node.js Security Working Group](https://github.com/nodejs/security-wg/issues/1560) 的討論。

## 最終建議

為我們的 npm 安全最佳實務清單收尾的，是下列降低這類攻擊風險的技巧：

- 把套件安裝指示複製貼上到終端機時要格外小心。務必在原始碼儲存庫以及 npm 登錄庫上驗證，這確實是你打算安裝的套件。你可以使用 `npm info` 驗證套件的中繼資料，以取得關於貢獻者與最新版本的更多資訊。
- 在日常工作流程中，預設讓 npm 處於登出狀態，這樣你的憑證就不會成為容易導致帳號被入侵的弱點。
- 安裝套件時，附加 `--ignore-scripts` 以降低任意指令執行的風險。例如：`npm install my-malicious-package --ignore-scripts`

## 參考資料

- [npm：搭配 OIDC 的受信任發布](https://docs.npmjs.com/trusted-publishers/)
- [npm：設定雙因素驗證](https://docs.npmjs.com/configuring-two-factor-authentication/)
