# NoSQL Security Cheat Sheet

## 簡介

NoSQL 資料庫（MongoDB、CouchDB、Cassandra 等）以彈性的結構描述（schema）與水平擴展能力，支撐著許多現代應用程式。
本 Cheat Sheet 彙整使用 NoSQL 系統時降低風險的指引。

## 威脅與常見失誤模式

- **NoSQL 注入** — 以不受信任的輸入不安全地組成查詢物件或查詢字串。
- **暴露的管理介面** — 管理 GUI、資料庫連接埠或 REST 端點暴露在網際網路上。
- **薄弱或缺乏驗證與授權** — 預設開放存取，或授予用戶端過多權限。
- **不安全的網路暴露** — 沒有 TLS、開放連接埠、網路分段不足。
- **不安全的預設值** — 預設管理員帳號、預設密碼、未加固的設定。
- **不良的存取控制模型** — 粗糙的角色劃分，導致橫向濫用。
- **不安全的序列化／反序列化** — 透過不安全的物件反序列化造成遠端程式碼執行。
- **錯誤設定的 CORS／公開 API** — API 意外允許跨來源請求或過廣的存取。
- **憑證與密碼外洩** — 資料庫憑證寫死在程式碼、映像檔、CI 日誌中。
- **不安全的備份暴露** — 備份未加密或可被公開存取。
- **供應鏈／相依套件風險** — 有漏洞的驅動程式、ORM/ODM 或外掛程式。

## 安全設計原則

- **將所有輸入視為不受信任** — 驗證、清理並正規化。
- **使用最小權限** — 為使用者、服務與維運人員設定範圍狹窄的角色。
- **縱深防禦** — 結合網路控管、驗證、輸入驗證與監控。
- **安全的預設值** — 變更預設連接埠／帳號，預設啟用驗證與 TLS。
- **自動化密碼管理與輪替** — 使用保險庫與短效憑證。
- **監控與稽核** — 記錄存取並偵測異常。

## 實用的防禦與範例

### 防止 NoSQL 注入

**不安全（以字串方式組成篩選條件 — Node.js / MongoDB）：**

```js
// DANGEROUS: building query from untrusted input
const q = "{ name: '" + req.query.name + "' }";
const filter = eval("(" + q + ")"); // NEVER do this
db.collection('users').find(filter)
```

**安全（使用驅動程式的查詢物件／參數化）：**

建立查詢物件並不能防止運算子注入，因為不受信任的值本身可能就是物件。例如，MongoDB 會把 `{ name: { $ne: "" } }` 解讀為[不等於查詢](https://www.mongodb.com/docs/manual/reference/operator/query/ne/)。在建構篩選條件之前，先驗證預期的純量型別；不要把用戶端提供的物件直接當作欄位值傳入。

```js
const name = req.query.name;
if (typeof name !== 'string') throw new Error("Invalid name");
const filter = { name };
db.collection('users').find(filter)
```

**額外的模式拒絕：**

```js
// Reject a pattern in the serialized request body.
if (JSON.stringify(req.body).includes('"$')) throw Error("Invalid input");
```

這種 [`JSON.stringify()`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/JSON/stringify#description) 檢查屬於拒絕清單（denylist），而不是運算子允許清單（allowlist）。它也會拒絕以 `$` 開頭的一般字串值，而且不會驗證允許的欄位或其型別。在建立查詢之前，請使用[針對特定欄位的驗證](Input_Validation_Cheat_Sheet.md#input-validation-strategies)。

注意事項：

- **不要**接受用戶端傳來的原始 JSON 片段並當作查詢來執行。
- 除非絕對必要且已經過驗證，否則禁止由用戶端控制的查詢運算子（如 `$where`、`$regex` 或 `$expr`）。
- 對於以文字為基礎的搜尋參數，請使用安全的驅動程式 API（例如搭配受控輸入的 `$text`）。

### 使用安全的驅動程式／ODM 模式

- 優先使用能安全建立查詢的高階 API（ODM/ORM）（例如 Mongoose、Spring Data、Datastax 驅動程式模式）。
- 避免類似 `.eval()` 的功能，以及以不受信任的資料執行原始查詢。
- 在將任何原始運算式傳給資料庫之前，先加以清理與驗證。

#### 範例 — PyMongo 的安全用法

```python
from pymongo import MongoClient
client = MongoClient(uri, tls=True)
collection = client.mydb.users
if not isinstance(email_input, str):
    raise ValueError("Invalid email")
user = collection.find_one({"email": email_input})
```

### Java 範例

此範例搭配字串值，使用 Java 驅動程式的[相等篩選建構器](https://www.mongodb.com/docs/drivers/java/sync/current/builders/filters/)：

```java
MongoCollection<Document> collection = this.getCollection();
Bson expression = Filters.eq("borough", userInput);
FindIterable<Document> restaurants = collection.find(expression);
```

### 驗證與授權

- **啟用驗證**（不要在未驗證的情況下運行資料庫）。
- 使用**角色型存取控制（RBAC）**，對服務帳號採用最小權限。
- 為管理員／備份／唯讀／應用程式使用**不同的使用者**。
- 在支援時使用身分聯邦或短效憑證（例如 AWS IAM -> DynamoDB）。

更多資訊請參閱以下 Cheat Sheet：

[Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)

[Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)

### 網路與傳輸安全

- **將服務綁定到內部介面**，而不是 `0.0.0.0`。
- 使用**網路分段／私有子網路**與安全群組。
- 對驅動程式連線與管理主控台**強制使用 TLS**（傳輸中加密）。
- 關閉遠端管理，或將其限制在管理網路／VPN。

### 組態強化

- 變更預設連接埠，並停用範例／示範使用者。
- 關閉或限制會在伺服器上執行程式碼的功能，例如 [MongoDB 伺服器端 JavaScript](https://www.mongodb.com/docs/drivers/client-libraries-best-practices/#restrict-server-side-javascript-execution)。
- 在支援的情況下，要求內部複寫連線使用 TLS。

### 密碼與金鑰管理

- **不要**寫死資料庫憑證 — 請使用密碼管理服務（Vault、AWS Secrets Manager、Azure Key Vault）。
- 避免把憑證內建到容器映像檔中，或以環境變數形式出現在 CI 日誌裡。
- 定期輪替憑證，並盡可能使用臨時權杖。

### 日誌記錄、監控與稽核

- 啟用稽核日誌（連線嘗試、管理操作、驗證失敗）。
- 將日誌送到具防竄改能力的 SIEM。
- 對異常模式發出警示（查詢量暴增、慢查詢、大量資料匯出）。
- 監控可疑的指令（例如管理操作、`$where`、map-reduce 工作）。

### 備份與快照

- 對靜態與傳輸中的備份加密。
- 限制對備份儲存空間的存取。
- 依政策要求，清除備份中的個人識別資訊（PII）。
- 定期驗證還原程序。

## NoSQL 安全速查清單

- 啟用驗證與 RBAC
- 對用戶端與節點之間的通訊強制使用 TLS
- 將資料庫綁定到內部 IP／使用私有網路
- 使用最小權限的服務帳號
- 除非經過驗證，否則禁止由用戶端控制的查詢運算子
- 避免在伺服器上執行原始查詢／eval
- 將憑證存放在密碼管理服務並進行輪替
- 強化設定（停用不安全的預設值）
- 加密並保護備份
- 監控／稽核資料庫存取與管理操作
- 讓資料庫與驅動程式保持更新修補

## 該做與不該做

**該做**：

- 使用驅動程式的查詢物件，而不是組合查詢字串。
- 驗證並以允許清單限制使用者提供的欄位（欄位／鍵）。
- 限制管理介面，並要求管理員存取使用 MFA。
- 在 CI/CD 管線中自動化安全測試。

**不該做**：

- 將資料庫連接埠／管理主控台暴露在公開網際網路上。
- 接受用戶端傳來的原始 JSON 查詢，或對不受信任的字串使用 eval。
- 讓應用程式連線使用 root／管理員資料庫帳號。
- 僅依賴網路控管來保護寫得不好的查詢。

## 危險模式範例（簡述）

- 接受由用戶端控制的 `$where` 運算式，會在 MongoDB 內執行不受信任的 JavaScript，並可能消耗過多資源。請改用標準查詢運算子，並在不需要時[停用伺服器端腳本](https://www.mongodb.com/docs/drivers/client-libraries-best-practices/#restrict-server-side-javascript-execution)。
- 將使用者輸入串接到查詢語言字串或資料庫工具的 shell 指令中。
- 讓未啟用驗證的 MongoDB 監聽公開 IP。

## 參考資料

- [MongoDB: Security Checklist for Self-Managed Deployments](https://www.mongodb.com/docs/manual/administration/security-checklist/)
- [Amazon DynamoDB: Preventative Security Best Practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices-security-preventative.html)
- [WSTG - Testing for NoSQL Injection](https://github.com/OWASP/wstg/blob/master/document/11-Injection/02-NoSQL_Injection.md)
- [No SQL, No Injection?](https://arxiv.org/abs/1506.04082)
