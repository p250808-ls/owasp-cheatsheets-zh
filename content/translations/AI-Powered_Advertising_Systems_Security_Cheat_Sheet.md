# AI 驅動廣告系統安全 Cheat Sheet

## 簡介

現代廣告平台在每一次廣告請求上，都會做出由 AI 驅動的財務決策。本 Cheat Sheet 是一份簡明的檢核清單，列出廣告技術（ad-tech）專屬的控制措施，避免 AI 本身成為攻擊面。它適用於所有廣告投放模式：透過 [IAB Tech Lab OpenRTB 規格](https://github.com/InteractiveAdvertisingBureau/openrtb2.x)投放的程式化廣告（programmatic）、搜尋廣告、零售媒體、CTV/OTT（Connected TV 與 Over-The-Top 串流廣告）、DOOH（Digital-Out-of-Home 數位戶外螢幕）、直接銷售、原生廣告與行動媒合（mobile mediation）。內容涵蓋即時投放路徑上的傳統機器學習（ML）與生成式 AI，包括大型語言模型（LLM）與視覺語言模型（VLM）；通用的 LLM 風險則收錄於 [OWASP LLM Top 10 (2025)](https://genai.owasp.org/llm-top-10/)。

每一節都將主要控制措施，搭配一張精簡的「威脅／證據／執行期訊號」表格，讓審查者能追溯每項威脅是如何被驗證與監控的。

## 1. 以同意作為 AI 決策的關卡

在個人資料上執行個人化、定向、排序或相似受眾（lookalike）模型，屬於 [GDPR 第 4(4) 條](https://eur-lex.europa.eu/eli/reg/2016/679/oj#art_4)所稱的剖析（profiling）。若情境式審查（contextual review）只讀取頁面內容而不使用任何使用者資料，則不在該定義之內，因此不要以剖析同意作為它的關卡。然而，一旦其輸出與使用者識別碼結合，這項豁免就會終止，因此應把「結合」而非「審查」視為同意開始適用的時點。請將識別碼的寫入與模型呼叫分開設置關卡。[ePrivacy 第 5(3) 條](https://eur-lex.europa.eu/eli/dir/2002/58/oj)把同意附加在儲存或存取行為本身，因此即使沒有執行任何模型，寫入也需要同意，而模型呼叫則是團隊通常忽略的那道關卡。

- 把同意視為一項授權檢查，而不是模型特徵。
- 對於以兒童為對象的流量，依平台可控的分類（發布者端的兒童導向旗標、成年年齡訊號、兒童帳號標籤）拒絕模型呼叫。OpenRTB 的 `regs.coppa` 依 [OpenRTB 2.6 §3.2.3](https://github.com/InteractiveAdvertisingBureau/openrtb2.x/blob/main/2.6.md#objectregs)是由傳送方自行宣告，省略時即失效開放（fail open），因此應視為提高門檻的訊號，而非界線。在無法取得平台可控分類時，應採失效關閉（fail closed），並把該流量視為以兒童為對象。法規依據包括 [COPPA](https://www.law.cornell.edu/cfr/text/16/part-312)、[California CPRA 1798.120(c)](https://cppa.ca.gov/pdf/20260101_ccpa_statute.pdf#page=8) 與 [DSA 第 28 條](https://eur-lex.europa.eu/eli/reg/2022/2065/oj#art_28)。
- 依據 [IAB Europe TCF](https://iabeurope.eu/transparency-consent-framework/)，為訓練語料庫設定同意範圍。TC 字串屬於個人資料（[CJEU C-604/22](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:62022CJ0604)）。
- 在擷取特徵的步驟中，遵守即時的選擇退出（opt-out）：[Sec-GPC](https://globalprivacycontrol.org/)、`regs.gpp`、[ATT](https://developer.apple.com/documentation/apptrackingtransparency)、[Android Ad ID 重設](https://support.google.com/googleplay/answer/3405269)。
- 在選擇退出時，使下游的具現化結果失效（區隔、相似受眾分數、LLM 服務堆疊使用的鍵值（KV）快取、adapter 暖池）。
- 測試是否能從一般輸入推論出特殊類別資料（[GDPR 第 9 條](https://eur-lex.europa.eu/eli/reg/2016/679/oj#art_9)、[DSA 第 26(3) 條](https://eur-lex.europa.eu/eli/reg/2022/2065/oj#art_26)）。
- 讓就業、住房與信貸廣告走更嚴格的路徑。定向就業廣告依 [EU AI Act 第 6 條](https://eur-lex.europa.eu/eli/reg/2024/1689/oj#art_6)加上[附件 III](https://eur-lex.europa.eu/eli/reg/2024/1689/oj#anx_III) 第 4(a) 點被列為高風險。住房廣告的定向受美國[公平住房法（Fair Housing Act）](https://www.hud.gov/program_offices/fair_housing_equal_opp/fair_housing_act_overview)與 [United States v. Meta Platforms 2022 和解協議](https://www.justice.gov/archives/opa/pr/justice-department-secures-groundbreaking-settlement-agreement-meta-platforms-formerly-known)規範，該協議終止了用於住房廣告相似受眾定向的 Special Ad Audience 工具。信貸廣告的定向受美國[平等信貸機會法（ECOA）](https://www.consumerfinance.gov/rules-policy/regulations/1002/)規範。附件 III 第 5(b) 點涵蓋的是信用評分，而非廣告定向。

| 威脅 | 證據 | 執行期訊號 |
|---|---|---|
| 模型對未同意的使用者執行 | 整合測試：未同意的請求不會產生模型呼叫 | 依同意狀態劃分的模型呼叫率 |
| 未同意的資料列進入訓練語料庫 | 資料列層級的稽核抽樣帶有同意原因代碼 | 依同意原因代碼劃分的訓練納入率 |
| 從一般輸入推論出特殊類別資料 | 每次更新時進行差別影響（disparate-impact）稽核 | 各分類器輸出分布對比受保護類別 |
| 已撤回同意但模型仍執行 | 撤回後重放（withdraw-and-replay）的回歸測試 | 選擇退出快取的未命中／命中率；過期快取警示 |

## 2. 保護語料庫（訓練與檢索）

訓練資料與檢索增強生成（Retrieval-Augmented Generation，RAG）索引，是由具敵意的參與者以線速（line rate）寫入的。管線控制措施請參閱 [RAG 安全 Cheat Sheet](RAG_Security_Cheat_Sheet.md)。

- 以離線金鑰，使用包裝在 [DSSE envelope](https://github.com/secure-systems-lab/dsse) 中的 [in-toto 證明框架](https://github.com/in-toto/attestation)，為資料集清單與 RAG 區塊簽署；這與 [sigstore model-transparency](https://github.com/sigstore/model-transparency) 用於模型成品的 envelope 形式相同。
- 為每一筆訓練資料列與每個 RAG 區塊加上參與者來源（participant-provenance）標籤，使範圍限定的回滾（「排除時段 Y 內來自合作夥伴 X 的所有資料列」）無需重新計算雜湊即可回答。
- 為每個受限類別（酒類、賭博、健康宣稱、政治、金融服務、未成年人）固定一組標準政策區塊，作為檢索完整性檢查，而非界線。屬於這些類別的每次檢索查詢，都必須回傳 n 個固定錨點區塊中至少 k 個（例如 n=5 中的 k=3：夠小，能容忍索引變動；夠大，使攻擊者必須取代多數錨點才能成功）。用來選擇要求哪一組錨點的類別分類，本身就是由攻擊者可控的文字所做出，因此若攻擊者在上游操縱分類，就能完全略過該檢查。當查詢回傳的錨點少於要求時，應改走非 LLM 的規則基準線，而不是採用 LLM 的判定，並把該基準線視為真正的最後一道防線。
- 優先採用 MMR（Maximal Marginal Relevance）等多樣性取樣檢索，而不是只用相似度 top-k。這是縱深防禦，而非界線。[Hu et al. 2024, arXiv:2402.07179](https://arxiv.org/abs/2402.07179) 並未針對對抗性前綴評估 MMR，而他們發現前綴會覆寫「忽略不相關上下文」的指示，這意味著不能單靠檢索層的防禦。請與上述固定錨點檢查及非 LLM 規則基準線結合使用。
- 在訓練前，依據觀察到的判定延遲與合作夥伴對帳條款，將結果事件隔離一段有文件記載的裁決期間。[MRC Invalid Traffic Detection and Filtration Standards 第 1.1.2 與 4.5 節](https://mediaratingcouncil.org/sites/default/files/Standards/IVT%20Addendum%20Update%20062520.pdf)處理的是延遲偵測與回溯修正；它們並未規定通用的訓練納入延遲時間。請對後續的判定進行對帳，並移除被標記為 SIVT（Sophisticated Invalid Traffic，複雜無效流量）的資料列，即使其事件簽章在觸發當下是有效的。
- 對每個更新後的模型進行觸發器掃描，作為縱深防禦，而非界線。[NIST AI 100-2e2025 §2.3.3](https://csrc.nist.gov/pubs/ai/100/2/e2025/final) 記載，頻譜簽章（spectral signatures）與啟動叢集（activation clustering）對乾淨標籤（clean-label）後門無效，而語意或功能性觸發器，對假設固定模式的觸發器重建與模型檢查方法構成挑戰。[Hubinger et al. 2024, arXiv:2401.05566](https://arxiv.org/abs/2401.05566) 顯示安全訓練無法移除它們。來源證明（簽署的權重、已知的訓練資料、可重現的建置）能限定誰可以發布模型並讓回滾範圍明確，但無法驗證實際訓練了什麼，因為獲授權的供應商可以簽署含後門的成品，而每一次簽章檢查仍會通過。請以根據你自己政策分類架構建立的保留觸發器語料庫，作為升級（promotion）的關卡，並以分階段推出，以及在乾淨保留集上對每個供應商進行 champion/challenger 比較，來壓低爆炸半徑。
- 拒絕載入任何未簽署的微調 adapter。將 adapter 簽章綁定到 [CycloneDX ML-BOM](https://cyclonedx.org/capabilities/mlbom/) 條目。
- 在分類器或檢索建立索引之前，先正規化參與者提供的文字（Unicode NFC、移除零寬字元、移除雙向控制字元）。

| 威脅 | 證據 | 執行期訊號 |
|---|---|---|
| 具敵意的參與者對語料庫或 RAG 下毒 | 對審查用 LLM 進行紅隊測試：未簽署的反轉區塊 | 每次檢索的區塊簽章判定；缺少錨點警示 |
| 微調觸發器後門在安全訓練後仍持續存在 | 升級時觸發器語料庫的阻擋回歸測試 | 每個 adapter 升級關卡的阻擋率 |
| 透過植入的近鄰區塊淹沒嵌入叢集 | 植入區塊的紅隊測試；斷言 MMR 能還原錨點 | 每個叢集的 top-k 缺少錨點率 |
| 未裁決的複雜無效流量（SIVT）事件進入訓練 | 對後來被 SIVT 推翻的信標進行「納入後推翻」回歸測試 | 各模式的納入延遲對比裁決延遲 |

## 3. 保護推論與提示詞邊界

一般的輸入邊界控制措施，請參閱 [LLM 提示詞注入防護 Cheat Sheet](LLM_Prompt_Injection_Prevention_Cheat_Sheet.md)。

每一個對付費合作夥伴開放的評分介面，都是可被查詢的神諭（oracle）（[Tramèr et al. 2016](https://arxiv.org/abs/1609.02943)）。

- 在合作夥伴可見的輸出上，回傳等級標籤而非原始分數。這是提高萃取成本，而非防止萃取。[Tramèr et al. 2016](https://arxiv.org/abs/1609.02943) 第 6 節僅憑標籤，就萃取出在超過 99% 輸入上與目標一致的模型，所需查詢量最多增加 100 倍，因此查詢預算才是控制手段。協定要求的金額欄位（OpenRTB `seatbid.bid.price`、搜尋廣告排名、零售贊助排名）必須保持精確；請以查詢預算與探測偵測來保護這些欄位。
- 以技術手段落實合約中的查詢預算。對於超出領域的特徵值，應拒絕而非強制轉換。
- 限制每次呼叫的推論成本，並以每分鐘美元數編列預算（[OWASP LLM10:2025 Unbounded Consumption](https://genai.owasp.org/llmrisk/llm102025-unbounded-consumption/)）。
- 對每一個攻擊者可控的文字輸入（發布者 HTML、登陸頁面、委託簡報欄位），採用雙 LLM 結構化交接。被隔離的 LLM 輸出固定的 JSON 結構描述；具特權的 LLM 只讀取該結構描述。這是 [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)（[MITRE ATLAS AML.T0051](https://atlas.mitre.org/techniques/AML.T0051)，間接變體為 `AML.T0051.001`）在廣告技術領域的專屬重新部署。
- 對每一個會改變變現結果的布林判定，與非 LLM 的規則基準線交叉比對。
- 對提交的圖片執行兩個以不同方式訓練的 VLM 組成的集成（ensemble），作為縱深防禦，而非界線。[Qi et al. 2023](https://arxiv.org/abs/2306.13213) 表 3 顯示單一圖片可跨模型遷移，使 Perspective-API 毒性比各目標未受攻擊的基準線提高 9 到 23 個百分點。最大的增幅出現在共用同一個 LLM 骨幹及其對齊（alignment）的模型之間，因此應改變骨幹而不只是權重，並預期兩個成員在某些錯誤判定上會一致。請將意見分歧與高風險標籤（未成年人、名人肖像、商標）送交人工審查。以規則為基礎的創意政策分類器（允許清單、禁用詞清單、結構檢查）是自動化的底線；對於自動化路徑無法解決的案例，人工審查才是界線。
- 使用語音複製與 AI 內容偵測器來決定音訊審查的優先順序，而不是用來證實提交內容是真實或經授權的。[NIST AI 100-4 第 3.2.2.3 與 4.2 節](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-4.pdf)說明了其在不同生成器、語言與雜訊音訊上的限制。請在具代表性的提交內容（包括不熟悉的生成器）上衡量誤報與漏報。請獨立於偵測器結果之外，驗證語音使用的授權，並對含糊或高風險的提交內容保留給人工審查；偵測器的否定結果，並不代表已取得使用該語音的許可。
- 裝置端 LLM（[Chrome Prompt API](https://developer.chrome.com/docs/ai/prompt-api)）僅能觸及頂層視窗及其同源 iframe。跨來源的廣告 iframe 只有在頁面以 `allow="language-model"` 委派時才能存取，因此切勿把該 token 加到廣告版位上。每一個模型輸出在 DOM 邊界上都不受信任；[CSP](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html) 不會被繼承到跨來源的廣告 iframe 中。
- 依租戶 ID 隔離每一個快取：KV 快取（分頁注意力（paged-attention）服務堆疊）、RAG 索引命名空間、計畫快取、adapter 池（[OWASP LLM02:2025](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)）。系統提示詞的保密並不是界線（[LLM07:2025](https://genai.owasp.org/llmrisk/llm072025-system-prompt-leakage/)）；請在以 LLM 結構化輸出為依據的確定性後處理器中，強制執行門檻。

| 威脅 | 證據 | 執行期訊號 |
|---|---|---|
| 付費合作夥伴進行模型萃取 | 對影子模型（shadow model）進行萃取紅隊測試 | 每個合作夥伴的查詢量對比合約速率；分數與結果的背離 |
| 在發布者 HTML、廣告主登陸頁面或簡報欄位的提示詞注入 | 含隱藏的品牌安全引導酬載的紅隊頁面語料庫 | 每個發布者的隔離結果對比基準線不一致率 |
| 對抗性補丁（adversarial patch）翻轉 VLM 的政策判定 | 在保留語料庫上的對抗性補丁紅隊測試 | 每個審查者版本的不一致率 |
| 跨租戶快取洩漏（KV、RAG、計畫、adapter） | 對已部署後端進行跨租戶探測紅隊測試 | 跨租戶快取命中警報；針對模型輸出的識別碼資料外洩防護（DLP）警示 |
| 對付費情境式 LLM 的錢包拒絕服務（denial-of-wallet） | 海綿輸入（sponge-input）紅隊測試 | 每個合作夥伴的 `cost_per_bid` SLO；P99 延遲離群值 |

## 4. 保護結果事件與代理式（Agentic）動作

每一個結果回呼（outcome callback），都是同一個封包中的金錢與訓練標籤。

- 以廣告技術專屬的欄位集合為每個回呼簽署：`key_id`、`event_type`、事件 ID、`timestamp`、金額、接收端點。`event_type` 必須包含在簽署集合內，因為同一個 `impression_id` 會在不同事件類型間重複使用。
- 對加上長度前綴的序列化內容使用 HMAC-SHA256，或使用 [RFC 9421 HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)，並由接收方強制要求最低限度的涵蓋元件（第 3.2.1 節、第 7.2.1 節）。
- 要涵蓋請求本文，而不只是具名欄位。RFC 9421 本身並不簽署訊息內容（[第 7.2.8 節](https://www.rfc-editor.org/rfc/rfc9421.html#section-7.2.8)），因此 `currency`、`quantity` 與標籤欄位在簽章仍通過驗證的情況下仍可被竄改。請要求把 [RFC 9530](https://www.rfc-editor.org/rfc/rfc9530.html) 的 `Content-Digest` 作為涵蓋元件，並針對收到的位元組重新驗證該摘要，因為單單驗證簽章仍會允許內容被替換。涵蓋集合之外的任何欄位，都不得影響金額或訓練標籤。
- 依事件 ID 去重，絕不要依 `(event_id, timestamp)` 去重。去重紀錄至少要保留整個簽章接受期間（包括時鐘偏差），以及與合作夥伴約定的任何更長的重試期間。這些期間應依據回呼傳遞合約與實測延遲設定，而不是固定的 24 小時預設值。拒絕已過期的回呼；[RFC 9421 第 7.2.2 節](https://www.rfc-editor.org/rfc/rfc9421.html#section-7.2.2)說明了為何單靠簽章無法防止重放。
- 在任何酬載欄位影響控制流程決策之前，先驗證 HMAC。
- 將財務結算與訓練標籤的具現化分開。
- 使用具型別的主體別名（Subject Alternative Name，SAN）條目或主體公開金鑰資訊（Subject Public Key Info，SPKI）雜湊，把憑證身分固定到特定的 `partner_id`，而不只是信任某個簽發者。取代了 RFC 6125 的 [RFC 9525](https://www.rfc-editor.org/rfc/rfc9525.html) 規定不得（MUST NOT）使用 Common Name RDN 來識別服務，並把此禁止延伸到 subjectName 中的其他 RDN。通用的 JWT 強化措施請參閱 [OWASP JSON Web Token Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_Cheat_Sheet.html)。
- 驗證事件就是資料事件：輪替憑證、把暴露期間內的資料列標記為可疑、使每個合作夥伴的權重失效、使模型成品失效。
- 依風險為每個代理式工具分級。HITL（human-in-the-loop，人在迴路中）核准要綁定一個六元組：行為者、工具、目標、正規化參數、時間戳記、到期時間（[OWASP LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)）。通用的代理式模式請見 [OWASP AI Agent Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)。
- 緊急停止（kill-switch）後備方案：一個預先部署、保持暖機的規則式出價器。只要在控制平面翻轉一次切換，就能在代理被隔離的同時，把廣告活動的流量導向它。
- 把獎勵事件隔離到詐欺裁決延遲之後；並限制每個 epoch 的最大策略變動幅度。

| 威脅 | 證據 | 執行期訊號 |
|---|---|---|
| 偽造的結果事件 = 付款詐欺且同時污染標籤 | CI 負面測試：偽造、過期、跨端點的回呼會被拒絕 | 每個合作夥伴的被拒回呼率 |
| 以新時間戳記重新簽署 `impression_id` 以過度計功 | 對同一個 `impression_id` 的重新簽署回歸測試 | 每個合作夥伴的去重命中率 |
| 被注入的代理耗盡預算（[OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)） | 針對預算工具的紅隊注入測試 | 每個租戶的工具呼叫率 SLO；缺少核准的警報 |
| 合作夥伴憑證遭入侵，悄悄污染資料列 | 輪替演練；確認三項資料端動作都有觸發 | 輪替後以合作夥伴為範圍的模型漂移監控 |

## 5. 保護 AI 供應鏈與生成式來源證明

模型生命週期的控制措施，請參閱 [Secure AI Model Ops Cheat Sheet](Secure_AI_Model_Ops_Cheat_Sheet.md)。

模型成品、特徵儲存庫、RAG 索引與生成式端點，可透過完全不經過廣告投放介面的路徑到達。

- 以 [OpenSSF Model Signing](https://openssf.org/projects/model-signing/) 為每個模型成品簽署。簽章失敗時阻擋部署。對於來自外部的分類器，請將簽署與觸發器掃描的行為關卡搭配使用。
- 把 [CycloneDX ML-BOM](https://cyclonedx.org/capabilities/mlbom/) 條目綁定到第 2 節的參與者來源標籤。ML-BOM 是範圍限定回滾查詢的主鍵。
- 以用途限定特徵儲存庫的命名空間。依正式環境機密的輪替頻率，輪替具現化寫入的憑證。
- 依各模式驗證參與者來源：[ads.txt](https://iabtechlab.com/ads-txt/) 與 OpenRTB [SupplyChain object](https://github.com/InteractiveAdvertisingBureau/openrtb/blob/main/supplychainobject.md)（程式化廣告）；商品目錄上傳的賣家 ID 授權（零售）；廣告主網域所有權（搜尋）；[ads.cert 2.0](https://iabtechlab.com/ads-cert/)，或透過 [Google Play Integrity](https://developer.android.com/google/play/integrity) 或 [Apple App Attest](https://developer.apple.com/documentation/devicecheck/dcappattestservice) 進行裝置證明（CTV）。
- 在影片程式化與 CTV 中，一律拒絕 VPAID 創意素材。VPAID（Video Player-Ad Interface Definition）是 [VAST](https://iabtechlab.com/standards/vast/) 的擴充，讓影片廣告能攜帶自己的 JavaScript 在播放器內執行。它在 VAST 4.1 中被棄用，並於 VAST 4.2 由 [SIMID](https://iabtechlab.com/simid/)（Secure Interactive Media Interface Definition）取代。對 VPAID 進行沙箱隔離並不可行。
- 開發生成式端點並以自己的名義投入使用的平台，依 [EU AI Act 第 3(3) 條](https://eur-lex.europa.eu/eli/reg/2024/1689/oj#art_3)屬於*提供者*（provider），並負有[第 50(2) 條](https://eur-lex.europa.eu/eli/reg/2024/1689/oj#art_50)的機器可讀標示義務。若該系統執行的是標準編輯的輔助功能，或並未實質改變輸入資料或其語意，則該義務不適用。廣告主在自己的授權下使用該端點，依第 3(4) 條屬於*部署者*（deployer），只要創意素材構成[第 3(60) 條](https://eur-lex.europa.eu/eli/reg/2024/1689/oj#art_3)所稱的深度偽造（deep fake），即負有第 50(4) 條的揭露義務。
- 在出口處，針對生成器輸出的位元組，以硬綁定（hard binding）發出 [C2PA 2.4](https://spec.c2pa.org/specifications/specifications/2.4/specs/C2PA_Specification.html#_hard_bindings) 清單。對每個轉譯版本重新簽署（圖片縮放、影片 Adaptive-Bit-Rate（ABR）階梯的每一階、音訊 Server-Side Ad-Insertion（SSAI）拼接）。不要依賴軟綁定。
- 在生成器接受宣稱涉及真人的簡報之前，要求已存檔有肖像或語音使用的授權文件。
- 事件期間，從控制平面凍結生成模型的版本。

| 威脅 | 證據 | 執行期訊號 |
|---|---|---|
| 模型成品遭竄改 | CI 簽章測試；每個模型版本的觸發器掃描報告 | 部署時簽章驗證失敗的警示 |
| 未經授權的供應鏈來源（偽冒賣家、操弄賣家、未擁有的網域） | 每個模式的每日來源對帳報告 | 每個參與者的驗證失敗率；超過門檻時自動隔離 |
| 過時或不安全的創意格式（VPAID JavaScript） | 擷取測試：VPAID 標籤被拒絕；同形異義字（homoglyph）模糊測試套件 | VPAID 拒絕儀表板；SIMID 採用率指標 |
| 生成時缺少[第 50(2) 條](https://eur-lex.europa.eu/eli/reg/2024/1689/oj#art_50)的提供者標示 | 回歸測試：每次生成器輸出都產生已簽署的清單 | 每個資產的生成器出口清單簽署指標 |
| 以合法廣告主資產組合出深度偽造（第 3(60) 條） | 對未經授權的重組簡報進行紅隊測試 | 簡報因缺少肖像授權而被拒的計數器 |

## 參考資料

- [NIST AI 100-2e2025: Adversarial Machine Learning — A Taxonomy and Terminology of Attacks and Mitigations](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-2e2025.pdf)
- [RFC 9421: HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [C2PA 2.4 Technical Specification: Hard Bindings](https://spec.c2pa.org/specifications/specifications/2.4/specs/C2PA_Specification.html#_hard_bindings)
- [Shokri et al.: Membership Inference Attacks Against Machine Learning Models](https://arxiv.org/abs/1610.05820)
