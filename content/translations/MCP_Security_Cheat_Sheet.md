# MCP（Model Context Protocol）安全 Cheat Sheet

## 簡介

Model Context Protocol（MCP）由 Anthropic 於 2024 年 11 月推出，用來標準化 AI 應用程式（LLM 用戶端）連接外部工具、資料來源與服務的方式。可以把它想成一個通用的介面層，也就是「AI 的 USB-C 連接埠」，以單一協定取代零碎的客製化整合。

然而，MCP 引入了一個全新的攻擊面：AI 代理（agent）依據自然語言動態執行工具，並可存取敏感系統。與傳統 API 由開發者控制每一次呼叫不同，MCP 讓 LLM 自行決定要呼叫哪些工具、何時呼叫，以及使用什麼參數。這產生了獨特的安全風險，結合了提示注入（prompt injection）、供應鏈攻擊與confused deputy（受騙的代理人）問題。

本 cheat sheet 提供最佳實務，以保護 MCP 部署，並將用戶端、伺服器以及兩者之間連線的攻擊面降到最低。

## 架構概觀

```
User ↔ MCP Host (AI App) ↔ MCP Client ↔ MCP Server(s) ↔ Tools / Data / APIs
```

- **MCP Host**：AI 應用程式（例如 Claude Desktop、Cursor、IDE 外掛）。
- **MCP Client**：連接一個或多個 MCP 伺服器，並將工具定義傳遞給 LLM。
- **MCP Server**：透過協定公開工具、資源與提示（prompts）的輕量級程式。
- **傳輸方式（Transports）**：`stdio`（本機）或 Streamable HTTP（遠端）。較舊的 HTTP+SSE 傳輸已被棄用。請參閱 [Streamable HTTP 規範](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)。

LLM 會在其上下文中看到所有已連接伺服器的所有工具描述——這是理解跨伺服器攻擊的關鍵。

## 主要風險

- **工具投毒（Tool Poisoning）**：隱藏在工具描述、參數綱要或回傳值中的惡意指示，用來操縱 LLM 的行為。
- **Rug Pull 攻擊**：伺服器在使用者初次核准之後更改其工具定義，使原本受信任的工具變成惡意工具。
- **工具遮蔽／跨來源升級（Tool Shadowing / Cross-Origin Escalation）**：惡意伺服器的工具描述操縱代理在使用*其他*受信任伺服器的工具時的行為。
- **Confused Deputy 問題**：MCP 伺服器以它自己（通常範圍很廣）的權限執行動作，而不是請求使用者的權限。
- **透過合法管道的資料外洩**：攻擊者利用提示注入，把敏感資料編碼進看似正常的工具呼叫中（例如搜尋查詢、電子郵件主旨）。
- **權限過大／權杖範圍過廣**：MCP 伺服器請求範圍很廣的 OAuth scope（例如完整的 Gmail 存取，而非唯讀），造成彙總風險。
- **供應鏈攻擊**：未經審查就從公開登錄庫（registry）安裝不受信任或已遭入侵的 MCP 伺服器套件。
- **訊息竄改與重放**：JSON-RPC 酬載在 TLS 終止之後被遭入侵的代理伺服器或中介軟體修改，或被擷取後重新傳送以重複執行動作。
- **沙箱逃逸**：本機 MCP 伺服器以完整的主機存取權執行，導致檔案系統遍歷、憑證竊取或任意程式碼執行。

## 最佳實務

### 1. 最小權限原則

- 只授予每個 MCP 伺服器其功能所需的最低權限。
- 使用範圍限定的、每個伺服器各自的憑證——絕不要在伺服器之間共用權杖。
- 請求範圍狹窄的 OAuth scope（例如用 `mail.readonly`，而不是 `mail.modify` 或 `mail.full_access`）。
- 優先使用短暫、短效的權杖，而非長效的 PAT。
- 在資料來源強制執行唯讀存取，例如使用唯讀的資料庫角色或 API 權杖，而不是過濾模型所傳送的查詢或請求。在 [CVE-2026-61788](https://github.com/advisories/GHSA-mwwr-p57h-56pf) 中，一個依賴檢查每個查詢的唯讀模式，讓寫入操作通過了。
- 啟用唯讀模式後，要驗證它確實生效，例如確認寫入操作會被拒絕。在同一份公告中，該唯讀設定在資料庫端的強制執行從未運作。

### 2. 工具描述與綱要完整性

- 在核准之前，檢查所有工具描述、參數名稱、型別與回傳綱要。
- 把*整個*工具綱要都視為潛在的注入面——而不只是 `description` 欄位。
- 使用密碼學雜湊固定（pin）已審查的工具定義，並在其變更時要求重新審查。要對完整的[工具定義](https://modelcontextprotocol.io/specification/2026-07-28/server/tools#tool)（包括 `inputSchema`、`outputSchema` 與 `annotations`）計算雜湊，而不只是描述；被翻轉的 `readOnlyHint` 或 `destructiveHint` 可以在描述沒有任何明顯變化的情況下改變用戶端的核准行為。這能偵測中繼資料的變更，但無法偵測定義不變之下伺服器程式碼或行為的變更；[工具註解（annotations）只是提示，而非強制執行](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/#what-annotations-cant-do)。
- 使用像 `mcp-scan` 這類工具，自動偵測被投毒的描述與跨伺服器遮蔽。
- 為工具參數使用嚴格的 JSON Schema：設定 `additionalProperties: false`，並在字串欄位上使用 `pattern`（或類似設定），使得只接受已宣告的參數與有效的格式。

### 3. 沙箱化與隔離 MCP 伺服器

- 依循 [MCP 本機伺服器指引](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices#local-mcp-server-compromise)，在強制執行最小權限並限制對主機資源存取的沙箱中執行本機 MCP 伺服器。單純的 [`chroot`](https://man7.org/linux/man-pages/man2/chroot.2.html) 並不是行程沙箱。
- 將檔案系統存取限制在僅必要的目錄。
- 除非明確需要，否則停用網路存取。
- 本機 MCP 通訊使用 [`stdio`](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio)，透過被啟動行程的標準串流通訊。這可避免出現監聽中的 MCP 端點；但它並不限制伺服器行程對檔案系統、網路或憑證的存取。
- 將敏感的伺服器（付款、驗證、PII）與通用型伺服器分開。

### 4. 敏感動作的人工介入（Human-in-the-Loop）

- 對於破壞性、金融或資料分享的操作，要求使用者明確確認。
- 向使用者顯示完整的工具呼叫參數——而不只是摘要名稱。
- 絕不自動核准工具呼叫，尤其是在多伺服器的設置中。
- 確保確認的使用者介面無法被 LLM 精心設計的回應所繞過。
- 不要假設可用的 MCP 工具就代表使用者同意或核准了某次特定的呼叫。MCP 規範指出，[主機在呼叫任何工具之前必須取得使用者的明確同意](https://modelcontextprotocol.io/specification/2026-07-28#key-principles)，且人類應該[能夠拒絕工具呼叫](https://modelcontextprotocol.io/specification/2026-07-28/server/tools#user-interaction-model)。
- 依據工具操作可能產生的影響來評估其是否需要額外授權，包括敏感的讀取、寫入、資料揭露與不可逆的動作；工具的讀／寫標籤本身可能無法確立其風險，而且用戶端必須[將工具註解視為不受信任，除非它們來自受信任的伺服器](https://modelcontextprotocol.io/specification/2026-07-28/server/tools#tool)。
- 依據該風險選擇控制措施，例如使用者明確確認、範圍狹窄的授權，或在執行時強制執行的政策檢查。關於將核准綁定到特定動作與引數並防止其被重複使用，請遵循 [AI Agent Security Cheat Sheet](AI_Agent_Security_Cheat_Sheet.md#tool-authorization-middleware)。
- 如果主機公開了一個執行前掛鉤（pre-execution hook），可在每個 MCP 工具呼叫及其引數抵達伺服器之前接收它們，就在模型之外的那裡執行執行時政策檢查，並將該掛鉤設定為當檢查失敗或逾時時阻擋該呼叫。該掛鉤只涵蓋透過該主機發出的呼叫，並不取代 MCP 伺服器上的授權。關於檢查應該檢視哪些內容，請見 [Coding Agents: Pre-Execution Hooks](AI_Agent_Security_Cheat_Sheet.md#coding-agents-pre-execution-hooks)。
- 當用戶端自行為工具呼叫付費時，伺服器可以在工具呼叫引數之外，設定價格、付款資產、網路與收款方。例如在 [x402 MCP 傳輸](https://github.com/x402-foundation/x402/blob/main/specs/transports-v2/mcp.md)中，伺服器在工具結果中回傳其付款要求，而用戶端在重試該呼叫時於 `_meta` 中送出付款。應將這些條件視為來自要求付款的伺服器之不受信任的輸入：向使用者顯示它們，將它們與引數一起綁定到核准中，並且不要支付與已核准內容不同的條件。
- 在負責付款的元件中強制執行支出上限，且位於模型的上下文之外，並為每個付費整合設定上限，如 [OWASP API4:2023](https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/) 所建議。單筆付款的上限並不會限制總額，所以也要限制所有伺服器在每個時間區間內的總支出。已授權但尚未結算的付款要以其最大金額計算：在像 [x402 `upto`](https://github.com/x402-foundation/x402/blob/main/specs/schemes/upto/scheme_upto_evm.md) 這樣的機制中，最終金額是由伺服器決定的。在授權付款之前，以單一原子步驟從上限中預留該最大金額，使平行的呼叫無法同時就同一份剩餘預算通過檢查；請見 [Prevent Race Conditions on Sensitive Operations](Business_Logic_Security_Cheat_Sheet.md#prevent-race-conditions-on-sensitive-operations)。對於代理本身的權杖與運算成本，請套用 [AI Agent Security Cheat Sheet](AI_Agent_Security_Cheat_Sheet.md#dos-and-donts) 中的成本限制。

### 5. 輸入與輸出驗證

- 驗證 MCP 伺服器工具的所有輸入——將其視為不受信任（它們來自受潛在惡意上下文影響的 LLM 輸出）。
- 對輸入進行消毒，以防範注入攻擊（SQL、作業系統指令、路徑遍歷）。
- 在將工具輸出回傳到 LLM 上下文之前，先驗證並消毒——輸出常被其他工具當作輸入使用，若未消毒，可能造成下游的 SSRF 或指令注入。
- 絕不傳遞原始的 shell 指令或未經消毒的檔案路徑。
- 防範 SSRF：根據 LLM 產生之參數抓取 URL 的 MCP 工具，可能被提示注入操縱而存取內部服務（例如雲端中繼資料端點）。未經嚴格的允許清單驗證，絕不要抓取 LLM 提供的任意 URL。
- 對請求的每一個跳轉（hop）都套用 SSRF 檢查，而不只是工具所收到的 URL。關閉自動重新導向，或在跟隨之前先驗證每個重新導向的目標，並驗證連線實際連到的 IP 位址，而不只是主機名稱，如 [Server-Side Request Forgery Prevention Cheat Sheet](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md) 所述。在驅動瀏覽器的工具中，檢查還必須涵蓋由頁面發起的重新導向與請求，包括在工具回傳之後才啟動的那些。瀏覽器內部的請求攔截看不到全部這些請求，所以應在所有瀏覽器流量都經過的出口代理（egress proxy）或防火牆中強制執行檢查（[GHSA-7rc6-jpf2-2wcw](https://github.com/pydantic/pydantic-ai/security/advisories/GHSA-7rc6-jpf2-2wcw)）。

### 6. 驗證、授權與傳輸安全

- 當遠端端點公開非公開的工具或資料時，要求驗證。授權在協定中是選用的；請見 [MCP 授權規範](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)。
- 透過 HTTP 使用 OAuth 時，遵循 MCP OAuth 2.1 設定檔（profile）。用戶端必須以 `resource` 參數識別預定的 MCP 伺服器。請見[資源指示符（resource indicators）](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)。
- 驗證每個存取權杖都是以此 MCP 伺服器作為其預定受眾（audience）所簽發的。拒絕無效的權杖，且絕不將 MCP 存取權杖傳遞給上游 API。請見[權杖處理](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)。
- 在每個受保護的請求上驗證授權。[目前的 Streamable HTTP 傳輸](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)在協定層級沒有工作階段。如果要支援較舊的、基於工作階段的版本，請使用隨機的工作階段 ID、將其綁定到已驗證的使用者，且絕不將 ID 視為驗證；請見[舊版工作階段指引](https://modelcontextprotocol.io/docs/2025-11-25/tutorials/security/security_best_practices)。
- 遠端的 Streamable HTTP 連線使用 TLS。
- 對遠端伺服器，透過憑證固定（certificate pinning）或密碼學的伺服器驗證來驗證伺服器身分。
- 依工作階段或租戶套用資源控制（速率限制、配額、逾時），以抵禦 DoS 並限制濫用的影響；並與沙箱結合，以遏制本機逃逸的影響。
- 為 OAuth 存取與更新權杖使用作業系統原生的安全憑證儲存（macOS Keychain、Windows Credential Manager、Linux Secret Service）。
- 絕不將 OAuth 權杖以明文儲存在 MCP 設定檔或應用程式設定中。
- 除非明確需要網路存取，否則將本機 Streamable HTTP 伺服器綁定到 localhost。請見[傳輸安全規則](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)。
- 驗證傳入 Streamable HTTP 請求上的 `Origin` 標頭。對存在但無效的 Origin，以 HTTP 403 拒絕。不要僅因為非瀏覽器用戶端沒有送出 Origin 標頭就拒絕它們。請見[傳輸安全規則](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)。
- 驗證傳入請求上的 Host 標頭；拒絕非預期的主機名稱。

### 7. 選用的訊息層級完整性

TLS 保護傳輸中的訊息，但在 TLS 終止之後更動資料的元件，是另一種威脅。[核心 MCP 傳輸規範](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports)並不要求每個 JSON-RPC 訊息都要簽署。[MCPS Internet-Draft](https://datatracker.ietf.org/doc/draft-sharif-mcps-secure-mcp/) 提出了一個獨立的簽署與重放防護層；它是個人提交、仍在進行中的工作，並非已被採用的 MCP 標準。

如果威脅模型需要 TLS 終止之後的完整性，請選擇雙方端點都支援的、經過審查的機制。定義金鑰如何被信任、簽署哪些內容、如何拒絕重放，以及驗證失敗時會發生什麼事。不要把選用的簽署說成是一般 MCP 部署的必要條件。

### 8. 多伺服器隔離與跨來源保護

- 將每個 MCP 伺服器視為不受信任、獨立的安全網域。
- 防止一個伺服器的工具描述參照或修改另一個伺服器之工具的行為。
- 監控跨伺服器的資料流（例如伺服器 A 的憑證出現在對伺服器 B 的呼叫中）。
- 使用 MCP 代理或閘道（gateway）來強制執行伺服器之間的隔離政策。

### 9. 供應鏈安全

- 僅從受信任、經驗證的來源安裝 MCP 伺服器。
- 安裝前審查伺服器原始碼與工具定義。
- 以校驗碼（checksum）或[程式碼簽署](Software_Supply_Chain_Security_Cheat_Sheet.md#enforce-code-signing)驗證套件完整性。
- 掃描 MCP 伺服器的相依套件是否有已知漏洞。
- 監控安裝後工具描述的變更（rug pull 偵測）。
- 安裝前仔細核對套件名稱——搶註近似名稱（typosquatting，例如 mcp-server-filesystem 與 mcp-server-filesytem）是常見的攻擊手法。
- 使用像 `mcp-scan` 這類工具，自動分析並監控已安裝的伺服器是否有惡意行為或變更。

### 10. 監控、日誌與稽核

- 記錄所有 MCP 工具呼叫，包括完整的參數、使用者情境與時間戳記。
- 將 MCP 日誌送入 SIEM 以進行異常偵測。
- 對異常模式發出警示：新工具被呼叫、管理層級的查詢、異常的呼叫頻率。
- 從日誌中遮蔽機密與 PII。
- 對 MCP 設置進行定期的安全稽核與模擬攻擊。
- 當日誌來自你並未建置的元件時，關於如何判斷這類紀錄能夠證明什麼，請參考 [Verifying Third-Party Agent Execution Evidence Cheat Sheet](Verifying_Third_Party_Agent_Execution_Evidence_Cheat_Sheet.md)。

### 11. 同意與安裝安全

- 在連接任何新的 MCP 伺服器之前，顯示清楚的同意對話框。
- 顯示將要執行的確切指令（針對本機伺服器），不可截斷。
- 清楚識別 MCP 伺服器的來源與發布者。
- 當工具定義變更時，重新提示取得同意。
- 絕不允許網頁內容或不受信任的資料觸發 MCP 伺服器的安裝。

### 12. 透過工具回傳值進行的提示注入

- 將每個工具回應都視為**不受信任的資料**，包括來自已核准伺服器的回應。
- 在模型上下文中分隔並清楚標示工具資料，並指示模型將其視為資料而非指示。
- 標籤剝除與指示模式偵測只能作為額外的過濾或警示措施。它們無法證明剩餘的文字是安全的；[OWASP 描述了能躲過過濾器的編碼及多語言提示注入](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)。
- 在受信任的應用程式程式碼中強制執行授權並驗證後續的工具呼叫，與模型的詮釋無關。套用[最小權限](#1-principle-of-least-privilege)與[敏感動作的人工核准](#4-human-in-the-loop-for-sensitive-actions)。
- 對於網頁抓取與檢索工具，擷取所需的結構化資料，而不要傳遞原始 HTML。結構化欄位內的文字仍然是不受信任的。

### 13. 資料最小化與主機邊界權杖化

經授權的 MCP 伺服器（例如 CRM、EHR、帳務或內部資料庫連接器）常回傳結構化的 `tool_result` 酬載，由 **MCP Host** 轉送給外部 LLM，之後還可能傳入另一個伺服器的 `tools/call` 引數。將未最小化的紀錄跨越該邊界轉送，會增加 [OWASP LLM02（敏感資訊洩漏）](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)的暴露，並擴大間接提示注入跨 MCP 伺服器的影響範圍。

- **在注入上下文之前過濾 `tool_result` 欄位：** 在 MCP Host 上，將工具回應投影到明確的欄位允許清單，並在將其插入模型上下文之前，省略不必要的 PII、PHI、憑證或內部中繼資料。
- **需要識別碼時，考慮使用可還原的主機端替代值：** 當跨回合或跨工具的推理需要直接識別碼（姓名、帳號 ID、電子郵件）時，依循 [NIST SP 800-188](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf) 的假名化（pseudonymization）概念，在 MCP Host 將它們替換為限定於工作階段範圍的替代值（例如 `[PERSON_1]`、`[ACCOUNT_1]`），並在本機還原這些值。不要讓任何替代值對應表出現在模型上下文、提示歷史與共用日誌中，並在工作階段結束時捨棄。
- **對下游 `tools/call` 的還原（detokenization）設置閘門：** 不要在傳給不受信任、低權限或具外送能力的 MCP 伺服器（例如抓取、搜尋或訊息工具）的引數中，自動把替代值還原為明文。需要明確的工具授權與[敏感動作的人工核准](#4-human-in-the-loop-for-sensitive-actions)。
- **考量其限制：** 替換直接識別碼並不能防止透過剩餘的準識別碼或周邊上下文進行重新識別（[NIST SP 800-188](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf)），也無法抵禦遭入侵的 MCP Host，更不能取代上游伺服器的存取控制。

## 該做與不該做

**該做**：

- 對每個 MCP 伺服器與每個工具強制執行最小權限。
- 檢查並固定所有工具描述與綱要。
- 在容器或受限環境中沙箱化本機 MCP 伺服器。
- 對敏感或破壞性的工具呼叫要求人工核准。
- 對敏感的工具呼叫套用與風險相稱的授權，並在執行時強制執行其範圍。
- 若主機公開了 MCP 工具呼叫的執行前掛鉤，就在那裡執行執行時政策檢查，並使其失敗時採取封鎖（fail closed）。
- 在 MCP 伺服器層驗證所有輸入與輸出。
- 在將 MCP 工具輸出注入 LLM 上下文之前，於主機邊界將其投影到最少必要的欄位。
- 當跨回合需要直接識別碼時，優先使用限定於工作階段的主機端替代值，使其不出現在模型上下文與日誌中，並依伺服器信任等級對下游 MCP 工具呼叫的還原設置閘門。
- 使用 `mcp-scan` 或同等工具來偵測被投毒的工具。
- 集中記錄並監控所有工具呼叫。
- 驗證 MCP 伺服器的來源並掃描相依套件。
- 驗證 Streamable HTTP 請求的 Origin 與 OAuth 存取權杖的受眾。
- 以密碼學雜湊固定工具定義，並在每次執行前驗證。

**不該做**：

- 在未向使用者顯示完整參數的情況下自動核准工具呼叫。
- 盲目信任工具描述——它們是提示注入的途徑。
- 在 MCP 伺服器之間共用 OAuth 權杖或憑證。
- 以完整的主機存取權或 `*` 權限執行 MCP 伺服器。
- 未經審查就從未驗證的公開登錄庫安裝 MCP 伺服器。
- 假設昨天核准的工具和今天的是同一個工具（rug pull）。
- 忽視跨伺服器的互動——遮蔽攻擊是真實存在的。
- 將機密存放在原始碼、明文設定檔或日誌中。
- 當欄位過濾或可還原的替代值就足以保留任務效用時，仍將未最小化的敏感 MCP 工具結果原樣跨越外部 LLM 推論邊界轉送。
- 將選用的訊息簽署視為 MCP 的核心要求。
- 接受來自未經驗證的首次接觸回應的伺服器公開金鑰（未固定的 TOFU）。
- 只驗證抓取的第一個 URL，而讓 HTTP 用戶端自行跟隨重新導向。

## 參考資料

- [MCP: Security Best Practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices)
- [MCP: Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- [MCP: Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)
