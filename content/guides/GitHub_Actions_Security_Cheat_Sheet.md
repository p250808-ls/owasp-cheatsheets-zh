---
title_zh: GitHub Actions 安全
category: supply-chain
level: 進階
summary: 防止 GitHub Actions 流程被攻擊者利用，造成機密外洩或發布被污染。
---

## 一句話重點

把 CI/CD 流程當成最高價值的正式環境，不讓不可信程式碼拿到機密或寫入權限。

## 白話解釋

GitHub Actions 是替你自動測試、打包、發布的機器人。它手上常常握有雲端金鑰、套件發布權杖等重要鑰匙，就像一位持有公司保險箱鑰匙的行政人員。如果攻擊者能讓這位行政人員執行他的指令，就等於拿到鑰匙。

原文列出四種主要後果：機密外洩、`GITHUB_TOKEN`（具寫入權限）被濫用、快取污染（cache poisoning，在快取放入惡意內容，讓後續的發布流程執行），以及「錢包攻擊」（denial-of-wallet，反覆觸發流程讓付費服務如 AI 審查產生巨額費用）。

最常見的入口是公開專案的 Pull Request：外部人員提交看起來正常的修改，流程自動執行；或在 PR 標題、留言中塞入惡意字串，被當成指令執行。

## 核心觀念

- **把流程當正式環境保護**：做威脅建模、程式碼審查，並假設會被入侵，準備事件應變計畫。
- **靜態分析**：啟用 CodeQL 的 `actions` 掃描，並搭配 Zizmor；設為合併前必過的檢查。
- **儲存庫設定**：啟用「外部貢獻者一律需核准」（首次貢獻者核准有風險）；`GITHUB_TOKEN` 預設只給唯讀；做好分支保護。
- **自架 Runner 要小心**：公開儲存庫不要使用；用臨時（ephemeral）Runner，不存機密，限制網路。
- **避免危險觸發條件**：避免 `pull_request_target` 與 `workflow_run`；`issue_comment` 要檢查執行者，並用提交的 SHA。
- **最小權限**：在流程層級設 `permissions: {}`，到各個 job 再給所需權限。
- **鎖定第三方 Action**：用完整 commit SHA 或 lockfile 固定版本，最小化使用第三方，並設定更新冷卻時間。
- **防注入**：不要把 PR 標題等內容直接放進 `run:`，改用中介環境變數。
- **機密處理**：優先改用 OIDC 短期權杖；不要用 `secrets: inherit`；`actions/checkout` 加 `persist-credentials: false`；發布流程停用快取。
- **AI 助手**：在 CI 中使用 AI 時限制其能力，防止提示詞注入。

## 實際例子

情境：流程把 PR 標題直接放進腳本。攻擊者把標題寫成含指令的字串，腳本在流程中執行，偷走機密。

```yaml
# ❌ 不安全：直接把使用者可控內容插進指令
- run: echo "${{ github.event.pull_request.title }}"

# ✅ 安全：先放進環境變數，再當資料使用
- run: echo "$PR_TITLE"
  env:
    PR_TITLE: ${{ github.event.pull_request.title }}
```

另一個情境：使用 `pull_request_target` 觸發，又檢出並執行外部 PR 的程式碼。該流程帶有機密與寫入權限，等於把鑰匙交給陌生人。

## 自我檢查清單

- [ ] 是否啟用 CodeQL（`language: actions`）或 Zizmor 掃描？
- [ ] 儲存庫是否設為「外部貢獻者一律需核准」？
- [ ] 預設 `GITHUB_TOKEN` 是否為唯讀，流程是否有 `permissions: {}`？
- [ ] 有沒有使用 `pull_request_target`、`workflow_run`，且是否檢出不可信程式碼？
- [ ] 所有第三方 Action 是否固定到完整 commit SHA（或 lockfile）？
- [ ] `run:` 區塊是否沒有直接插入不可信的內容？
- [ ] 是否改用 OIDC，減少長期有效的靜態憑證？
- [ ] 發布流程是否停用了快取，生產部署是否需要核准？

## 常見誤解

- **誤解**：Action 版本標籤（如 `v4`）已經固定了。
  **事實**：標籤可以被移動，建議用完整 commit SHA，並檢查是否為冒名提交。
- **誤解**：只要靠「首次貢獻者核准」就能擋住惡意 PR。
  **事實**：攻擊者可以先提交無害修改取得信任，之後再送惡意修改。
- **誤解**：標籤（label）觸發就等於已審查過。
  **事實**：貼標籤的權限不代表程式碼已被審查，要檢查操作者並檢出當時的確切 SHA。

## 延伸閱讀

- [CI/CD 安全](CI_CD_Security_Cheat_Sheet.md)
- [軟體供應鏈安全](Software_Supply_Chain_Security_Cheat_Sheet.md)
- [工作負載身分聯邦](Workload_Identity_Federation_Cheat_Sheet.md)
- [機密管理](Secrets_Management_Cheat_Sheet.md)
