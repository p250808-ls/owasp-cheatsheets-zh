# WebSocket 安全 Cheat Sheet

## 簡介

WebSocket 讓用戶端與伺服器之間能進行即時的雙向通訊，支撐著聊天系統、即時交易平台與協作工具等應用。與傳統的 HTTP 請求不同，WebSocket 連線會保持開啟，並允許持續交換資料。

不過，WebSocket 帶來了與一般網頁應用程式安全不同的安全挑戰：

- **跨站 WebSocket 劫持（Cross-Site WebSocket Hijacking，CSWSH）**：攻擊者從惡意網站劫持已驗證的連線
- **繞過驗證**：沒有內建的驗證機制，存取控制很容易被遺忘
- **注入攻擊**：WebSocket 訊息可能攜帶 XSS、SQL 注入及其他惡意酬載
- **阻斷服務（Denial-of-service）**：持久連線帶來新的 DoS 攻擊途徑，例如連線耗盡
- **監控缺口**：傳統的 HTTP 日誌只會記錄最初的升級（upgrade）請求，漏掉所有訊息流量

**真實世界的漏洞：**

- **Gitpod CSWSH（2023）**：[來源驗證不足](https://github.com/advisories/GHSA-f53g-frr2-jhpf)，使得攻擊者能透過被劫持的 WebSocket 連線完全接管帳號
- **Spring RCE 漏洞**：[CVE-2018-1270](https://spring.io/security/cve-2018-1270) 讓攻擊者能透過精心設計的 STOMP 訊息執行程式碼

## 主要防禦

### 傳輸安全

#### 一律使用 WSS（WebSocket Secure）

在正式環境中絕不要使用未加密的 `ws://` 連線。未加密的 `ws://` 連線容易遭到竊聽與竄改。

```javascript
// Secure - always use this
const socket = new WebSocket('wss://app.example.com/socket');

// Insecure - never use in production
// const socket = new WebSocket('ws://app.example.com/socket');
```

更多細節請參考 [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。

#### WebSocket 協定設定

**使用現代的協定版本：**

只支援 [RFC 6455](https://datatracker.ietf.org/doc/html/rfc6455)（目前的 WebSocket 標準）。捨棄對 [Hixie-76](https://datatracker.ietf.org/doc/html/draft-hixie-thewebsocketprotocol-76) 與 [hybi-00](https://datatracker.ietf.org/doc/html/draft-ietf-hybi-thewebsocketprotocol-00) 等過時版本的向下相容，這些版本有已知的安全漏洞。

**壓縮的安全性：**

除非特別需要，否則請停用 `permessage-deflate` 壓縮。壓縮可能帶來類似 CRIME/BREACH 攻擊的安全漏洞，即壓縮與祕密資料結合時可能洩漏資訊。

```javascript
// Node.js - disable compression for security
const wss = new WebSocket.Server({
  perMessageDeflate: false
});
```

#### 基礎架構設定

**代理伺服器與負載平衡器的支援：**

確保反向代理、負載平衡器與 CDN 都已設定為能處理 WebSocket 升級：

- 設定代理伺服器以支援 HTTP/1.1 升級機制  
- 正確傳遞 `Upgrade` 與 `Connection: upgrade` 標頭
- 為長時間存在的連線設定適當的讀取逾時
- 確保 WebSocket 流量不會被安全策略阻擋

**WAF 支援：**

檢查你的 WAF 是否支援在最初的握手之後繼續檢查 WebSocket 流量。如果不支援，就要仰賴伺服器端的驗證與應用程式日誌。

### 驗證與授權

關於一般的身分與工作階段控制，請參考 [Authentication Cheat Sheet](Authentication_Cheat_Sheet.md) 與 [Session Management Cheat Sheet](Session_Management_Cheat_Sheet.md)。

WebSocket 沒有內建的驗證。瀏覽器會在 WebSocket 握手請求中帶上 cookie，這使得 WebSocket 應用程式容易受到跨站 WebSocket 劫持（CSWSH）。

CSWSH 讓攻擊者能從惡意網站劫持已驗證的 WebSocket 連線：

1. 使用者登入你的應用程式（建立了工作階段 cookie）
2. 使用者稍後造訪一個惡意網站
3. 惡意網站向你的應用程式開啟 WebSocket，瀏覽器自動送出 cookie
4. 伺服器接受該連線 → 攻擊者取得即時且已驗證的 WebSocket 存取權

#### Origin 標頭驗證

在每次握手時驗證 `Origin` 標頭。一律使用明確的受信任來源允許清單。瀏覽器會帶上這個標頭，惡意的 JavaScript 無法覆寫它。

對於 Node.js 的 `ws`，請在 HTTP 伺服器的 `upgrade` 事件中、呼叫 `handleUpgrade` 之前驗證 `Origin` 標頭；該函式庫不建議使用 `verifyClient`（[`ws` 文件](https://github.com/websockets/ws/blob/master/doc/ws.md#new-websocketserveroptions-callback)）。

**重要：** 使用允許清單，而不是拒絕清單。避免使用萬用字元或子字串比對，這些容易出錯。

#### 額外的 CSWSH 防護

對於已經使用 CSRF 防護的應用程式，請在 WebSocket 握手中加入 **CSRF 權杖**。

#### 工作階段管理

WebSocket 連線往往比一般工作階段存活得更久，因此需要特別處理。

**使用 SameSite cookie**（`SameSite=Lax` 或 `Strict`）來防止跨站傳送 cookie，並強化對 CSWSH 的防禦。

**處理工作階段到期**，方法是對長時間連線實作伺服器端驗證。工作階段到期時就關閉 WebSocket 連線。定期重新驗證使用者的工作階段（常見做法是每 30 分鐘一次），確保它們仍然有效。

```javascript
// Example: Close WebSocket on session expiry
function validateSession(ws, sessionId) {
  if (!isSessionValid(sessionId)) {
    ws.close(1008, 'Session expired');
    return false;
  }
  return true;
}
```

**當使用者登出時**，立即關閉他們所有的 WebSocket 連線。維護工作階段與作用中連線的對應表，這樣在登出發生的當下就能使 WebSocket 存取失效。

**以權杖為基礎的驗證：**

對於使用權杖的瀏覽器用戶端，建議透過 WSS 在第一則訊息中傳送權杖。避免把權杖放在 URL 查詢字串中，因為它們可能洩漏到存取日誌中；請參考 [`websockets` 驗證指引](https://websockets.readthedocs.io/en/stable/topics/authentication.html#sending-credentials)。

在權杖驗證成功之前，只接受驗證訊息，且不要傳送受保護的資料。驗證失敗或逾時時就關閉連線，並[限制未驗證的連線數量](#denial-of-service-protection)。以訊息進行驗證可讓權杖不出現在握手的 URL 中，但也必須將權杖排除在訊息日誌之外。

**權杖更新：**

在長時間存在的連線中輪替權杖，以避免被劫持的工作階段持續有效。

#### 訊息層級的授權

不要假設 WebSocket 連線就等於無限制的存取權。請對每個動作檢查授權：

```javascript
ws.on('message', (data) => {
  const message = JSON.parse(data);
  
  // Check authorization for each action
  if (message.action === 'delete_user' && !user.hasRole('admin')) {
    ws.send(JSON.stringify({type: 'error', message: 'Access denied'}));
    return;
  }
  
  handleAuthorizedMessage(ws, user, message);
});
```

### 輸入驗證

將所有 WebSocket 訊息視為不受信任的輸入。WebSocket 訊息可能攜帶注入酬載，例如 SQLi、XSS 與命令注入。

**驗證訊息的結構與內容**，使用 JSON schema 與允許清單。設定合理的大小限制（通常為 64KB 或更小），並實作速率限制以防止訊息洪水攻擊。

**對於二進位資料**，使用魔術數字（magic numbers）驗證檔案類型，而不是信任 content-type 標頭。必要時掃描上傳內容是否有惡意軟體，並對 protobuf 或 MessagePack 等協定使用安全的反序列化。

```javascript
ws.on('message', (data, isBinary) => {
  if (isBinary) {
    // Validate binary data
    if (data.length > MAX_BINARY_SIZE) {
      ws.close(1009, 'Message too large');
      return;
    }
    
    // Check file type by magic numbers
    if (!isValidFileType(data)) {
      ws.close(1008, 'Invalid file type');
      return;
    }
  }
  
  processBinaryData(data);
});
```

**為防止訊息重放攻擊**，請在訊息中加入時間戳記或 nonce 並拒絕重複的訊息，確保舊訊息無法被惡意重送。

```javascript
ws.on('message', (data) => {
  const message = JSON.parse(data);
  
  // Check timestamp or nonce to prevent replay
  if (!isValidNonce(message.nonce)) {
    ws.close(1008, 'Replay detected');
    return;
  }

  processMessage(message);
});
```

**處理 JSON 時一律使用 `JSON.parse()`，不要使用 `eval()`**，因為 `eval()` 會讓不受信任的輸入得以執行程式碼。

```javascript
// Safe
const message = JSON.parse(data);

// Dangerous - enables code execution
// const message = eval('(' + data + ')');
```

更多細節請參考 [Input Validation Cheat Sheet](Input_Validation_Cheat_Sheet.md)、[Cross Site Scripting Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md) 與 [SQL Injection Prevention Cheat Sheet](SQL_Injection_Prevention_Cheat_Sheet.md)。

### 服務穿隧的風險

雖然 WebSocket 可以穿隧 TCP 服務（VNC、FTP、SSH），但這會帶來安全風險。如果你的應用程式有 XSS 漏洞，攻擊者就可能從受害者的瀏覽器直接存取這些服務。如果必須使用穿隧，請在 WebSocket 層之外額外實作驗證與存取控制。

### 阻斷服務防護

持久的 WebSocket 連線會增加 DoS 風險。

**限制連線與資源**：限制連線總數，並實作每位使用者的限制（優先），或在無法識別使用者時實作每個 IP 的限制。設定**訊息大小限制**（通常為 64KB 或更小），並實作**速率限制**以防止訊息洪水攻擊，常見的起點是每分鐘 100 則訊息。

**處理閒置與失效的連線**：實作閒置逾時以關閉不活躍的連線。使用 ping/pong 框架的**心跳監控**來偵測並清理失效的連線。

**實作背壓（backpressure）控制**，防止快速的訊息產生者造成記憶體耗盡。許多 WebSocket 實作缺乏適當的流量控制，使攻擊者能以比處理速度更快的速度送出訊息，進而壓垮伺服器記憶體。

```javascript
const wss = new WebSocket.Server({
  maxPayload: 64 * 1024
});
```

### 安全監控與日誌

傳統的 HTTP 存取日誌只會記錄最初的 WebSocket 升級請求，而不包含後續的訊息流量。你會錯過驗證失敗、注入嘗試、違反速率限制與濫用的情形。

**記錄 WebSocket 事件**，包括連線的建立與終止（含使用者身分、IP 與來源）、握手與訊息處理期間的驗證與授權事件、安全違規（例如觸發速率限制與訊息驗證失敗），以及異常斷線與協定錯誤。

**避免記錄敏感資料**：絕不要記錄完整的訊息內容、驗證權杖、工作階段 ID，或可能違反隱私法規的個人資訊。

更多細節請參考 [Logging Cheat Sheet](Logging_Cheat_Sheet.md)。

### 測試 WebSocket 安全

**主要的安全測試：**

- **來源驗證**：從未經授權的網域連線
- **繞過驗證**：嘗試在沒有適當憑證的情況下連線
- **訊息注入**：送出 XSS、SQL 注入與命令注入的酬載
- **DoS 抵抗力**：測試連線限制、訊息洪水與過大的訊息
- **工作階段管理**：測試工作階段到期與登出的處理

**測試工具：**

- 用於手動測試的瀏覽器開發者工具
- 用於命令列 WebSocket 連線的 [wscat](https://github.com/websockets/wscat)
- 用於自動化漏洞測試的自訂指令碼
- OWASP ZAP（包含 WebSocket 安全測試功能）

### 各框架的最佳實務

**Node.js：** 使用 `ws` 時，在 HTTP 伺服器的 `upgrade` 事件中執行來源與驗證檢查；設定 `maxPayload` 限制，並在不需要時停用 `perMessageDeflate` 壓縮。

**Python：** 使用 Django Channels 時，實作驗證中介軟體與來源驗證。使用非同步例外處理，避免格式錯誤的 WebSocket 訊息導致應用程式當機。

**Java Spring：** 明確設定允許的來源，並整合 Spring Security 進行授權。在 WebSocket 容器設定中設定訊息大小限制，以防止資源耗盡。

**Go：** 使用 Gorilla WebSocket 時，在你的 `CheckOrigin` 函式中實作驗證，不要只是回傳 `true`。設定讀取限制、實作逾時，並使用 context 取消來優雅地清理連線。

#### 保持相依套件為最新

定期更新 WebSocket 函式庫並關注安全公告。熱門函式庫（`ws`、Spring STOMP、Python `websockets`）過去的版本曾出現嚴重的安全漏洞，包括 DoS 與 RCE 問題。

## 參考資料

- [RFC 6455: The WebSocket Protocol](https://datatracker.ietf.org/doc/html/rfc6455)
- [CWE-1385: Missing Origin Validation in WebSockets](https://cwe.mitre.org/data/definitions/1385.html)
