---
title_zh: NPM 安全最佳實務
category: supply-chain
level: 中級
summary: 使用與發布 npm 套件時，如何防止洩漏機密、惡意套件與供應鏈攻擊。
---

## 一句話重點

別把機密發布出去，也別輕易執行不認識的套件程式碼。

## 白話解釋

npm 像是一間巨大的免費五金行，你的專案會從裡面拿幾十甚至幾百個零件，而這些零件又各自帶著更多零件。方便的代價是：任何一個零件被動手腳，你的專案就跟著中招。安裝套件時，npm 甚至會自動執行套件作者寫的腳本（例如 `postinstall`），攻擊者只要讓你裝到惡意套件，就能在你電腦或 CI 上執行任意指令，偷走環境變數或 token。

另一面是你自己發布套件的風險：不小心把 `.env` 這類機密一起打包上傳、發布用的 token 外洩、帳號沒開 2FA。攻擊者的手法也很多樣：名字相近的套件（typosquatting）、AI 幻想出的套件名被搶註（slopsquatting）、用更高版本號的公開套件冒充你的內部套件（依賴混淆）。

原文歸納了 13 項實務，下面挑最關鍵的整理。

## 核心觀念

- **別發布機密**：`.gitignore` 與 `.npmignore` 同時存在時，只看 `.npmignore`，容易漏。建議在 `package.json` 用 `files` 白名單，並在發布前用 `--dry-run` 檢視會打包什麼。
- **鎖定 lockfile**：CI 與正式環境用 `npm ci`（Yarn 用 `yarn install --frozen-lockfile`），lockfile 與 `package.json` 不一致就中止，而不是偷偷裝別的版本。
- **忽略執行腳本**：安裝時加 `--ignore-scripts`，或在 `.npmrc` 設 `ignore-scripts=true`；真的需要的套件再用 `@lavamoat/allow-scripts` 建立白名單。
- **拿到別人的專案要先隔離**：例如假面試的「程式測驗」，應在無憑證、無網路或受限網路的拋棄式虛擬機執行；VS Code 先用受限模式；檢查 `.npmrc` 的 registry 與相依來源。
- **稽核與維持健康**：用 `npm outdated`、`npm doctor`，並用 SCA 工具與 OWASP Dependency-Track 監控已知漏洞；新版本先放一段時間再升級，並看更新紀錄。
- **供應鏈治理**：產生 SBOM（CycloneDX／SPDX）、簽署產物與出處（如 Sigstore）、使用私有或受審核的鏡像、限縮並輪替 CI 的 token，並在 CI 驗證。
- **開啟 2FA 並最小化 token**：傳統 token 已被撤銷；優先使用 OIDC 的「信任發布者（trusted publishing）」，必要時用細粒度 token，設最短有效期並定期 `npm token list` 檢查。
- **防範仿冒套件**：安裝前確認套件名稱、下載量、GitHub 儲存庫與發布歷史；AI 建議的套件要先 `npm view`；內部套件用 scope（如 `@yourorg/`）並在 `.npmrc` 指向私有 registry。
- **文件範例不一定安全**：README 的範例可能示範較弱的做法（如 MD5 衍生金鑰、未錨定的正規表示式），複製進正式環境前要審查。

## 實際例子

情境：你請 AI 推薦一個套件，它給了 `node-fetch-promise`，但真正的套件叫 `node-fetch`。

```bash
# ❌ 不安全：不假思索安裝
npm install node-fetch-promise

# ✅ 安全：先確認，再用忽略腳本的方式安裝
npm view node-fetch-promise     # 查看是否存在、發布時間、維護者
npm install node-fetch --ignore-scripts
```

另一個例子：CI 上用 `npm install` 而不是 `npm ci`，有人改了 `package.json` 卻沒提交 lockfile，結果線上環境裝到不同版本。改用 `npm ci` 後，不一致就會直接失敗。

## 自我檢查清單

- [ ] 發布前是否用 `files` 白名單與 `npm publish --dry-run` 檢查包內容？
- [ ] CI 是否使用 `npm ci`（或 Yarn 的 frozen lockfile）？
- [ ] 是否設定 `ignore-scripts=true`，必要時才用白名單放行？
- [ ] 是否定期掃描相依套件漏洞並監控新 CVE？
- [ ] 是否產生 SBOM 並簽署發布產物？
- [ ] npm 帳號是否已啟用 2FA，發布是否改用 OIDC trusted publishing？
- [ ] 內部套件是否使用 scope 並設定私有 registry？
- [ ] 安裝陌生或 AI 推薦的套件前，是否確認名稱與來源？

## 常見誤解

- **誤解**：有 `.gitignore` 就不會把 `.env` 發布出去。
  **事實**：若同時存在 `.npmignore`，npm 只看它，`.gitignore` 的規則會被忽略。
- **誤解**：`--ignore-scripts` 之後專案就安全了。
  **事實**：只是延後；`npm start`、`npm test` 仍會執行腳本，應用程式本身也可能是惡意的。
- **誤解**：套件的 README 範例一定是安全的用法。
  **事實**：範例可能為了簡短而示範較弱的做法，複製前要審查。

## 延伸閱讀

- [軟體供應鏈安全](Software_Supply_Chain_Security_Cheat_Sheet.md)
- [有漏洞的相依套件管理](Vulnerable_Dependency_Management_Cheat_Sheet.md)
- [Node.js 安全](Nodejs_Security_Cheat_Sheet.md)
- [CI/CD 安全](CI_CD_Security_Cheat_Sheet.md)
