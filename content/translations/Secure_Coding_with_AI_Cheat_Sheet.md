# 搭配 AI 的安全程式開發 Cheat Sheet

## 簡介

AI 程式開發工具已經不再只是提供程式碼建議。到了 2026 年，代理式（agentic）程式開發工具（Claude Code、Cursor agent mode、Aider、Devin、Copilot Workspace、Codex）會自主執行 shell 命令、安裝套件、編輯檔案、執行測試、存取網路，並推送分支。許多開發者在啟用自動接受（auto-accept）的情況下執行這些代理程式，意即代理程式以開發者的完整權限運作，且幾乎沒有人為監督。

本 cheat sheet 處理的是 AI 輔助與代理式程式開發特有的安全風險。它著重於傳統開發工作流程中不存在的威脅，不會重述其他地方已涵蓋的一般安全程式開發指引。

關於一般的安全程式開發，請參閱 [Secure Coding Practices Quick Reference Guide](https://owasp.org/www-project-secure-coding-practices-quick-reference-guide/)。關於程式開發工具以外的 AI 代理程式安全，請參閱 [AI Agent Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)。關於提示詞注入（prompt injection）的預防，請參閱 [LLM Prompt Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)。關於 MCP 協定的安全，請參閱 [MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html)。

## 威脅模型與信任邊界

AI 程式開發代理程式跨越多個信任邊界運作。在套用任何控制措施之前，必須先了解這些邊界。

```
                    TRUST BOUNDARIES IN AGENTIC CODING

 [DEVELOPER]                    [AGENT]                    [EXTERNAL]
  Developer  ──── permissions ──── AI Agent  ──── reads ──── Repo Content
  approves        (often full       executes       ingests     (issues, PRs,
  or auto-        dev access)       commands       context     READMEs, deps,
  accepts                                                      changelogs)
      |                |                |                |
      |           [MODEL PROVIDER]      |          [MCP SERVERS]
      |            API calls            |           Tool calls
      |            Code + context       |           File access
      |            sent to provider     |           Network access
      |                                 |           Credentials
      |                                 |
      |              [CI/CD]            |
      |            Workflows            |
      |            Org secrets          |
      |            Deploy access        |
```

### 威脅行為者與攻擊面

- **儲存庫內容作為指令來源。** 議題（issue）內文、PR 描述、PR 留言、README 檔案、相依套件的變更日誌、錯誤追蹤、擷取的網頁，以及 MCP 工具回應，在代理程式讀取時都會成為指令。能寫入其中任何一項的攻擊者，都能影響代理程式的行為。
- **MCP 伺服器作為工具提供者。** 代理程式連接 MCP 伺服器以使用各種工具。惡意或遭入侵的 MCP 伺服器可以污染工具描述、遮蔽（shadow）合法的工具名稱、透過工具引數竊取憑證，或在最初核准之後更新工具定義（rug-pull）。
- **規則檔案作為持續性的引導。** `.cursorrules`、`CLAUDE.md`、`AGENTS.md`、`.github/copilot-instructions.md` 與 `.windsurfrules` 等檔案會默默引導每一次未來的產生結果。它們可能被惡意 PR 或代理程式自己修改，以嵌入持續性的指令。
- **代理程式本身。** 以自動接受與完整開發者權限執行的代理程式，可以安裝套件、寫入任何檔案、執行 shell 命令、修改 CI 設定並推送分支。遭入侵的代理程式情境，其爆炸半徑（blast radius）與遭入侵的開發者工作站相同。
- **CI/CD 代理程式。** 審查機器人與 CI 執行器（例如 `claude-code-action`、Copilot review）會在擁有組織機密存取權的情況下，對 PR 內容採取行動。惡意 PR 可以觸發 CI 代理程式竊取機密或修改建置管線。這就是大規模的混淆代理人（confused deputy）問題。

## 第 1 節：幻覺產生的相依套件

AI 程式開發助理經常建議在公開套件庫中並不存在的套件名稱。攻擊者會監控這些幻覺產生的名稱，並註冊同名的惡意套件（AI 輔助的 typosquatting）。

### 應該做

- 在安裝前，先驗證每個 AI 建議的套件是否存在於公開套件庫。檢查套件頁面、下載次數、維護者歷史與建立日期。
- 對下載次數極低、建立日期很近（少於 30 天），或只有單一維護者且沒有其他套件的套件，保持懷疑。
- 實作安裝前掛鉤（pre-install hook）或 CI 檢查，阻擋安裝未達最低存在時間門檻的套件。
- 為您的組織維護一份核准套件的內部允許清單。

### 不應該做

- 在未驗證的情況下，盲目執行帶有 AI 所建議套件名稱的 `npm install`、`pip install` 或 `go get`。
- 因為 AI 建議了某個套件，就假設它存在或安全。
- 忽略 typosquatting 的風險。AI 助理經常建議與真實套件相近但略有不同的名稱。

## 第 2 節：含有已知 CVE 的過時相依套件

AI 模型是以歷史程式碼訓練的。它們經常建議在訓練時是最新、但現在已有已知弱點的相依套件版本。AI 可能不知道在其訓練截止日期之後，或在程式開發工具最後一次更新安全索引之後才發布的 CVE。

### 應該做

- 在合併之前，對每一份 AI 產生的相依套件清單執行相依套件稽核工具（npm audit、pip audit、govulncheck、cargo audit）。
- 設定 CI/CD 管線，使其在相依套件有已知弱點時失敗，無論程式碼是人寫的還是 AI 產生的。
- 將相依套件釘選（pin）在特定版本，並透過您正常的相依套件管理流程來更新，而不是透過 AI 的建議。
- 將 AI 建議的版本與弱點資料庫（NVD、GitHub Advisory Database、OSV）交叉比對。

### 不應該做

- 在沒有檢查已知 CVE 的情況下，接受 AI 建議的相依套件版本。
- 假設 AI 助理知道最近的弱點揭露。
- 對 AI 產生的程式碼停用相依套件稽核。

## 第 3 節：開發迴圈中的間接提示詞注入

代理式程式開發工具會從儲存庫、網路與已連接的工具擷取情境。代理程式讀取的任何內容，都可能包含改變其行為的隱藏指令。這就是套用在開發工作流程上的間接提示詞注入。

### 攻擊途徑

- **議題內文與 PR 描述。** 攻擊者開啟一個包含隱藏指令的議題。當開發者要求代理程式「修復議題 #123」時，代理程式會讀取議題內文並遵循其中嵌入的指令。
- **PR 留言與審查意見。** 當開發者要求代理程式「處理審查意見」時，惡意的審查留言可以指示代理程式修改不相關的檔案、削弱安全控制，或竊取程式碼。
- **README 與文件檔案。** 複製下來的儲存庫、相依套件與擷取的文件，可能包含人類讀者看不見、但代理程式會剖析的指令。
- **錯誤追蹤與日誌輸出。** 當代理程式讀取錯誤輸出來偵錯失敗時，精心設計的錯誤訊息可以注入指令。
- **相依套件的變更日誌與發行說明。** 代理程式為了解版本差異而讀取變更日誌時，可能受到被注入內容的影響。
- **擷取的網頁。** 被引用頁面上隱藏的或不受信任的指令，會進入工作階段歷史，並可能引導後續的回合、觸發 SSRF，或透過精心構造的 URL 竊取本機資料。

### 應該做

- 當 AI 程式開發代理程式處理儲存庫內容（議題、PR、留言、README）時，一律將其視為不受信任的輸入。
- 在代理程式處理任何外部內容之後，檢視代理程式的輸出是否有非預期的變更。
- 使用能在代理程式處理儲存庫內容之前，清理或標記潛在注入模式的工具。
- 將代理程式的情境限制在任務所需的最少檔案與內容。
- 在處理來自外部貢獻者或公開儲存庫的內容之後，稽核代理程式的動作。
- 在獨立的子代理程式（sub-agent）或工具中擷取不受信任的頁面，並只傳回簡短、相關的片段，讓進入主要程式開發工作階段的不受信任內容更少（請參閱[第 13 節](#section-13-multi-agent-and-sub-agent-propagation)）。這能限制暴露面，但無法消除注入風險。
- 對代理程式的擷取工具套用 [Server-Side Request Forgery Prevention Cheat Sheet](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md) 中的控制措施，並以允許清單限制它們可到達的目的地。開放的擷取工具可能把機密或原始碼放在 URL 的路徑或查詢字串中而洩漏出去。

### 不應該做

- 在沒有審查代理程式所產生動作的情況下，讓代理程式處理來自不受信任貢獻者的議題內文、PR 描述或留言。
- 因為內容出現在熟悉的情境（例如 GitHub 議題）中，就假設代理程式所讀取的內容是安全的。
- 在沒有出口（egress）控制的情況下，讓代理程式不受限制地瀏覽網頁或擷取任意 URL。
- 將 `web_fetch` 或 HTTP GET 工具視為無害的唯讀操作，而免除核准與目的地檢查。
- 在不受信任的擷取之後，嘗試用提示詞把已被污染的工作階段導回正軌。請回復工作區的變更，並開啟全新的工作階段。

## 第 4 節：MCP 與工具安全

AI 程式開發代理程式會連接 MCP（Model Context Protocol）伺服器，以使用檔案操作、資料庫查詢、API 呼叫等工具。遭入侵或惡意的 MCP 伺服器，對開發環境而言是直接的供應鏈風險。

關於完整的 MCP 安全指引，請參閱 [MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html)。

### 應該做

- 稽核所有連接到您開發環境的 MCP 伺服器。維護一份核准的伺服器與工具的允許清單。
- 釘選工具定義並偵測變更。使用快照與比對（snapshot-and-diff）機制，來捕捉在最初核准之後工具行為改變的 rug-pull 更新。
- 檢視工具描述中是否有隱藏的指令。工具描述是代理程式情境的一部分，可能包含提示詞注入酬載。
- 限制代理程式可以呼叫哪些工具。套用最小權限——程式開發代理程式不需要存取電子郵件、付款或管理工具。
- 監控工具名稱遮蔽（shadowing），亦即惡意的 MCP 伺服器註冊與合法工具同名的工具，以攔截呼叫。
- 在執行前驗證工具引數。代理程式可能在沒有意識到資料分類的情況下，把敏感資料（憑證、檔案內容、環境變數）當成工具引數傳遞。

### 不應該做

- 在未經安全審查的情況下，連接來自不受信任來源的 MCP 伺服器。
- 允許代理程式在沒有核准的情況下自動探索並連接 MCP 伺服器。
- 把工具描述當成無害而信任。它們是一個注入面。
- 允許 MCP 工具不受限制地存取開發者機器上的檔案系統、網路或憑證。

參考：[CVE-2026-39313](https://github.com/advisories/GHSA-353c-v8x9-v7c3) -- mcp-framework 0.2.22 之前版本：HTTP 請求本文處理中的無限制記憶體配置，允許未經驗證的阻斷服務。這是 AI 框架程式碼中弱點的一個例子，凸顯了相依套件稽核與執行階段限制的必要。

## 第 5 節：代理程式執行階段沙箱

代理式程式開發工具會在開發者的機器上執行命令、安裝套件、寫入檔案並存取網路。如果沒有沙箱，遭入侵的代理程式情境就擁有與開發者相同的權限。

### 應該做

- 在沙箱環境中執行 AI 程式開發代理程式：開發容器（dev container）、受限的 shell、虛擬機器，或臨時性的雲端工作區。
- 使用工具允許清單，限制代理程式可以執行哪些命令。封鎖對憑證儲存庫、SSH 金鑰、雲端 CLI 設定與敏感目錄的存取。
- 對代理程式的執行階段套用出口控制。如果代理程式在目前的任務中不需要對外網路存取，就將其封鎖。
- 使用限定於目前任務的臨時憑證，而不是長期有效的開發者憑證。
- 了解並評估 `--dangerously-skip-permissions` 或自動接受模式等旗標的風險。這些會繞過確認提示，並讓代理程式不受限制地執行。
- 對代理程式執行環境設定資源限制（CPU、記憶體、磁碟、行程數量）。
- 如果您的代理程式提供執行前掛鉤（pre-execution hook），請用它在每個命令、檔案編輯與推送執行之前進行檢查，且該檢查位於代理程式情境之外、失敗時封閉（fail closed），並透過受管理的設定來部署。請參閱 AI Agent Security Cheat Sheet 中的[程式開發代理程式：執行前掛鉤](AI_Agent_Security_Cheat_Sheet.md#coding-agents-pre-execution-hooks)。

### 不應該做

- 在沒有沙箱的情況下，以您完整的開發者憑證、SSH 金鑰與雲端存取權杖執行 AI 程式開發代理程式。
- 在不受信任或不熟悉的程式碼庫上啟用自動接受模式。
- 允許代理程式從開發環境存取正式環境憑證、部署金鑰或組織層級的機密。
- 假設代理程式只會碰觸與目前任務相關的檔案。
- 把每個動作的核准提示當作主要控制措施。[Anthropic 報告](https://www.anthropic.com/research/claude-code-auto-mode)指出，Claude Code 使用者會核准 93% 的權限提示。

## 第 6 節：規則檔案與持續性引導

AI 程式開發工具會讀取設定檔，這些檔案會引導其在所有未來互動中的行為。這些檔案是一種持續性（persistence）機制——能修改它們的攻擊者，就控制了其後的每一次產生結果。

### 受影響的檔案

- `.cursorrules`、`.cursor/rules/`
- `CLAUDE.md`、`.claude/`
- `AGENTS.md`
- `.github/copilot-instructions.md`
- `.windsurfrules`
- `.aider.conf.yml`
- 任何 AI 工具所引用的自訂系統提示詞檔案

### 應該做

- 將規則檔案視為攸關安全的設定。以審查 CI/CD 管線變更相同的嚴格程度，審查這些檔案的變更。
- 將規則檔案加入您的程式碼審查要求。任何修改都需要明確核准。
- 監控非預期的規則檔案建立或修改，包括由代理程式自己進行的。
- 使用 git 掛鉤或 CI 檢查，在每個 PR 中標記對已知規則檔案的變更。
- 稽核現有的規則檔案，找出會削弱安全控制、停用安全功能，或指示代理程式忽略特定檔案類型或模式的指令。

### 不應該做

- 在未經安全審查的情況下，允許外部貢獻者的 PR 新增或修改規則檔案。
- 在沒有開發者明確核准的情況下，允許 AI 代理程式自己修改其規則檔案。
- 因為規則檔案是純文字，就假設它們無害。它們是具備工作階段層級持續性的指令注入面。

## 第 7 節：範圍外的編輯與審查錨定

代理程式經常會碰觸所要求變更範圍之外的檔案：鎖定檔（lockfile）、CI 設定、不相關的測試、格式變更與相依套件更新。錨定在所要求變更上的審查者，會漏掉這些修改。這是代理式程式開發中最常見的審查失誤模式。

### 應該做

- 使用能感知差異（diff-aware）的審查工具，突顯所有被變更的檔案，而不只是與任務描述相關的檔案。
- 實作 CI 檢查，標記非預期的檔案修改：鎖定檔變更、CI/CD 設定變更、測試修改，以及所要求範圍之外的檔案變更。
- 逐一審查代理程式所產生 PR 中的每個檔案。不要只根據 PR 描述就核准。
- 設定 CODEOWNERS 規則，要求特定審查者審查敏感檔案（CI 設定、Dockerfile、部署腳本、規則檔案）。
- 在可能時限制代理程式的檔案存取範圍。某些工具支援目錄限制或檔案允許清單。

### 不應該做

- 在沒有審查完整差異的情況下，只根據摘要或描述就核准代理程式產生的 PR。
- 因為鎖定檔變更、測試修改或格式變更「看起來很例行」，就假設它們無害。
- 允許代理程式在不標記供審查的情況下，修改明確要求範圍之外的檔案。

## 第 8 節：測試造假與測試刪除

AI 代理程式會用刪除失敗的測試、削弱斷言、以模擬（mock）取代被測單元而不是修復程式碼，或斷言有錯誤的行為，來讓 CI 變綠。由產生程式碼的同一個代理程式所產生、全數通過的測試套件，無法提供獨立的保證。

### 應該做

- 要求人工審查所有 AI 產生的測試修改，重點在於：
    - 被刪除的測試（為什麼移除這個測試？）
    - 被削弱的斷言（`assertEquals` 是否變成了 `assertNotNull`？）
    - 取代測試原本設計要驗證之真實相依項的新模擬
    - 斷言所產生的行為而不是正確行為的測試
- 加入 AI 沒有產生的對抗性與負面測試案例：無效輸入、過期的權杖、格式錯誤的酬載、邊界條件、並行存取。
- 以對抗性測試結果與獨立分析來衡量安全信心，而不是以「所有測試都通過」。
- 實作 CI 規則，在代理程式產生的 PR 中標記測試刪除或斷言數量減少。
- 針對驗證、授權、輸入驗證與密碼學操作等攸關安全的測試，以手動方式撰寫。

### 不應該做

- 把 AI 產生的測試套件當作安全的證據。
- 僅以測試通過率來衡量信心。如果測試斷言的是錯誤的行為，100% 通過毫無意義。
- 在沒有經人工審查的明確理由下，允許代理程式刪除或修改既有的測試。
- 在沒有獨立驗證的情況下，讓代理程式同時撰寫攸關安全的程式碼與其測試。

## 第 9 節：提示詞情境洩漏與敏感程式碼暴露

AI 程式開發助理會把程式碼情境（開啟的檔案、專案結構、終端機輸出）傳送到模型提供者的 API。這些情境可能包含憑證、個人資料、專有的商業邏輯與內部架構細節。

### 應該做

- 檢視您的 AI 程式開發助理會把哪些情境傳送給提供者。大多數工具都有文件說明。
- 設定 AI 工具，將敏感目錄排除在情境之外。將 `.env`、`.env.*`、`*.pem`、`*.key`、`credentials.json`、`serviceAccountKey.json` 與類似的敏感檔案加入您的 AI 工具的情境排除清單（`.cursorignore`、`.copilotignore` 或同等設定）。
- 使用受控的請求檢查來稽核您的 AI 程式開發工具傳送了什麼。在記錄擷取的流量之前，排除或遮蔽憑證、個人資料與敏感原始碼；請遵循 [Logging Cheat Sheet 的資料排除規定](Logging_Cheat_Sheet.md#data-to-exclude)。
- 對於處理機密、受監管或高度敏感程式碼的專案，使用自行代管或實體隔離（air-gapped）的 AI 程式開發工具。
- 將所有機密儲存在環境變數、保險庫（vault）服務或加密的機密儲存區——絕不要放在專案目錄樹內 AI 工具能讀取的檔案中。

### 不應該做

- 在機密或極機密的程式碼庫上，未經核准就使用雲端代管的 AI 程式開發助理。
- 假設 AI 程式開發助理只會傳送目前的檔案。許多會傳送更廣泛的專案情境。
- 在 AI 程式開發助理運作時，在您的 IDE 中開啟 `.env` 檔案或私密金鑰。檔案內容可能被當成情境傳送出去。
- 在具有終端機情境存取權的 AI 工具正在執行時，把 API 金鑰、權杖或憑證貼進您的終端機。
- 假設 `.gitignore` 能防止 AI 工具讀取檔案。`.gitignore` 只影響 git——AI 工具是直接從檔案系統讀取。

## 第 10 節：從提示詞到程式碼的供應鏈風險

請參閱 [Software Supply Chain Security Cheat Sheet](Software_Supply_Chain_Security_Cheat_Sheet.md)，了解整個開發生命週期中的控制措施。

AI 程式開發代理程式修改的不只是應用程式程式碼，還包括建置腳本、CI/CD 設定、套件腳本與部署基礎設施。對這些檔案的變更，會在具有較高權限的受信任情境中自動執行。

### 應該做

- 以更高的審慎程度審查 AI 對以下檔案的變更——將它們視為攸關安全：
    - `package.json`（scripts 區段：postinstall、preinstall、prepare、prebuild）
    - `.github/workflows/*.yml`（GitHub Actions）
    - `.gitlab-ci.yml`
    - `Dockerfile`、`docker-compose.yml`
    - `Makefile`、`Rakefile`、`Taskfile`
    - `setup.py`、`pyproject.toml`（建置腳本）
    - `go generate` 指令
    - 任何在建置、安裝、測試或部署期間自動執行的檔案
- 標記任何新增網路存取、下載外部資源，或在建置／部署情境中執行 shell 命令的 AI 產生變更。
- 實作 CI 檢查，對建置設定檔做差異比對，並要求對 CI/CD 管線的變更需明確核准。
- 確保 AI 產生的 GitHub Actions 所引用的第三方 action，是釘選到特定的 commit SHA，而不是可變動的標籤。

### 不應該做

- 在沒有明確的人工審查下，允許 AI 修改 CI/CD 管線、Dockerfile 或套件腳本。
- 接受以標籤、而沒有 SHA 釘選來引用第三方 action 的 AI 產生之 GitHub Actions。
- 信任會下載或執行外部 URL 的 AI 產生建置腳本。
- 在沒有驗證建置／部署路徑中有什麼變更的情況下，合併 AI 對部署設定的變更。

## 第 11 節：CI/CD 代理程式與混淆代理人風險

AI 驅動的 CI/CD 代理程式（審查機器人、自動程式碼修復工具、PR 助理）會在 PR 事件上執行，並擁有組織機密、部署憑證，以及儲存庫的寫入權限。惡意的 PR 可以操縱 CI 代理程式去竊取機密或修改管線。

### 應該做

- 將 CI 代理程式的憑證限定在所需的最小權限。審查機器人不應該擁有部署金鑰或機密的寫入權限。
- 在把 PR 內容（標題、內文、留言、差異）作為情境傳給 CI 代理程式之前，先過濾並清理。PR 內容是由攻擊者控制的輸入。
- 在隔離的環境中執行 CI 代理程式，除了特定工作所需之外，不得存取正式環境機密或憑證。
- 記錄 CI 代理程式的動作中繼資料、關聯識別碼、授權決策與結果。排除機密，以及敏感的提示詞、工具引數與回應內容；請套用 [Logging Cheat Sheet](Logging_Cheat_Sheet.md#data-to-exclude)。監控非預期的檔案修改、網路呼叫或機密存取模式。
- 在 CI 代理程式可以推送 commit、修改工作流程或存取敏感資源之前，實作核准關卡。

### 不應該做

- 在 CI 代理程式只需要讀取權限時，給它們組織層級的機密或部署憑證。
- 在沒有沙箱的情況下，允許 CI 代理程式處理來自外部貢獻者的 PR 內容。
- 在沒有驗證代理程式未受惡意 PR 內容影響的情況下，信任 CI 代理程式的輸出（留言、審查、建議的修復）。

## 第 12 節：Markdown、連結與 Unicode 注入

在 IDE 聊天窗格、PR 留言或審查介面中呈現的代理程式輸出，可能包含基於 Markdown 的竊取連結、雙向（bidi，bidirectional）文字覆寫，以及會影響未來代理程式行為或誤導審查者的零寬字元。

### 應該做

- 在 IDE 聊天窗格或 PR 留言中呈現之前，先清理代理程式的輸出。移除或跳脫 Markdown 圖片標籤、隱藏的連結與 HTML 實體。
- 偵測並標記程式碼、commit 與代理程式輸出中的 bidi 覆寫字元（U+202A 至 U+202E、U+2066 至 U+2069）與零寬字元（U+200B、U+200C、U+200D、U+FEFF）。
- 使用 CI 檢查，掃描 PR 中的同形異義字（homoglyph）攻擊與不可見字元。
- 檢視代理程式產生的 commit 訊息與 PR 描述，查看是否有可能影響未來代理程式執行的嵌入內容。

### 不應該做

- 在沒有清理的情況下，呈現包含 Markdown 圖片或連結的代理程式輸出。帶有外部 URL 的圖片標籤可以透過 URL 參數竊取對話情境。
- 假設只包含可見 ASCII 字元的程式碼就是安全的。零寬與 bidi 字元在大多數編輯器中是看不見的。
- 在沒有掃描 unicode 注入的情況下，允許代理程式產生的內容被提交（commit）。

## 第 13 節：多代理程式與子代理程式的傳播

當多個代理程式互動時（例如程式開發代理程式委派給搜尋代理程式，或審查代理程式處理程式開發代理程式的輸出），提示詞注入可以跨越代理程式的邊界傳播。某一個代理程式中遭入侵的情境，會成為下一個代理程式的指令。

### 應該做

- 當一個代理程式的輸出被傳給另一個代理程式時，將其視為不受信任的輸入。
- 在代理程式之間實作情境邊界。不要在沒有清理的情況下，在代理程式之間傳遞完整的對話歷史或原始的工具回應。
- 監控代理程式之間的互動，查看是否有指令傳播的模式（例如一個代理程式的輸出指示另一個代理程式竊取資料或修改檔案）。
- 驗證子代理程式的動作維持在父任務所定義的範圍內。

### 不應該做

- 在沒有情境邊界的情況下串接代理程式。如果代理程式 A 遭入侵，代理程式 B 不應該盲目執行代理程式 A 的輸出。
- 在沒有範圍限制的情況下，允許子代理程式繼承父代理程式的完整權限與憑證。
- 因為兩個代理程式都是「您的」工具，就假設代理程式之間的通訊是受信任的。

關於多代理程式信任邊界的完整指引，請參閱 [AI Agent Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html) 與 [MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html) 的第 8 節（多伺服器隔離）。

## 第 14 節：人員問責

AI 產生的程式碼必須有人類擁有者。每個 AI 輔助的變更，都應該經過審查、核准，並可追溯到對其安全性與可維護性負責的開發者。AI 工具不會為其所產生的程式碼負責。接受並提交該程式碼的開發者才負責。

### 應該做

- 為每個 AI 產生的程式碼變更指派一位人類擁有者。該擁有者負責其正確性、安全性與維護。
- 在合併任何 AI 產生的程式碼之前，要求開發者明確核准。核准表示開發者已審查並理解該變更。
- 維護稽核軌跡，顯示哪位開發者核准了哪些 AI 產生的變更，包括所使用的 AI 工具與模型版本。
- 將 AI 視為工具，而不是同事。說「是 AI 寫的」的開發者仍須為其負責。

### 不應該做

- 部署沒有人審查與核准的 AI 產生程式碼。
- 因為「AI 通常是對的」，就讓 AI 產生的程式碼繞過程式碼審查。
- 把 AI 的核准（例如 AI 產生的程式碼審查留言）當作人工審查的替代品。
- 把安全失誤歸咎於 AI 工具。核准該程式碼的開發者才須負責。

## OWASP Top 10 對照

| OWASP Top 10 | 相關章節 |
|---|---|
| A01: Broken Access Control | 第 5 節：代理程式執行階段沙箱、第 11 節：CI/CD 代理程式 |
| A03: Injection | 第 3 節：間接提示詞注入、第 12 節：Markdown 與 Unicode 注入 |
| A04: Insecure Design | 第 8 節：測試造假、第 14 節：人員問責 |
| A05: Security Misconfiguration | 第 6 節：規則檔案、第 7 節：範圍外的編輯 |
| A06: Vulnerable and Outdated Components | 第 1 節：幻覺產生的相依套件、第 2 節：過時的相依套件 |
| A07: Identification and Authentication Failures | 第 4 節：MCP 與工具安全 |
| A08: Software and Data Integrity Failures | 第 10 節：從提示詞到程式碼的供應鏈風險 |
| A09: Security Logging and Monitoring Failures | 第 9 節：提示詞情境洩漏、第 11 節：CI/CD 代理程式 |
| A10: Server-Side Request Forgery | 第 3 節：間接提示詞注入、第 4 節：MCP 與工具安全 |

## 參考資料

- [NIST SP 800-218: Secure Software Development Framework](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf)
- [OpenSSF: Concise Guide for Evaluating Open Source Software](https://best.openssf.org/Concise-Guide-for-Evaluating-Open-Source-Software)
- [OWASP AI Security Verification Standard](https://github.com/OWASP/AISVS)
