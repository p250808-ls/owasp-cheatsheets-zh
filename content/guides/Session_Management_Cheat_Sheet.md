---
title_zh: 工作階段管理
category: authn
level: 中級
summary: 如何安全地產生、傳送、更新與結束 Session ID，避免登入狀態被猜中、偷走或固定。
---

## 一句話重點

登入後的 Session ID 等同於你的密碼，必須隨機、加密傳送、會過期。

## 白話解釋

HTTP 本身沒有記憶，每個請求都是陌生人。為了讓網站「記得你已登入」，伺服器會發給你一張號碼牌，也就是工作階段識別碼（Session ID）；之後你每次出示號碼牌，網站就認定你是同一個人。

原文強調：一旦登入成功，這張號碼牌暫時就等同你用過的最強驗證方式（密碼、一次性密碼、生物辨識等）。誰拿到它，誰就是你。所以攻擊者不用破密碼，只要猜中、偷走，或事先「塞給你」一個已知的號碼（工作階段固定攻擊，Session Fixation），就能冒充你。

這份文件從 ID 本身的強度、怎麼傳送（Cookie 屬性）、生命週期（產生、更新、過期、登出）到偵測攻擊，完整說明怎麼把這張號碼牌管好。

## 核心觀念

- **ID 要有足夠隨機性**：至少 64 位元的熵（entropy），並用密碼學安全的亂數產生器（CSPRNG）；十六進位至少 16 個字元。自行產生時建議至少 128 位元。有固定或可預測的部分會降低實際強度。原文估算，64 位元在特定假設下猜中需約 585 年。
- **ID 內容要沒有意義**：不要放個資或敏感資訊，所有含義都存在伺服器端。名稱避免暴露框架（如 `PHPSESSID`、`JSESSIONID`）。優先使用框架內建機制，並保持更新。
- **只用 Cookie 傳送並拒收其他方式**：URL 參數會洩漏在日誌、瀏覽紀錄與 Referer，也方便固定攻擊。
- **全程 HTTPS**：Cookie 一定加 `Secure`；加 `HttpOnly` 防腳本讀取；`SameSite` 當作 CSRF 的縱深防禦；建議用 `__Host-` 前綴；不要設寬鬆的 `Domain`，`Path` 越窄越好。
- **登入或權限變動就換新 ID**：這是防工作階段固定的必要措施；伺服器要採嚴格模式，不接受自己沒發過的 ID。
- **過期要伺服器端強制**：同時設閒置逾時與絕對逾時；原文例子是高價值應用閒置 2～5 分鐘、低風險 15～30 分鐘，並引用 NIST SP 800-63B-4 各保證等級的上限；登出要讓伺服器端所有相關 ID 一併失效。
- **不要把權杖放在 localStorage／sessionStorage**：任何一個 XSS 就會洩漏全部；用 HttpOnly 的 Cookie。
- **偵測與記錄**：偵測猜測與暴力破解、異常；記錄 ID 的建立、更新、銷毀，但日誌不可含 Session ID 本身；高風險事件後要求重新驗證。

## 實際例子

情境：購物網站的登入流程。

- ❌ 登入前後使用同一個 Session ID，且 Cookie 沒有 `Secure`、`HttpOnly`：攻擊者先拿到一個 ID，誘騙受害者用它登入，攻擊者就能直接使用同一個 ID。
- ✅ 登入成功後立刻換發新 ID，並設定：

```http
Set-Cookie: __Host-SessionID=<隨機值>; Secure; HttpOnly; SameSite=Strict; Path=/
```

同時在伺服器端設閒置與絕對逾時，登出時讓該 Session 的所有 ID 失效，並對含敏感資料的回應加上 `Cache-Control: no-store`。

## 自我檢查清單

- [ ] Session ID 由框架或 CSPRNG 產生，熵至少 64 位元（自建建議至少 128 位元）
- [ ] ID 本身不含個資，名稱已改為一般名稱
- [ ] 只接受 Cookie 傳送的 ID，不接受 URL 參數
- [ ] Cookie 設有 `Secure`、`HttpOnly`、`SameSite`，並使用 `__Host-` 前綴，不設寬鬆的 `Domain`
- [ ] 整個網站都走 HTTPS 並啟用 HSTS
- [ ] 登入與權限提升後會換發新 Session ID
- [ ] 伺服器端有閒置與絕對逾時，登出會讓所有相關 ID 失效
- [ ] 沒有把權杖放進 localStorage 或 sessionStorage
- [ ] 日誌記錄 Session 生命週期，但不記錄 ID 本身

## 常見誤解

- **誤解**：整站都用 HTTPS 就不需要 `Secure` 屬性。
  **事實**：即使關閉 80 埠，瀏覽器仍可能被誘導用 HTTP 傳出 Cookie；沒有 `Secure` 就不安全。
- **誤解**：TLS 能防住所有工作階段攻擊。
  **事實**：TLS 防的是被竊聽與中間人，不防 ID 被預測、暴力破解、被竄改或固定。
- **誤解**：關閉瀏覽器就等於登出。
  **事實**：瀏覽器的工作階段還原可能保留 Cookie，關閉事件也不可靠；一定要在伺服器端強制逾時。
- **誤解**：把 ID 綁定 IP 或 User-Agent 就能完全防劫持。
  **事實**：這只能增加偵測能力，熟練的攻擊者可以重用這些屬性繞過。

## 延伸閱讀

- [身分驗證](Authentication_Cheat_Sheet.md)
- [跨站請求偽造（CSRF）防禦](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [跨站腳本攻擊防禦](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [傳輸層安全](Transport_Layer_Security_Cheat_Sheet.md)
- [HSTS](HTTP_Strict_Transport_Security_Cheat_Sheet.md)
- [Cookie 竊取緩解](Cookie_Theft_Mitigation_Cheat_Sheet.md)
