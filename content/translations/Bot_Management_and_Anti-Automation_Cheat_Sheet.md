# Bot Management and Anti-Automation Cheat Sheet

## 簡介

現代網頁應用程式持續面對大量自動化流量，這些流量不是分散式阻斷服務（DDoS）事件，卻同樣具有濫用性：撞庫攻擊（credential stuffing）、內容爬取、庫存囤積（黃牛）、假帳號建立、禮物卡枚舉、盜刷測試（card testing）、假評論、點擊詐欺，以及被扭曲的分析數據。OWASP **Automated Threats to Web Applications** 專案（OAT-001 至 OAT-021）彙整了這些模式。

本 Cheat Sheet 提供的防禦指引，超越 [Credential Stuffing Prevention Cheat Sheet](Credential_Stuffing_Prevention_Cheat_Sheet.md)，涵蓋各種自動化濫用。內容著重於架構、訊號、回應策略，以及 CAPTCHA 的替代方案。

目標**不是封鎖所有機器人**（搜尋引擎爬蟲、監控代理程式與無障礙工具都是合法的），而是提高濫用型自動化的成本，同時不影響合法的使用者與機器人。

## 常見威脅與風險

- **OAT-008 Credential Stuffing（撞庫攻擊）** — 重播外洩的使用者名稱／密碼組合。
- **OAT-011 Scraping（爬取）** — 大規模擷取內容、價格或個人識別資訊（PII）。
- **OAT-005 Scalping / Inventory Hoarding（黃牛／庫存囤積）** — 購買限量商品以轉售。
- **OAT-019 Account Creation（帳號建立）** — 在註冊端點建立假帳號。
- **OAT-012 Cashing Out（套現）** — 利用被盜的帳號提取價值。
- **OAT-001 Carding（盜刷）** — 透過低額購買測試被盜的信用卡號。
- **OAT-003 Ad Fraud（廣告詐欺）** — 假點擊與假曝光。
- **OAT-002 Token Cracking（權杖破解）** — 暴力破解禮物卡、禮券、優惠券。
- **OAT-015 Denial of Inventory（庫存阻斷）** — 將商品加入購物車以耗盡庫存。
- **OAT-014 Vulnerability Scanning（漏洞掃描）** — 自動化探測弱點。
- **扭曲的業務指標** — 機器人污染 A/B 測試、推薦與詐欺模型。
- **隱私侵害** — 為了防禦機器人而過度蒐集指紋資料。

## 先做威脅建模，再加控制措施

在加入工具之前，先找出哪些 OAT 類別適用於你的應用程式，以及哪些端點有風險。登入表單、搜尋頁、結帳頁與公開 API，各自有截然不同的威脅輪廓與防禦方式。

| 端點類型 | 主要 OAT 風險 | 建議的第一項控制措施 |
|---|---|---|
| 登入 | OAT-008 Credential Stuffing | 速率限制 + 外洩密碼檢查 + MFA |
| 註冊 | OAT-019 Account Creation | 電子郵件／電話驗證 + 速度（velocity）限制 |
| 搜尋／目錄 | OAT-011 Scraping | 依身分速率限制 + 行為訊號 |
| 結帳／購物車 | OAT-005 Scalping、OAT-001 Carding | 排隊 + 購買限制 + 3D Secure |
| 公開 API | OAT-011、OAT-014 | API 金鑰 + 每把金鑰的配額 + 簽章請求 |
| 留言／評論 | OAT-020 Account Aggregation、垃圾訊息 | 信譽 + 延遲發布 |

## 分層防禦架構

單一控制措施是脆弱的。請在三個層級結合控制措施：

1. **邊緣層** — CDN、WAF 或反機器人服務：IP 信譽、ASN 過濾、TLS 指紋（JA3/JA4）、HTTP/2 指紋、基本的速率限制。
2. **應用層** — 感知工作階段的速率限制、綁定身分的配額、行為訊號、蜜罐（honeypot）、CAPTCHA 挑戰。
3. **後端／業務層** — 對交易的異常偵測、帳號速度規則、詐欺評分、非同步審查佇列。

在某一層看起來像人類的請求（良好的 IP、有效的 CAPTCHA），仍可能在另一層失敗（30 秒內以不同的卡片結帳 10 次）。

## 速率限制與配額

速率限制是最基礎的控制措施。請以多個鍵來套用，而不只是 IP。

- **依 IP** — 粗略，會被住宅代理網路擊敗，但作為底線仍有用。
- **依工作階段／cookie** — 會被清除 cookie 擊敗，對不成熟的機器人有用。
- **依已驗證的身分** — 最可靠；在登入後套用。
- **依端點** — 登入端點應比首頁有更嚴格的限制。
- **依 ASN 或地理位置** — 當來自資料中心 ASN 的流量出乎預期時很有用。

使用權杖桶（token-bucket）或滑動視窗（sliding-window）演算法。避免固定視窗計數器：它們會在邊界時間點允許突發流量。

正確的登入端點速率限制會套用**兩個獨立的桶**，請求必須兩者都低於門檻才能通過：

- **每個使用者名稱的桶** — 不論來源 IP，限制針對單一帳號的嘗試次數。保護被鎖定的目標帳號免受分散式攻擊。
- **每個 IP（或每個 IP+ASN）的桶** — 限制來自單一來源、針對任何帳號的嘗試量。防禦每個帳號只嘗試一個密碼的撞庫掃描。

一個常見的錯誤是使用單一個以 IP 與使用者名稱的*組合*為鍵的桶（例如 `login:<ip>:<user>`）。這會為每一組配對建立一個桶，意味著單一 IP 在任何限制觸發之前，可以對無限多個使用者名稱各自嘗試到門檻次數 — 這正是你想要阻止的撞庫模式。請務必分開檢查這兩個桶。

當觸發限制時，回傳通用的 `429 Too Many Requests`。避免使用精確到足以據以安排重試的 `Retry-After` 值。不要包含診斷細節（哪個桶觸發、剩餘嘗試次數）— 這類資訊只對調校工具的攻擊者有用。

## 裝置與網路指紋（兼顧隱私）

指紋有助於偵測輪換 IP、卻重複使用用戶端環境的機器人。請優先使用**被動、網路層級**的訊號；只有在必要時才採用用戶端指紋。

網路訊號（不需要用戶端配合）：

- **JA3 / JA4** — TLS ClientHello 指紋。無頭（headless）工具常產生不尋常的 JA3 值。
- **HTTP/2 指紋（Akamai）** — 影格順序、設定、優先順序。
- **Client Hints（`Sec-CH-UA-*`）** — 自行宣告，但可與 TLS 指紋對照驗證。

瀏覽器端訊號（最後手段，在需要時取得同意）：

- WebGL 算繪器字串、canvas 雜湊、字型清單、音訊情境 — 強大但具侵入性。
- 頁面層級的行為遙測（滑鼠路徑、捲動、焦點）— 僅在敏感流程中蒐集。

**隱私指引：**

- 在你的隱私聲明中記載指紋技術；某些司法管轄區（歐盟／英國 ePrivacy、CCPA）要求揭露或提供退出選項。
- 在儲存之前先對任何指紋進行雜湊或截斷；不要保留可能重新識別身分的原始值。
- 為反機器人訊號設定較短的保留期限（數小時到數天）— 長到足以偵測，短到足以限制監控風險。
- 避免對已驗證、低風險的流量採用指紋（已登入的使用者讀取自己的個人資料，不需要再次被取指紋）。

**指紋的限制：**

指紋是風險訊號，而不是識別碼。請與其他訊號結合，不要只因指紋符合或不符合就封鎖（參見[回應策略：不要總是封鎖](#response-strategy-dont-always-block)）。

- **偽造：** 用戶端控制了建構指紋的大部分屬性，因此機器人可以模仿合法的瀏覽器。
- **碰撞：** 不同的裝置可能產生相同的指紋，因此符合並不證明請求來自同一台裝置。
- **漂移：** 瀏覽器更新、作業系統或硬體變更，以及隱私設定，都會隨時間改變指紋。請容許部分符合，並依上述保留指引讓儲存的指紋過期。

關於登入風險評分，請參閱 [Adaptive or Risk Based Authentication](Authentication_Cheat_Sheet.md#adaptive-or-risk-based-authentication)。

## CAPTCHA 及其現代替代方案

可見的 CAPTCHA（圖片格子、扭曲文字）對無障礙不友善、可被機器學習解開，並被外包給人力解題農場，每次解題僅需不到一分錢。應將它們視為**最後手段的升級步驟**，而不是主要的防禦。

請優先採用下列替代方案，或將它們分層使用：

- **密碼學證明權杖（attestation token）** — [Privacy Pass](https://www.rfc-editor.org/rfc/rfc9576.html#section-3.5.1) 讓來源伺服器能驗證用戶端已滿足簽發者的證明政策，例如 CAPTCHA、裝置檢查或帳號驗證。請選擇政策符合你使用情境的受信任簽發者；有效的權杖並不是請求者為人類的通用證明。[隱私保證](https://www.rfc-editor.org/rfc/rfc9576.html#section-3.3)取決於部署方式及其信任假設。
- **受管理的挑戰** — Cloudflare Turnstile 回傳的是驗證結果，而不是風險分數。請[以 Siteverify 在伺服器端驗證每個權杖](https://developers.cloudflare.com/turnstile/get-started/server-side-validation/)，要求 `success: true`，並檢查預期的主機名稱與設定的動作。權杖在五分鐘後過期，且只能使用一次。
- **隱形風險評分** — reCAPTCHA v3 與 hCaptcha Enterprise 回傳分數，供應用程式定義的門檻使用。
- **工作量證明（PoW）** — 在處理選定的高成本請求之前，要求進行運算。這可以提高自動化的成本，但並不能證明用戶端是人類。請對所支援的用戶端進行基準測試：[過於困難的謎題](https://www.rfc-editor.org/rfc/rfc8019.html#section-10)本身就可能讓合法使用者無法使用服務。
- **WebAuthn / Passkeys** — 對於高價值的流程，持有已註冊的驗證器，是比任何 CAPTCHA 都更強得多的反機器人訊號。

請使用持續維護的挑戰實作，而不是獨立的雜湊檢查。將挑戰、難度與到期時間保持在伺服器控制之下；拒絕未知、已過期或已用過的挑戰，並防止並行重複使用。將接受的工作綁定到預期的政策。[Anubis 挑戰生命週期](https://github.com/TecharoHQ/anubis/blob/d60d8a833e4d7f8dd5b4468a7ed5940d202ca176/lib/anubis.go#L637-L719)說明了雜湊本身之外的驗證與重複使用檢查。通過挑戰之後，仍要保留速率限制。

## 蜜罐與焦油坑

低成本、有效，且對合法使用者零影響。

- **隱藏的表單欄位** — 一個 `<input type="text" name="website" />`，以 `display:none` 設定樣式，並標示為「請留白」。機器人會填寫它；人類不會。拒絕這種提交。
- **Robots.txt 陷阱** — 在 `robots.txt` 中禁止一個誘餌路徑；將任何前往該路徑的流量視為惡意（守規矩的爬蟲會遵守該指令；濫用者則不會）。
- **焦油坑（Tarpitting）** — 對於偵測到的機器人，不要回傳 `403`。逐步放慢回應（例如 `setTimeout(send, 5000 + jitter)`）。機器人的吞吐量會崩潰，卻不會洩漏已被偵測到的訊息。
- **金絲雀內容（Canary content）** — 在列表頁面中嵌入獨特、帶有浮水印的記錄。如果它們出現在其他地方，你就有爬取行為的證據以及爬蟲的指紋。

```html
<!-- Honeypot field. Real users never see or fill this. -->
<div aria-hidden="true" style="position:absolute;left:-10000px;top:auto;width:1px;height:1px;overflow:hidden;">
  <label for="company_url">Leave this field empty</label>
  <input type="text" id="company_url" name="company_url" tabindex="-1" autocomplete="off" />
</div>
```

伺服器端：如果 `company_url` 不是空的，則默默丟棄該請求，或將其導向焦油坑。

## 防禦特定流程

### 帳號建立（OAT-019）

- 在帳號可用**之前**先驗證電子郵件；不要只是寄出確認信，而要把功能設在驗證之後才開放。
- 對照拋棄式網域清單檢查電子郵件（每週更新）。
- 對於電話驗證，檢查電信業者類型 — VoIP 號碼數量眾多且便宜。
- 套用依 IP、依 ASN、依裝置指紋的註冊速度限制（例如每小時 3 次）。
- 若電子郵件的本地部分熵值很高，且網域是近期才建立的，則拒絕註冊。

### 登入（OAT-008）

- 以獨立的時間視窗，同時套用依使用者名稱**以及**依 IP 的限制。
- 對照外洩語料庫（例如 HaveIBeenPwned k-Anonymity API）檢查提交的密碼 — 不要封鎖，但要求升級驗證。
- 在出現可疑模式時，即使是低風險的使用者也要求 MFA。實作指引請參閱 [Authentication](Authentication_Cheat_Sheet.md) 與 [Multifactor Authentication](Multifactor_Authentication_Cheat_Sheet.md) Cheat Sheet。
- 完整指引請參閱 [Credential Stuffing Prevention Cheat Sheet](Credential_Stuffing_Prevention_Cheat_Sheet.md)。

### 庫存／黃牛（OAT-005、OAT-015）

- 對於限量發售，使用**等候室／虛擬佇列** — 隨機放行，權杖綁定工作階段與身分。
- 在伺服器端強制執行**每個帳號的購買限制**，包括身分代理指標（相同的付款方式、相同的收貨地址、相同的裝置）。
- **保留時間** — 購物車中的庫存必須在 N 秒內付款，否則釋出；防止佔位囤車。
- 在下單時以正規化的雜湊進行**地址與付款去重**（街道 + 郵遞區號、BIN + 末四碼 + 持卡人雜湊）。

### 公開 API

- 使用會輪替密鑰的 API 金鑰，**不要**使用提交到用戶端程式碼中的靜態 bearer 權杖。
- 在 `X-RateLimit-*` 標頭中公告每把金鑰的配額，讓守規矩的用戶端自我節流。
- 請求簽章（例如對方法 + 路徑 + 時間戳記 + 本文做 HMAC），以防止重播並要求一個穩定的密鑰。
- 明確地為 API 分層：公開目錄端點可以提供快取、稍有延遲的資料；合作夥伴 API 則以已驗證的金鑰提供即時資料。

## 回應策略：不要總是封鎖

硬性封鎖會讓攻擊者知道什麼方法有效。分級的回應更持久。

| 信心程度 | 回應 |
|---|---|
| 低（可疑） | 記錄；正常提供服務；標記該工作階段 |
| 中 | 升級：CAPTCHA、MFA 或 PoW 挑戰 |
| 高 | 焦油坑（放慢回應）、提供過時或隨機化的資料 |
| 非常高 | 軟性封鎖特定動作（例如停用結帳，但允許瀏覽） |
| 確認濫用 | 帳號保留 + 人工審查；不要刪除，以便進行鑑識 |

特別針對爬蟲，回傳**看似合理但略有錯誤的資料**（價格 ±1%、假的庫存數量）會污染資料集，對爬取的商業理由而言，通常比 403 更具破壞性。

## 日誌記錄與監控

機器人事件有時幾乎和即時偵測一樣常是事後才發現。請記錄足夠的內容以供調查。

對於每個前往敏感端點的請求，請擷取：

- 時間戳記、請求 ID、路由、狀態碼。
- 用戶端 IP、ASN、國家。
- TLS 指紋（JA3/JA4）與 HTTP/2 指紋。
- User-Agent（原始值，加上解析後的家族／版本）。
- 已驗證的身分（或工作階段 ID 的雜湊）。
- 決策與訊號（例如 `bot_score=0.87`、`rule=login_velocity`）。

遮蔽日誌中的憑證與個人識別資訊（參閱 [Logging Cheat Sheet](Logging_Cheat_Sheet.md)）。

建立以下儀表板：各端點每秒請求數、4xx/5xx 比率、各路由失敗率、註冊到購買的漏斗、登入成功率。這些指標的突然變化（超過 3 個標準差）都是機器人訊號。

**注意：** 在將工作階段 ID 用於日誌關聯之前，應先由[應用程式的工作階段管理機制進行驗證](Session_Management_Cheat_Sheet.md#manage-session-id-as-any-other-user-input)。對於缺漏、空白或無效的工作階段 ID，請將 `None` 傳給 `log_decision`，使 `session` 欄位被記錄為 `null`。

```python
# Minimal structured log record for an anti-bot decision.
import json, hashlib, time

def log_decision(req, score, decision, rule, validated_sid=None):
    sid = validated_sid
    record = {
        "ts": int(time.time() * 1000),
        "route": req.path,
        "ip": req.remote_addr,
        "asn": req.headers.get("X-ASN"),  # set by your edge
        "ja4": req.headers.get("X-TLS-JA4"),
        "ua": req.headers.get("User-Agent"),
        "session": (
            hashlib.sha256(sid.encode()).hexdigest()[:16]
            if sid else None
        ),
        "score": score,
        "decision": decision,   # allow | challenge | tarpit | block
        "rule": rule,
    }
    print(json.dumps(record))
```

## 隱私與合規

反機器人防禦會蒐集資料。請將它們視為任何其他資料處理活動。

- 記載適用的合法依據與所蒐集的資料類別。評估對於裝置儲存與存取（包括指紋）的任何同意要求或豁免；[UK ICO 指引](https://ico.org.uk/about-the-ico/media-centre/news-and-blogs/2025/09/fact-vs-fiction-ico-debunks-myths-on-storage-and-access-technologies/)說明，在需要同意時，正當利益（legitimate interests）不能取代同意。
- 套用**資料最小化**：只蒐集評分請求所需要的資料，並捨棄其餘部分。
- 為原始訊號設定較短的保留期限；為較長期的分析進行彙總。
- 如果你使用第三方反機器人廠商，請將其列為次處理者（sub-processor）並審查其資料保護影響評估（DPIA）。
- 不要僅因使用者的瀏覽器經過強化就封鎖他們（重視隱私的使用者常看起來像「機器人」）。優先使用挑戰而不是封鎖。
- 在以 CAPTCHA 挑戰使用者時，提供無障礙的替代方案（語音 CAPTCHA、聯絡客服）。

## 應避免的反模式

- 封鎖所有使用非標準 User-Agent 的流量 — 會破壞合法的研究、無障礙與整合工具。
- 單獨依賴單一邊緣廠商的「魔法盒子」— 當它調校錯誤時，你整個網站不是中斷就是門戶洞開。
- 無限期儲存原始指紋。
- 在每次登入嘗試都使用 CAPTCHA — 會破壞轉換率，並訓練使用者機械式地解題。
- 沒有日誌記錄的「隱藏」反機器人規則 — 你無法調校你看不到的東西。
- 在第一個訊號就硬性封鎖，沒有分級的回應 — 給了攻擊者一個乾淨的訊號可據以迭代。

## 檢查清單

- [ ] 將應用程式端點對應到 OWASP Automated Threats（OAT）目錄。
- [ ] 使用滑動視窗，在 IP、身分與端點層級套用速率限制。
- [ ] 在邊緣、應用程式與業務邏輯各層分層防禦。
- [ ] 在使用瀏覽器指紋之前，先使用 TLS/HTTP 層級的指紋。
- [ ] 盡可能以證明權杖、隱形評分或 PoW 取代可見的 CAPTCHA。
- [ ] 對高信心的偵測加入蜜罐欄位與焦油坑回應。
- [ ] 在註冊時驗證電子郵件與電話號碼；追蹤註冊速度。
- [ ] 對稀缺庫存強制執行每個帳號的購買、地址與付款方式限制。
- [ ] 為 API 請求簽章；透過 `X-RateLimit-*` 標頭公告配額。
- [ ] 記錄決策與訊號；建立異常儀表板。
- [ ] 遮蔽個人識別資訊，並依短期排程輪替原始訊號儲存。
- [ ] 在你的隱私聲明中記載反機器人處理。
- [ ] 為任何面向使用者的挑戰提供無障礙替代方案。

## 參考資料

- [Pwned Passwords API](https://haveibeenpwned.com/API/v3#PwnedPasswords)
- [OWASP Automated Threat Handbook](https://wiki.owasp.org/images/3/33/Automated-threat-handbook.pdf)
