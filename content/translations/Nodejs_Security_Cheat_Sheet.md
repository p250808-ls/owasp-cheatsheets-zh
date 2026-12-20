# NodeJS 安全 Cheat Sheet

## 簡介

本 Cheat Sheet 列出開發者在開發安全的 Node.js 應用程式時可以採取的行動。每個項目都有簡短的說明，以及特定於 Node.js 環境的解決方式。

## 背景

Node.js 應用程式的數量不斷增加，它們與其他框架和程式語言並無不同。Node.js 應用程式容易受到各種網頁應用程式弱點的影響。

## 目標

本 Cheat Sheet 旨在提供在開發 Node.js 應用程式期間應遵循的最佳實務清單。

## 建議

有數項建議可以強化你的 Node.js 應用程式的安全。它們分為以下類別：

- **應用程式安全**
- **錯誤與例外處理**
- **伺服器安全**
- **平台安全**

### 應用程式安全

#### 設定請求大小限制

緩衝並解析不受限制的傳入請求本文，會消耗伺服器的記憶體與 CPU，攻擊者可以利用這一點造成資源耗盡與阻斷服務（DoS）。在 Node.js 應用程式中，請依預期的負載大小與內容型別，為請求本文解析器設定明確的大小限制。

在 Express 中，請使用 [Express API 選項](https://expressjs.com/en/5x/api/express/)，對特定路由設定大小限制。中介軟體（middleware）依註冊順序執行：先讀取本文的全域解析器，會使後面特定路由的解析器無法強制執行它的限制。請移除重疊的全域解析器或縮小其範圍，讓第一個處理每個請求的解析器，強制執行預期的端點限制：

```javascript
// Illustrative limits; configure thresholds appropriate for each route
app.post('/json', express.json({ limit: '100kb' }), handler);
app.post('/form', express.urlencoded({ extended: true, limit: '50kb' }), handler);
```

實作請求大小限制時，請套用下列控制措施：

- **依端點與負載型別量身訂做限制：** 單一的全域限制可能不適用於所有端點。解析 JSON 負載會阻塞事件迴圈（event loop），需要保守的限制。檔案上傳或媒體端點可能需要較大的限制；對於 multipart 上傳，請使用串流解析器，而不是完整的記憶體內緩衝。單靠串流並不能防止磁碟耗盡，因此請對檔案大小，以及檔案、欄位與部分（part）的數量設定明確的限制。
- **強制執行內容型別驗證與入口限制：** Express 的本文解析器只處理宣告的 `Content-Type` 與其設定型別相符的請求。如果請求提供了非預期的媒體型別，解析器會不報錯地略過它；請拒絕不支援的媒體型別，而不是假設解析器已限制了本文。除了應用程式層級的解析器限制之外，也請在反向代理或入口（ingress）層強制執行整體請求大小限制，在過大的負載到達 Node.js 之前就拒絕它。
- **對自訂串流強制執行限制：** 如果直接解析原始請求串流（例如 webhook 的簽章驗證），請使用有維護的工具，例如帶有明確 `limit` 參數的 [`raw-body`](https://github.com/stream-utils/raw-body)，它會在本文超過允許大小時就拒絕，而不是緩衝全部內容。`raw-body` [在發生錯誤時會讓串流保持開啟](https://github.com/stream-utils/raw-body#getrawbodystream-options-callback)，因此請處理該錯誤，並關閉或排空（drain）該請求。

#### 不要阻塞事件迴圈

Node.js 與使用執行緒的一般應用程式平台非常不同。Node.js 採用單執行緒、事件驅動的架構。藉由這個架構，吞吐量得以提高，程式設計模型也變得更簡單。Node.js 是圍繞非阻塞 I/O 事件迴圈所實作的。有了這個事件迴圈，就不需要等待 I/O 或進行情境切換。事件迴圈尋找事件並將它們分派給處理函式。因此，當執行耗用大量 CPU 的 JavaScript 運算時，事件迴圈會等它們完成。這就是這類運算被稱為「阻塞」的原因。為了克服這個問題，Node.js 允許為 IO 阻塞的事件指派回呼函式（callback）。如此一來，主應用程式不會被阻塞，回呼函式會非同步地執行。因此，作為一般原則，所有阻塞操作都應該以非同步方式進行，讓事件迴圈不被阻塞。

即使你以非同步方式執行阻塞操作，你的應用程式仍可能無法如預期運作。如果回呼函式之外有程式碼，依賴回呼函式內的程式碼先執行，就會發生這種情況。例如，請看以下程式碼：

```JavaScript
const fs = require('fs');
fs.readFile('/file.txt', (err, data) => {
  // perform actions on file content
});
fs.unlinkSync('/file.txt');
```

在上面的例子中，`unlinkSync` 函式可能會在回呼函式之前執行，這會在對檔案內容執行預期的動作之前就刪除了該檔案。這類競爭條件（race condition）也可能影響你的應用程式的安全。一個例子是，驗證是在回呼函式中執行，而已驗證的動作卻是同步執行的情況。為了消除這類競爭條件，你可以把所有相互依賴的操作寫在單一個非阻塞函式中。這樣做可以保證所有操作都以正確的順序執行。例如，上面的程式碼範例可以寫成以下非阻塞的方式：

```JavaScript
const fs = require('fs');
fs.readFile('/file.txt', (err, data) => {
  // perform actions on file content
  fs.unlink('/file.txt', (err) => {
    if (err) throw err;
  });
});
```

在上面的程式碼中，刪除檔案的呼叫與其他檔案操作位於同一個回呼函式內。這提供了正確的操作順序。

#### 執行輸入驗證

輸入驗證是應用程式安全的關鍵部分。輸入驗證的失敗可能導致多種類型的應用程式攻擊。這些包括 SQL 注入、跨站指令碼、命令注入、本機／遠端檔案引入（Local/Remote File Inclusion）、阻斷服務、目錄遍歷（Directory Traversal）、LDAP 注入，以及許多其他注入攻擊。為了避免這些攻擊，應該先對應用程式的輸入進行清理。最佳的輸入驗證技術是使用已接受輸入的清單。然而，如果這不可行，則應先依預期的輸入結構檢查輸入，並對危險的輸入進行跳脫。為了在 Node.js 應用程式中簡化輸入驗證，有一些模組，例如 [validator](https://www.npmjs.com/package/validator) 與 [express-mongo-sanitize](https://www.npmjs.com/package/express-mongo-sanitize)。
關於輸入驗證的詳細資訊，請參閱 [Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)。

JavaScript 是動態語言，視框架如何解析 URL 而定，應用程式程式碼所看到的資料可能有多種形式。以下是在 express.js 中解析查詢字串之後的一些例子：

| URL | 程式碼中 request.query.foo 的內容 |
| --- | --- |
| `?foo=bar` | `'bar'`（字串） |
| `?foo=bar&foo=baz` | `['bar', 'baz']`（字串陣列） |
| `?foo[]=bar` | `['bar']`（字串陣列） |
| `?foo[]=bar&foo[]=baz` | `['bar', 'baz']`（字串陣列） |
| `?foo[bar]=baz` | `{ bar : 'baz' }`（帶有一個鍵的物件） |
| `?foo[]baz=bar` | `['bar']`（字串陣列 - 後綴會遺失） |
| `?foo[][baz]=bar` | `[ { baz: 'bar' } ]`（物件陣列） |
| `?foo[bar][baz]=bar` | `{ foo: { bar: { baz: 'bar' } } }`（物件樹） |
| `?foo[10]=bar&foo[9]=baz` | `[ 'baz', 'bar' ]`（字串陣列 - 注意順序） |
| `?foo[toString]=bar` | `{}`（呼叫 `toString()` 會失敗的物件） |

#### 執行輸出跳脫

請使用與目的地情境相符的輸出編碼，以防止跨站指令碼（XSS）。[escape-html](https://github.com/component/escape-html#escapehtmlstring) 支援一般的 HTML 文字，以及加了引號的一般文字屬性值；它無法安全地編碼 JavaScript、CSS 或 URL 情境。依情境的控制措施，請遵循 [XSS Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md#output-encoding)。當你需要渲染使用者提供的 HTML（而不是將其跳脫）時，請使用有維護的清理器（sanitizer），例如 [DOMPurify](https://github.com/cure53/DOMPurify)（伺服器端使用時搭配 `jsdom`）或 [`sanitize-html`](https://www.npmjs.com/package/sanitize-html)。避免使用 `node-esapi`，它已不再積極維護。

#### 執行應用程式活動記錄

確保 Node.js 應用程式記錄與安全相關的事件，例如驗證失敗、授權決策、輸入驗證失敗、管理動作以及未處理的錯誤，以支援事件的偵測與回應。

請使用積極維護的記錄框架，例如 [Pino](https://github.com/pinojs/pino) 或 [Winston](https://github.com/winstonjs/winston)，來產生結構化記錄（例如 JSON）。結構化記錄把事件中繼資料與記錄訊息文字分開，簡化在集中式記錄管理系統中的自動化擷取、關聯與查詢。記錄不受信任的輸入時，請清理或編碼換行字元與控制序列，以緩解記錄注入（log injection）攻擊，因為結構化序列化器並不會自動消除下游記錄檢視器或 SIEM 管線中的所有注入風險。

絕不要把敏感資料寫入應用程式記錄，包括密碼、API 金鑰、工作階段權杖、授權標頭或敏感的個人資料。記錄 HTTP 請求或錯誤情境時，請在輸出記錄之前，明確地過濾、編修或遮罩敏感欄位與標頭。

關於安全事件分類、資料清理、記錄保護與防竄改的完整指引，請參閱 [Logging Cheat Sheet](Logging_Cheat_Sheet.md)。

#### 監控事件迴圈

當你的應用程式伺服器處於繁重的網路流量下時，它可能無法為其使用者提供服務。這本質上是一種[阻斷服務（DoS）](https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html)攻擊。[toobusy-js](https://www.npmjs.com/package/toobusy-js) 模組讓你可以監控事件迴圈。它會追蹤回應時間，當超過某個閾值時，這個模組可以表示你的伺服器太忙碌了。在這種情況下，你可以停止處理傳入的請求，並向它們傳送 `503 Server Too Busy` 訊息，讓你的應用程式保持回應。這裡顯示 [toobusy-js](https://www.npmjs.com/package/toobusy-js) 模組的使用範例：

```JavaScript
const toobusy = require('toobusy-js');
const express = require('express');
const app = express();
app.use(function(req, res, next) {
    if (toobusy()) {
        // log if you see necessary
        res.status(503).send("Server Too Busy");
    } else {
    next();
    }
});
```

#### 預防暴力破解

[暴力破解攻擊](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#protect-against-automated-attacks)嘗試透過反覆的驗證嘗試來取得有效的憑證。請對敏感的驗證相關端點套用速率限制，包括登入、密碼重設、帳號復原與確認流程。要考慮完整的驗證流程，而不是只保護登入頁面。

關於對驗證流程套用速率限制時的帳號鎖定考量，請參閱 Authentication Cheat Sheet 中的[帳號鎖定（Account Lockout）](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#account-lockout)。

對於 Express 應用程式，[express-rate-limit](https://github.com/express-rate-limit/express-rate-limit) 是一個有維護的中介軟體，可用來實作請求速率限制。設定與部署細節請查閱其[文件](https://express-rate-limit.mintlify.app/overview)。在反向代理後方部署時，請依實際的代理拓樸，使用躍點（hop）數或明確的受信任代理位址清單來設定 Express 的 [`trust proxy`](https://expressjs.com/en/guide/behind-proxies/)；不要將它設為 `true`，因為這會信任由用戶端控制的 `X-Forwarded-For` 值，並可能讓基於 IP 的速率限制被繞過（[express-rate-limit 錯誤碼](https://express-rate-limit.mintlify.app/reference/error-codes#err_erl_permissive_trust_proxy)）。

在有多個應用程式執行個體的部署中，每個執行個體上的記憶體內儲存無法提供協調一致的限制。請使用共用儲存或其他集中式的速率限制機制，讓不同執行個體所處理的請求計入同一組限制。可用的實作請參閱[支援的儲存選項](https://express-rate-limit.mintlify.app/reference/stores)。

關於自動化流量的速率限制與配額的更廣泛指引，請參閱 Bot Management Cheat Sheet 中的[速率限制與配額（Rate Limiting and Quotas）](https://cheatsheetseries.owasp.org/cheatsheets/Bot_Management_and_Anti-Automation_Cheat_Sheet.html#rate-limiting-and-quotas)。

#### 使用 Anti-CSRF 權杖

對於依賴 cookie 或其他由瀏覽器自動附加之憑證的 Node.js 應用程式，請先檢查並使用框架所提供的跨站請求偽造（CSRF）防護機制。如果框架沒有提供內建的 CSRF 防禦，請使用積極維護的中介軟體，對所有依賴那些憑證的狀態變更請求驗證 anti-CSRF 權杖。避免使用已棄用的舊套件，例如 [csurf](https://www.npmjs.com/package/csurf)，其上游儲存庫已被封存。設定 `SameSite` cookie 屬性可提供縱深防禦（請參閱[適當地設定 cookie 旗標](#set-cookie-flags-appropriately)），但不可被視為唯一的 CSRF 緩解措施。

關於完整的預防策略與權杖架構，請參閱 [Cross-Site Request Forgery Prevention Cheat Sheet](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)。

#### 移除不必要的路由

網頁應用程式不應包含任何使用者用不到的頁面，因為這可能擴大應用程式的攻擊面。因此，Node.js 應用程式中所有未使用的 API 路由都應該停用。這種情況特別常見於 [Sails](https://sailsjs.com) 與 [Feathers](https://feathersjs.com) 這類框架，因為它們會自動產生 REST API 端點。例如，在 [Sails](https://sailsjs.com) 中，如果某個 URL 不符合任何自訂路由，它仍可能符合其中一個自動路由並產生回應。這種情況可能導致從資訊洩漏到任意命令執行等各種結果。因此，在使用這類框架與模組之前，了解它們自動產生的路由，並移除或停用這些路由，是很重要的。

#### 防止 HTTP 參數污染

[HTTP 參數污染（HTTP Parameter Pollution，HPP）](https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/07-Input_Validation_Testing/04-Testing_for_HTTP_Parameter_Pollution.html)是一種攻擊，攻擊者傳送多個同名的 HTTP 參數，導致你的應用程式以無法預測的方式解讀它們。當傳送多個參數值時，Express 會把它們放進陣列中。為了解決這個問題，你可以使用 [hpp](https://www.npmjs.com/package/hpp) 模組。使用後，這個模組會忽略 `req.query` 和／或 `req.body` 中為某個參數所提交的所有值，只選取最後提交的參數值。你可以這樣使用它：

```JavaScript
const hpp = require('hpp');
app.use(hpp());
```

#### 只回傳必要的內容

關於應用程式使用者的資訊，是關於該應用程式最關鍵的資訊之一。使用者資料表通常包含 ID、使用者名稱、全名、電子郵件地址、出生日期、密碼，在某些情況下還有社會安全號碼等欄位。因此，在查詢與使用使用者物件時，你只需要回傳需要的欄位，否則可能容易發生個人資訊洩漏。這對儲存在資料庫中的其他物件也同樣適用。如果你只需要某個物件的特定欄位，就應該只回傳所需的特定欄位。例如，每當你需要取得某位使用者的資訊時，可以使用如下的函式。這樣做可以只回傳你的特定操作所需要的欄位。換句話說，如果你只需要列出現有使用者的名稱，你就不會在全名之外還回傳他們的電子郵件地址或信用卡號碼。

```JavaScript
exports.sanitizeUser = function(user) {
  return {
    id: user.id,
    username: user.username,
    fullName: user.fullName
  };
};
```

#### 使用存取控制清單

授權可防止使用者在其預期權限之外採取行動。為此，應在考量最小權限原則的情況下，決定使用者及其角色。每個使用者角色都應該只能存取他們必須使用的資源。對於你的 Node.js 應用程式，你可以使用 [acl](https://www.npmjs.com/package/acl) 模組來提供 ACL（存取控制清單）的實作。使用這個模組，你可以建立角色，並把使用者指派給這些角色。

### 權限

從 Node.js v20 開始，提供了權限模型（Permission Model）以限制應用程式的權限。自 Node.js v23.5.0 起，該模型被視為穩定，可以使用 `--permission` 旗標啟用（較早的版本需要 `--experimental-permission`）。

#### 用法

```bash
node --permission [--allow-<type>=...] app.js
```

#### 範例

只使用 `--permission`，即可預設限制所有權限：

```bash
node --permission index.js
```

使用 `--allow‑fs‑read` 來指定允許 Node.js 讀取哪些檔案或目錄。這對於防止本機檔案引入（LFI）弱點特別有用：

```bash
node --permission --allow-fs-read=/uploads/ index.js
```

使用 `--allow-fs-write` 來指定允許 Node.js 寫入檔案的位置：

```bash
node --permission --allow-fs-write=/uploads/ index.js
```

未經授權的存取會觸發執行階段錯誤：

```text
Error: Access to this API has been restricted
code: 'ERR_ACCESS_DENIED'
permission: 'FileSystemRead'
resource: '/path/to/file'
```

其他旗標：

- `--allow-child-process` — 允許使用 `child_process` API
- `--allow-worker` — 允許使用 `worker_threads` API
- `--allow-addons` — 啟用載入原生附加元件（native addon）
- `--allow-wasi` — 啟用 WASI 模組的使用

**重要提示：** 符號連結（symbolic link）即使指向允許路徑之外，也會被跟隨。這表示相對符號連結可以繞過限制，並授予非預期的存取權。為了保持安全，使用權限模型時，請確保任何允許的路徑都不包含相對符號連結。

更多細節請參閱[官方文件](https://nodejs.org/api/permissions.html)。

### 錯誤與例外處理

#### 處理 uncaughtException

[`uncaughtException` 事件](https://nodejs.org/api/process.html#event-uncaughtexception)只能作為最後手段使用。未捕捉的例外會使應用程式處於未定義的狀態，因此絕不能恢復正常執行。如果安裝了處理函式，請只對已配置的資源（例如檔案描述元或控制代碼）執行同步清理，以及同步的當機回報，然後以 [`process.exit(1)`](https://nodejs.org/api/process.html#process_process_exit_code) 終止程序。務必傳入非零的代碼：`uncaughtException` 處理函式會覆寫 Node.js 預設的致命例外行為，而沒有代碼的 `process.exit()` 可能以狀態 `0` 結束。只設定 `process.exitCode = 1` 並不足夠，因為開啟的伺服器或待處理的計時器會讓事件迴圈在未定義狀態下持續運行。`process.exit()` 不會等待待處理的非同步 I/O，因此請在呼叫它之前同步寫入當機報告。請把堆疊追蹤與內部錯誤細節保留在受保護的伺服器端記錄中，而不是暴露在面向使用者的回應裡。

#### 使用 EventEmitter 時要監聽錯誤

在 Node.js 中，`EventEmitter` 對 `'error'` 事件有特殊處理：如果發出了 `'error'` 事件，卻沒有為 `'error'` 註冊任何監聽器，Node.js 會拋出該錯誤、列印堆疊追蹤，並終止程序。請務必對可能發出錯誤的發射器（例如串流、伺服器或自訂的 `EventEmitter` 執行個體）註冊 `'error'` 監聽器，並處理或回報該錯誤，而不是默默忽略它。詳細資訊請參閱 [Node.js `EventEmitter` 錯誤事件文件](https://nodejs.org/api/events.html#error-events)。

#### 處理非同步呼叫中的錯誤

在非同步回呼函式中發生的錯誤很容易被忽略。因此，作為一般原則，非同步呼叫的第一個引數應該是 Error 物件。此外，express 路由會自行處理錯誤，但必須始終記住，在 express 路由內所進行的非同步呼叫中發生的錯誤是不會被處理的，除非把 Error 物件作為第一個引數傳送。

這些回呼函式中的錯誤可以被盡可能多次地傳遞。每個被傳遞到該錯誤的回呼函式，都可以選擇忽略、處理或繼續傳遞該錯誤。

### 伺服器安全

#### 適當地設定 cookie 旗標

一般而言，網頁應用程式使用 cookie 傳送工作階段資訊。然而，不當使用 HTTP cookie 可能使應用程式出現數種工作階段管理弱點。可以為每個 cookie 設定一些旗標來防止這類攻擊。`httpOnly`、`Secure` 與 `SameSite` 旗標對工作階段 cookie 非常重要。`httpOnly` 旗標防止 cookie 被用戶端 JavaScript 存取。這是對抗 XSS 攻擊的有效對策。`Secure` 旗標讓 cookie 只有在通訊是透過 HTTPS 時才會傳送。`SameSite` 旗標可以防止 cookie 在跨站請求中被傳送，有助於防範跨站請求偽造（CSRF）攻擊。除此之外，還有其他旗標，例如 domain、path 與 expires。鼓勵適當地設定這些旗標，但它們多半與 cookie 的範圍有關，而非 cookie 的安全。以下範例提供了這些旗標的使用方式：

```JavaScript
const session = require('express-session');
app.use(session({
    secret: 'your-secret-key',
    name: 'cookieName',
    cookie: { secure: true, httpOnly: true, path: '/user', sameSite: true}
}));
```

#### 使用適當的安全標頭

Node.js 網頁應用程式應該設定防禦性的 HTTP 安全標頭，以限制瀏覽器功能、控制資源載入並強制執行傳輸安全。請使用有維護的中介軟體，例如 Express 的 [Helmet](https://github.com/helmetjs/helmet)，或 Fastify 的 [`@fastify/helmet`](https://github.com/fastify/fastify-helmet)，來集中管理安全標頭：

```javascript
const express = require('express');
const helmet = require('helmet');

const app = express();

app.use(helmet());
```

對於 Fastify 應用程式，請依 [`@fastify/helmet` 相容性表格](https://github.com/fastify/fastify-helmet#compatibility)所述，選擇與應用程式的 Fastify 主要版本相符的 `@fastify/helmet` 版本。

預設情況下，`helmet()` 會為常見的安全標頭（包括 `Content-Security-Policy`、`Strict-Transport-Security` 與 `X-Content-Type-Options`）設定防禦性的預設值，並移除像 `X-Powered-By` 這類可識別的標頭。

在正式環境部署安全標頭時，請考慮下列控制措施：

- **檢視並自訂 Content Security Policy（CSP）：** 預設的 CSP 指令可能會封鎖應用程式所需的外部資源、內嵌指令碼或樣式。請稽核並設定指令，使其符合預期的應用程式資產。
- **在部署 Helmet 預設值之前檢視 HSTS：** Helmet 預設啟用 HTTP Strict Transport Security（HSTS），`max-age` 為一年，並帶有 `includeSubDomains` 指令。只有在應用程式主機及其所有子網域的 HTTPS 都已正確設定之後，才部署這個預設值。否則，請依部署需求設定或停用 `strictTransportSecurity`。
- **了解舊版 XSS 過濾器的處理：** Helmet 預設設定 `X-XSS-Protection: 0`，以停用有 bug 或已棄用、可能引入用戶端弱點的瀏覽器 XSS 稽核器。這個設定是停用舊版過濾器，而不是提供主動保護；請搭配健全的 Content Security Policy，使用符合情境的輸出編碼來防範 XSS。
- **自行設定快取標頭：** Helmet 不會設定 `Cache-Control`。對包含敏感資料的回應，請送出 `Cache-Control: no-store`（請參閱 [Cache-Control](HTTP_Headers_Cheat_Sheet.md#cache-control)）。

關於每個標頭的詳細說明、瀏覽器支援與建議的指令，請參閱 [HTTP Security Response Headers Cheat Sheet](HTTP_Headers_Cheat_Sheet.md)。

### 平台安全

#### 保持你的套件為最新

你的應用程式的安全，直接取決於你在應用程式中所使用的第三方套件有多安全。因此，保持你的套件為最新是很重要的。應該注意的是，[使用含有已知弱點的元件](https://owasp.org/www-project-top-ten/OWASP_Top_Ten_2017/Top_10-2017_A9-Using_Components_with_Known_Vulnerabilities)仍然位在 OWASP Top 10 之中。你可以使用 [OWASP Dependency-Check](https://jeremylong.github.io/DependencyCheck/analyzers/nodejs.html) 查看專案中使用的任何套件是否有已知弱點。此外，你也可以使用 [Retire.js](https://github.com/retirejs/retire.js/) 檢查含有已知弱點的 JavaScript 函式庫。

從版本 6 開始，`npm` 引入了 `audit`，它會對有弱點的套件發出警告：

```bash
npm audit
```

`npm` 也引入了一個簡單的方式來升級受影響的套件：

```bash
npm audit fix
```

還有其他幾種工具可用來檢查你的相依套件。更完整的清單可在 [Vulnerable Dependency Management CS](https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html#tools) 中找到。

#### 不要使用危險的函式

有些 JavaScript 函式是危險的，只應在必要或不可避免的情況下使用。第一個例子是 `eval()` 函式。這個函式接受字串引數，並把它當作任何其他 JavaScript 原始碼來執行。結合使用者輸入，這種行為本質上會導致遠端程式碼執行弱點。同樣地，呼叫 `child_process.exec` 也非常危險。這個函式的作用像是 bash 直譯器，並把它的引數傳送給 /bin/sh。透過向這個函式注入輸入，攻擊者可以在伺服器上執行任意命令。

除了這些函式之外，有些模組在使用時也需要特別小心。例如，`fs` 模組處理檔案系統操作。然而，如果把未經適當清理的使用者輸入餵給這個模組，你的應用程式可能容易遭受檔案引入與目錄遍歷弱點。[`node:vm` 模組](https://nodejs.org/api/vm.html)會在 V8 情境中編譯並執行程式碼，但它不是安全機制。不要用它來執行不受信任的程式碼。

說這些函式與模組完全不應該使用並不公平，然而，應該謹慎使用它們，尤其是在與使用者輸入搭配使用時。此外，還有[一些其他函式](https://github.com/wisec/domxsswiki/wiki/Direct-Execution-Sinks)可能使你的應用程式出現弱點。

#### 遠離惡意正規表示式

正規表示式阻斷服務（Regular expression Denial of Service，ReDoS）是一種阻斷服務攻擊，它利用的事實是：大多數正規表示式實作可能會遇到極端的情況，導致它們運作得非常緩慢（與輸入大小呈指數關係）。攻擊者便可以讓使用正規表示式的程式進入這些極端情況，然後長時間當掉。

[正規表示式阻斷服務（ReDoS）](https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS)是一種使用正規表示式的阻斷服務攻擊。某些正規表示式（Regex）實作會造成使應用程式變得非常慢的極端情況。攻擊者可以利用這類 regex 實作，讓應用程式進入這些極端情況並長時間當掉。如果應用程式會被精心構造的輸入卡住，這類 regex 就被稱為惡意的（evil）。一般而言，這些 regex 是透過帶有重複的群組，以及帶有重疊的選擇來被利用的。例如，下面的正規表示式 `^(([a-z])+.)+[A-Z]([a-z])+$` 可用來指定 Java 類別名稱。然而，一個非常長的字串（aaaa...aaaaAaaaaa...aaaa）也能與這個正規表示式相符。有一些工具可以檢查某個 regex 是否有造成阻斷服務的可能。其中一個例子是 [vuln-regex-detector](https://github.com/davisjam/vuln-regex-detector)。

#### 執行安全 linter

在開發程式碼時，要把所有的安全提示都記在心裡可能真的很困難。此外，要讓所有團隊成員都遵守這些規則幾乎是不可能的。由於 JavaScript 是動態且弱型別的語言，linter 工具在軟體開發生命週期中真的是不可或缺。[ESLint](https://eslint.org/) 與 [JSHint](https://jshint.com/) 是常用的 JavaScript linter：它們預設不包含安全檢查。它們可能抓到一些實際上可能是安全問題的一般問題。因此，強制執行嚴格的 lint 規則，通常對安全是個好主意。

更重要的是，可以使用一些第三方規則集來標記危險的模式，例如 `eval()`、`child_process`：

- [eslint-plugin-security](https://github.com/eslint-community/eslint-plugin-security)；
- [eslint-plugin-node-security](https://eslint.interlace.tools/docs/security/plugin-node-security)

應該定期檢視 lint 規則，並稽核其發現。這些工具的另一個優點，是你可以為你認為危險的模式新增自訂規則。

即使有專用的規則集，linter 也無法取代專用的靜態分析安全測試（Static Analysis Security Testing，SAST）工具，後者通常包含程式碼流程追蹤，並能偵測複雜的弱點。

#### 使用嚴格模式

JavaScript 有許多不安全且危險的舊式功能，不應該使用。為了移除這些功能，ES5 為開發者加入了嚴格模式。使用這個模式時，先前無聲的錯誤會被拋出。它也有助於 JavaScript 引擎進行最佳化。使用嚴格模式時，先前被接受的不良語法會造成真正的錯誤。由於這些改進，你應該在你的應用程式中始終使用嚴格模式。要啟用嚴格模式，你只需要在程式碼最上方寫上 `"use strict";`。

下列程式碼會在主控台產生 `ReferenceError: Can't find variable: y`，除非使用嚴格模式，否則不會顯示這個錯誤：

```JavaScript
"use strict";

func();
function func() {
  y = 3.14;   // This will cause an error (y is not defined)
}
```

#### 遵守一般的應用程式安全原則

這份清單主要聚焦於 Node.js 應用程式中常見的問題，並附上建議與範例。除此之外，還有一般的[安全設計原則（security by design principles）](https://wiki.owasp.org/index.php/Security_by_Design_Principles)，適用於網頁應用程式，無論應用程式伺服器使用什麼技術。你在開發應用程式時，也應該把這些原則記在心裡。你隨時可以參考 [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/)，進一步了解網頁應用程式的弱點以及針對它們所使用的緩解技術。

## 參考資料

- [Node.js Security Best Practices](https://nodejs.org/learn/getting-started/security-best-practices)
- [Node.js Permissions](https://nodejs.org/api/permissions.html)
- [Express: Production Security Best Practices](https://expressjs.com/en/advanced/best-practice-security/)
