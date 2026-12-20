# 應用程式日誌詞彙 Cheat Sheet

本文件提出一套用於記錄安全事件的標準詞彙。其目的是簡化監控與警示：假設開發人員會攔截錯誤並使用此詞彙記錄，只要針對這些詞彙設定監控與警示，就能改善監控與警示的成效。

## 概觀

IBM Security 每年委託 Ponemon Institute 針對全球各地的公司進行調查，蒐集與資安外洩、緩解及相關成本有關的資訊；其結果稱為《資料外洩成本報告》（Cost of a Data Breach Report）。

除了因外洩損失的數百萬美元之外，該報告還發現，識別一次外洩的**平均時間**仍持續徘徊在**約 200 天**。顯然，我們監控應用程式並對異常行為發出警示的能力，將能縮短我們識別與緩解針對應用程式之攻擊的時間。

![IBM Cost of Data Breach Report 2025](../assets/cost-of-breach-2025.png)

> [IBM Cost of a Data Breach Report 2025](https://www.ibm.com/forms/mkt-asset-31c90)，圖 4，第 12 頁

這套日誌記錄標準旨在定義特定的關鍵字，當它們在軟體中被一致地套用時，各團隊就能在所有應用程式中單純監控這些事件詞彙，並在遭受攻擊時迅速回應。

## 假設

- 可觀測性／SRE 團隊必須支持使用此標準，並鼓勵開發人員使用它
- 事件回應團隊必須能擷取這些資料，或提供一種讓其他監控團隊能傳送警示通知的方式（最好是以程式方式）。
- 架構師必須支持、採用並貢獻此標準
- 開發人員必須接納此標準並開始實作（這需要具備了解潛在攻擊的知識與意願，並在程式碼中攔截這些錯誤）。

## 入門

提醒一下，日誌記錄的目標是能針對特定的安全事件發出警示。當然，記錄這些事件的第一步是良好的錯誤處理，如果你沒有攔截事件，就沒有事件可以記錄。

### 識別事件

為了更了解安全事件日誌記錄，對威脅建模有良好的高階理解會有幫助，即使只是下列這種簡單的做法：

1. **可能出什麼問題？**

- 訂單：有人能代替他人下訂單嗎？
- 驗證：我能以別人的身分登入嗎？
- 授權：我能看到別人的帳號嗎？

2. **如果發生了會怎樣？**

- 訂單：我代替他人下了一筆訂單...寄到紐澤西一間廢棄的倉庫。糟了。
- 然後我在 4Chan 上炫耀這件事。
- 然後我把這件事告訴了紐約時報。

3. **誰可能有意這麼做？**

- 駭客的蓄意攻擊。
- 員工「測試」系統如何運作。
- 寫錯的 API 做了作者不打算做的事。

### 實作

某些語言有函式庫，可簡化在應用程式中採用這套日誌詞彙的工作：

- Python：[lucabello/owasp-logger](https://github.com/lucabello/owasp-logger)
- C#/.NET：[byteguard-hq/byteguard-security-logger](https://github.com/ByteGuard-HQ/byteguard-security-logger)
- Python / Java / Go / Node.js：[thatsjet/security_event_logger](https://github.com/thatsjet/security_event_logger)

## 格式

_注意：所有日期都應以 [ISO 8601](https://en.wikipedia.org/wiki/ISO_8601) 格式**並附上** UTC 偏移量記錄，以確保最大的可攜性_

```
{
    "datetime": "2021-01-01T01:01:01-0700",
    "appid": "foobar.netportal_auth",
    "event": "AUTHN_login_success:joebob1",
    "level": "INFO",
    "description": "User joebob1 login successfully",
    "useragent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_14_6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/78.0.3904.108 Safari/537.36",
    "source_ip": "165.225.50.94",
    "host_ip": "10.12.7.9",
    "hostname": "portalauth.foobar.com",
    "protocol": "https",
    "port": "440",
    "request_uri": "/api/v2/auth/",
    "request_method": "POST",
    "region": "AWS-US-WEST-2",
    "geo": "USA"
}
```

## 詞彙表

以下是應被擷取的各種事件類型。每種事件類型都有一個像是「authn」的前綴，以及可能為該事件納入的額外資料。

範例中僅包含完整日誌格式的一部分，但完整的事件日誌應遵循上方的格式。

**關於資料隱私的注意事項：**

事件類型之後記錄的所有欄位，都應視為選用。實作此日誌記錄方法的企業，應衡量所記錄欄位的價值，以及作為所記錄資料管理者的責任。例如：記錄使用者 IP 位址可能有助於偵測與回應，但與其他資料結合時，可能被視為個人可識別資訊，而受法規與刪除請求約束。

---

## 驗證 [AUTHN]

### authn_login_success[:userid]

**說明**
所有登入事件都應被記錄，包括成功的登入。

**等級：**
INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_login_success:joebob1",
    "level": "INFO",
    "description": "User joebob1 login successfully",
    ...
}
```

---

### authn_login_successafterfail[:userid,retries]

**說明**
使用者在先前失敗之後成功登入。

**等級：**
INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_login_successafterfail:joebob1,2",
    "level": "INFO",
    "description": "User joebob1 login successfully",
    ...
}
```

---

### authn_login_fail[:userid]

**說明**
所有登入事件都應被記錄，包括失敗的登入。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_login_fail:joebob1",
    "level": "WARN",
    "description": "User joebob1 login failed",
    ...
}
```

---

### authn_login_fail_max[:userid,maxlimit(int)]

**說明**
所有登入事件都應被記錄，包括失敗的登入。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_login_fail_max:joebob1,3",
    "level": "WARN",
    "description": "User joebob1 reached the login fail limit of 3",
    ...
}
```

---

### authn_login_lock[:userid,reason]

**說明**
當系統具有在 x 次重試或其他條件後鎖定帳號的功能時，鎖定事件應連同相關資料一併記錄。

**等級：**
WARN

**原因：**

- maxretries：已達重試次數上限
- suspicious：在該帳號上觀察到可疑活動
- customer：客戶要求鎖定其帳號
- other：其他

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_login_lock:joebob1,maxretries",
    "level": "WARN",
    "description": "User joebob1 login locked because maxretries exceeded",
    ...
}
```

---

### authn_password_change[:userid]

**說明**
每一次密碼變更都應被記錄，包括該變更所屬的 userid。

**等級：**
INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_password_change:joebob1",
    "level": "INFO",
    "description": "User joebob1 has successfully changed their password",
    ...
}
```

---

### authn_password_change_fail[:userid]

**說明**
變更密碼的嘗試失敗。也可能觸發其他事件，例如 `authn_login_lock`。

**等級：**
CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_password_change_fail:joebob1",
    "level": "CRITICAL",
    "description": "User joebob1 failed to change their password",
    ...
}
```

---

### authn_impossible_travel[:userid,region1,region2]

**說明**
當使用者從一個城市登入，隨即出現在另一個距離太遠、無法在合理時間內抵達的城市時，這通常代表可能發生帳號接管。

**等級：**: CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_impossible_travel:joebob1,US-OR,CN-SH",
    "level": "CRITICAL",
    "description": "User joebob1 has accessed the application in two distant cities at the same time",
    ...
}
```

---

### authn_token_created[:userid, entitlement(s)]

**說明**
為服務存取建立權杖時，應加以記錄

**等級：**: INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "aws.foobar.com",
    "event": "authn_token_created:app.foobarapi.prod,create,read,update",
    "level": "INFO",
    "description": "A token has been created for app.foobarapi.prod with create,read,update",
    ...
}
```

---

### authn_token_revoked[:userid,tokenid]

**說明**
針對指定帳號的權杖已被撤銷。

**等級：**: INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "aws.foobar.com",
    "event": "authn_token_revoked:app.foobarapi.prod,xyz-abc-123-gfk",
    "level": "INFO",
    "description": "Token ID: xyz-abc-123-gfk was revoked for user app.foobarapi.prod",
    ...
}
```

---

### authn_token_reuse[:userid,tokenid]

**說明**
有人嘗試重複使用先前已被撤銷的權杖。

**等級：**: CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "aws.foobar.com",
    "event": "authn_token_reuse:app.foobarapi.prod,xyz-abc-123-gfk",
    "level": "CRITICAL",
    "description": "User app.foobarapi.prod attempted to use token ID: xyz-abc-123-gfk which was previously revoked",
    ...
}
```

---

### authn_token_delete[:appid]

**說明**
刪除權杖時，應加以記錄

**等級：**: WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authn_token_delete:foobarapi",
    "level": "WARN",
    "description": "The token for foobarapi has been deleted",
    ...
}
```

---

## 授權 [AUTHZ]

---

### authz_fail[:userid,resource]

**說明**
有人嘗試存取未獲授權的資源

**等級：**: CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authz_fail:joebob1,resource",
    "level": "CRITICAL",
    "description": "User joebob1 attempted to access a resource without entitlement",
    ...
}
```

---

### authz_change[:userid,from,to]

**說明**
使用者或實體的權限已被變更

**等級：**: WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authz_change:joebob1,user,admin",
    "level": "WARN",
    "description": "User joebob1 access was changed from user to admin",
    ...
}
```

---

### authz_admin[:userid,event]

**說明**
特權使用者（例如管理員）的所有活動都應被記錄。

**等級：**: WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "authz_admin:joebob1,user_privilege_change",
    "level": "WARN",
    "description": "Administrator joebob1 has updated privileges of user foobarapi from user to admin",
    ...
}
```

---

## 加密／解密 [CRYPT]

### crypt_decrypt_fail[userid]

**說明**
執行加密與解密的失敗，可能只是系統錯誤，也可能與授權失敗有關，也就是使用者對相關資料缺乏權限。

**等級：**: WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "crypt_decrypt_fail:joebob1",
    "level": "WARN",
    "description": "User joebob1 was unable to perform decryption" + err,
    ...
}
```

---

### crypt_encrypt_fail[userid]

**說明**
執行加密與解密的失敗，可能只是系統錯誤，也可能與授權失敗有關，也就是使用者對相關資料缺乏權限。

**等級：**: WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "crypt_encrypt_fail:joebob1",
    "level": "WARN",
    "description": "User joebob1 was unable to perform encryption" + err,
    ...
}
```

---

## 過度使用 [EXCESS]

### excess_rate_limit_exceeded[userid,max]

**說明**
應建立預期的服務上限，並在超出時發出警示，即使只是為了管理成本與擴展規模。

**等級：**: WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "excess_rate_limit_exceeded:app.foobarapi.prod,100000",
    "level": "WARN",
    "description": "User app.foobarapi.prod has exceeded max:100000 requests",
    ...
}
```

---

### excess_sessions_exceeded[userid,max]

**說明**
當使用者超過允許的同時工作階段數量上限時，應加以記錄。異常偏高的同時工作階段數量，可能代表憑證共用或帳號接管。

**等級：**: WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "excess_sessions_exceeded:app.foobarapi.prod,5",
    "level": "WARN",
    "description": "User app.foobarapi.prod exceeded the max of 5 concurrent sessions",
    ...
}
```

---

## 檔案上傳 [UPLOAD]

### upload_complete[userid,filename,type]

**說明**
檔案上傳成功時，驗證流程的第一步是確認上傳已完成。

**等級：**: INFO

**範例：**

```
    {
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "upload_complete:joebob1,user_generated_content.png,PNG",
    "level": "INFO",
    "description": "User joebob1 has uploaded user_generated_content.png",
    ...
}
```

---

### upload_stored[filename,from,to]

**說明**
良好的檔案上傳驗證的其中一步，是移動／重新命名檔案，且在把內容提供回給終端使用者時，絕不在下載中參照原始檔名。無論是儲存在檔案系統還是區塊儲存中，都是如此。

**等級：**: INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "upload_stored:user_generated_content.png,kjsdhkrjhwijhsiuhdf000010202002",
    "level": "INFO",
    "description": "File user_generated_content.png was stored in the database with key abcdefghijk101010101",
    ...
}
```

---

### upload_validation[filename,(virusscan|imagemagick|...):(FAILED|incomplete|passed)]

**說明**
所有檔案上傳都應執行某種驗證，包括正確性（確實是 x 檔案類型）與安全性（不含病毒）。

**等級：**: INFO|CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "upload_validation:filename,virusscan:FAILED",
    "level": "CRITICAL",
    "description": "File user_generated_content.png FAILED virus scan and was purged",
    ...
}
```

---

### upload_delete[userid,fileid]

**說明**
因正常原因刪除檔案時，應加以記錄。

**等級：**: INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "upload_delete:joebob1,",
    "level": "INFO",
    "description": "User joebob1 has marked file abcdefghijk101010101 for deletion.",
    ...
}
```

---

## 輸入驗證 [INPUT]

### input_validation_fail:[(fieldone,fieldtwo...),userid]

**說明**
當伺服器端的輸入驗證失敗時，必定是因為 a) 客戶端未提供足夠的驗證，或 b) 客戶端驗證被繞過。無論哪種情況，這都是攻擊的機會，應盡快緩解。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "input_validation_fail:(zip,date_of_birth),joebob1",
    "level": "WARN",
    "description": "User joebob1 submitted data that failed validation.",
    ...
}
```

---

### input_validation_discrete_fail[:field,userid]

**說明**
當伺服器端針對離散選項清單（例如下拉式清單、單選按鈕）的值驗證失敗時，這強烈顯示有惡意活動，因為這代表客戶端程式碼已被竄改。

**等級：**
CRITICAL

**範例：**

```json
{
    "datetime": "2021-02-01T08:30:00-0500",
    "appid": "foobar.netportal_auth",
    "event": "input_validation_discrete_fail:country,joebob1",
    "level": "CRITICAL",
    "description": "User joebob1 submitted an invalid value for the 'country' field.",
    ...
}
```

---

## 惡意行為 [MALICIOUS]

### malicious_excess_404:[userid|IP,useragent]

**說明**
當使用者對不存在的檔案發出大量請求時，通常表示正在嘗試「強制瀏覽」（force-browse）可能存在的檔案，這往往是顯示惡意意圖的行為。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "malicious_excess404:123.456.789.101,M@l1c10us-Hax0rB0t0-v1",
    "level": "WARN",
    "description": "A user at 123.456.789.101 has generated a large number of 404 requests.",
    ...
}
```

---

### malicious_extraneous:[userid|IP,inputname,useragent]

**說明**
當使用者向後端處理常式提交非預期的資料時，可能代表正在探測輸入驗證錯誤。如果你的後端服務收到它不處理、也沒有對應輸入的資料，這就表示很可能是惡意濫用。

**等級：**
CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "malicious_extraneous:dr@evil.com,creditcardnum,Mozilla/5.0 (X11; Linux x86_64; rv:10.0) Gecko/20100101 Firefox/10.0",
    "level": "CRITICAL",
    "description": "User dr@evil.com included field creditcardnum in the request which is not handled by this service.",
    ...
}
```

---

### malicious_attack_tool:[userid|IP,toolname,useragent]

**說明**
當透過特徵碼或 user agent 識別出明顯的攻擊工具時，應加以記錄。

例如，「Nikto」工具預設會以類似 **_"Mozilla/5.00 (Nikto/2.1.6) (Evasions:None) (Test:Port Check)"_** 的字串留下其 user agent

**等級：**
CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "malicious_attack_tool:127.0.0.1,nikto,Mozilla/5.00 (Nikto/2.1.6) (Evasions:None) (Test:Port Check)",
    "level": "CRITICAL",
    "description": "Attack traffic indicating use of Nikto coming from 127.0.0.1",
    ...
}
```

---

### malicious_sqli:[userid|IP,parameter,ruleid,useragent]

**說明**
當請求輸入符合 SQL 注入（SQLi）特徵碼或啟發式規則時，請記錄該疑似嘗試。請在經過測試的政策下設定阻擋，並[針對應用程式調整誤報](https://github.com/coreruleset/coreruleset/blob/main/crs-setup.conf.example)；偵測到符合並不代表已被利用。無論偵測規則為何，都應使用[參數化查詢與其他主要的 SQL 注入防禦](SQL_Injection_Prevention_Cheat_Sheet.md#primary-defenses)。

_注意：記錄酬載（payload）很危險，可能導致日誌注入。建議記錄偵測規則 ID／類別與參數名稱，而不是記錄完整的酬載。_

**等級：**
CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "malicious_sqli:127.0.0.1,search,SQLI-UNION,Mozilla/5.0 (X11; Linux x86_64; rv:10.0) Gecko/20100101 Firefox/10.0",
    "level": "CRITICAL",
    "description": "Request from 127.0.0.1 contained a SQL injection pattern (rule SQLI-UNION) in parameter 'search'.",
    ...
}
```

---

### malicious_cors:[userid|IP,useragent,referer]

**說明**
當有來自未授權來源的嘗試時，當然應該加以阻擋，但也應盡可能記錄。即使我們阻擋了非法的跨來源請求，該請求被發出的這個事實，本身就可能是攻擊的跡象。

_注意：你知道嗎？「referer」這個字在原始的 HTTP 規格中拼錯了。正確的拼法應該是「referrer」，但最初的筆誤一直沿用至今，並在此刻意沿用。_

**等級：**
CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "malicious_cors:127.0.0.1,Mozilla/5.0 (X11; Linux x86_64; rv:10.0) Gecko/20100101 Firefox/10.0,attack.evil.com",
    "level": "CRITICAL",
    "description": "An illegal cross-origin request from 127.0.0.1 was referred from attack.evil.com"
    ...
}
```

---

### malicious_direct_reference:[userid|IP, useragent]

**說明**
針對驗證與授權的常見攻擊，是在沒有憑證或適當存取授權的情況下直接存取物件。未能防範此缺陷，曾是 OWASP Top Ten 的項目之一，稱為**不安全的直接物件參照**（Insecure Direct Object Reference）。假設你已正確防範此攻擊，記錄該嘗試對於識別惡意使用者仍有價值。

**等級：**
CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "malicious_direct_reference:joebob1, Mozilla/5.0 (X11; Linux x86_64; rv:10.0) Gecko/20100101 Firefox/10.0",
    "level": "CRITICAL",
    "description": "User joebob1 attempted to access an object to which they are not authorized",
    ...
}
```

---

### malicious_csrf:[userid|IP]

**說明**
當改變狀態的請求抵達時沒有有效的 anti-CSRF 權杖（或權杖、Origin 或 Referer 不符），這可能代表有跨站請求偽造的嘗試。請阻擋該請求並記錄該嘗試。關於權杖與 Origin/Referer 驗證的指引，請參閱 [OWASP 跨站請求偽造防護 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "malicious_csrf:joebob1",
    "level": "WARN",
    "description": "A state-changing request from joebob1 was missing a valid anti-CSRF token",
    ...
}
```

---

### malicious_csp_violation:[userid|IP,effective_directive,blocked_uri,useragent]

**說明**
當瀏覽器向你的回報端點回報 Content-Security-Policy 違規時，請記錄該違規。在 Report-Only 模式下，雜訊很多，因為瀏覽器擴充功能與被注入的第三方腳本會觸發無害的違規，因此適合使用 WARN；只有在你把強制模式下的阻擋視為攻擊訊號時，才升級為 CRITICAL。

_注意：CSP 回報欄位（例如 `document-uri`、`referrer` 與 `blocked-uri`）的值是 URL（請見 [W3C Content Security Policy Level 3](https://www.w3.org/TR/CSP3/#violation-events) 的違規回報定義），且經常包含完整 URL，其查詢字串中帶有工作階段或重設權杖。記錄之前請先移除查詢字串／片段，並優先記錄 effective-directive 與 blocked-uri（來源加路徑），而非完整的回報本文，以避免產生次要的敏感資料或日誌注入風險。_

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "malicious_csp_violation:203.0.113.7,script-src,https://foobar.com/dashboard,Mozilla/5.0",
    "level": "WARN",
    "description": "A CSP violation for directive script-src was reported by a browser at 203.0.113.7",
    ...
}
```

---

## MCP 伺服器 [MCP]

本節著重於在生產力應用程式內或企業層級使用 MCP 伺服器的相關疑慮。

---

### mcp_prompt_injection[:userid]

**說明**
當 MCP 客戶端或伺服器偵測到提示詞注入的跡象時（例如要求忽略系統／開發者訊息、嘗試覆寫工具政策、要求洩漏機密，或嘗試迫使工具呼叫超出預期任務），請阻擋或限制該動作，並記錄該事件以供調查。

_注意：避免記錄完整的提示詞／工具輸入輸出。建議記錄偵測類別或規則 ID、目標工具／伺服器，以及請求識別碼，以支援分流處理，而不會產生次要的敏感資料或日誌注入風險。_

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.cooldevapp_mcp_toolname",
    "event": "mcp_prompt_injection:joebob1",
    "level": "WARN",
    "description": "A possible prompt injection has occurred",
    ...
}
```

---

### mcp_resource_exhaustion[:userid]

**說明**
當 MCP 客戶端或伺服器偵測到意圖耗盡資源的請求模式時（例如異常龐大的提示詞、重複重試、工具呼叫迴圈，或其他導致過度 token 使用與成本的行為），請終止或限流該活動，並記錄該嘗試。

_注意：避免記錄完整的提示詞或工具輸入／輸出。建議記錄所量測的使用量（輸入／輸出 token 數）、政策門檻、請求識別碼，以及涉及的工具／模型。_

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.cooldevapp_mcp_toolname",
    "event": "mcp_resource_exhaustion:joebob1",
    "level": "WARN",
    "description": "Request blocked due to token budget overrun (tokens_in=18240, tokens_out=0, budget=8000)",
    ...
}
```

---

### mcp_tool_poisoning[:userid]

**說明**
當 MCP 客戶端或伺服器偵測到某個工具可能是惡意或遭竄改時（例如非預期的工具變更、簽章／雜湊驗證失敗、可疑的工具中繼資料，或來自驗證極少的代理／工具市集的工具），請阻擋或隔離該工具，並記錄該嘗試。

_注意：工具生態系與代理市集可能使第三方工具在驗證相對寬鬆的情況下快速擴散。強烈建議為核准的工具建立內部市集或雜湊允許清單。_

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.cooldevapp_mcp_toolname",
    "event": "mcp_tool_poisoning:joebob1",
    "level": "WARN",
    "description": "Tool execution blocked (tool=\"calendar_sync\", source=\"https://marketplace.example/tools/calendar_sync\", version=\"2.4.1\", signature=\"missing\", policy=\"allowlist_required\")",
    ...
}
```

---

## 權限變更 [PRIVILEGE]

本節著重於物件的權限變更，例如讀取／寫入／執行權限，或資料庫中物件的授權中繼資訊被變更。

對使用者／帳號的變更，則在使用者管理一節中說明。

---

### privilege_permissions_changed:[userid,file|object,fromlevel,tolevel]

**說明**
追蹤對受存取控制限制的物件的變更，可以發現未授權使用者試圖提升這些檔案權限的嘗試。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "permissions_changed:joebob1, /users/admin/some/important/path,0511,0777",
    "level": "WARN",
    "description": "User joebob1 changed permissions on /users/admin/some/important/path",
    ...
}
```

---

## 敏感資料變更 [DATA]

不需要對所有檔案的變更進行記錄或發出警示，但對於高度敏感的檔案或資料，監控並對變更發出警示很重要。

---

### sensitive_create:[userid,file|object]

**說明**
當新資料被建立並標記為敏感，或被放入存放敏感資料的目錄／資料表／儲存庫時，該建立動作應被記錄並定期審查。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sensitive_create:joebob1, /users/admin/some/important/path",
    "level": "WARN",
    "description": "User joebob1 created a new file in /users/admin/some/important/path",
    ...
}
```

---

### sensitive_read:[userid,file|object]

**說明**
所有標記為敏感，或放入存放敏感資料的目錄／資料表／儲存庫的資料，其存取都應被記錄並定期審查。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sensitive_read:joebob1, /users/admin/some/important/path",
    "level": "WARN",
    "description": "User joebob1 read file /users/admin/some/important/path",
    ...
}
```

---

### sensitive_update:[userid,file|object]

**說明**
所有標記為敏感，或放入存放敏感資料的目錄／資料表／儲存庫的資料，其更新都應被記錄並定期審查。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sensitive_update:joebob1, /users/admin/some/important/path",
    "level": "WARN",
    "description": "User joebob1 modified file /users/admin/some/important/path",
    ...
}
```

---

### sensitive_delete:[userid,file|object]

**說明**
記錄並定期審查敏感檔案與資料的刪除事件。請記錄動作與物件識別碼，但不要把敏感內容複製到日誌中。請依適用的[資訊保存要求（NIST SI-12）](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf#page=378)保存底層資料，然後在不再需要時，[安全地處置它與保留的副本（SI-12(3)）](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf#page=379)。刪除稽核紀錄請依[日誌保存與處置要求](Logging_Cheat_Sheet.md#disposal-of-logs)保存；記錄一個刪除事件本身，並不要求封存被刪除的檔案。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sensitive_delete:joebob1, /users/admin/some/important/path",
    "level": "WARN",
    "description": "User joebob1 deleted file /users/admin/some/important/path",
    ...
}
```

---

## 順序錯誤 [SEQUENCE]

也稱為**_商業邏輯攻擊_**（business logic attack）：如果系統預期使用者走特定的路徑，而有人嘗試跳過或改變該路徑的順序，可能代表惡意意圖。

---

### sequence_fail:[userid]

**說明**
當使用者亂序到達應用程式的某個部分時，可能代表蓄意濫用商業邏輯，應加以追蹤。

**等級：**
CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sequence_fail:joebob1",
    "level": "CRITICAL",
    "description": "User joebob1 has reached a part of the application out of the normal application flow.",
    ...
}
```

---

## 工作階段管理 [SESSION]

### session_created:[userid]

**說明**
建立新的已驗證工作階段時，可記錄該工作階段並監控其活動。

**等級：**
INFO

**範例：**

```
    {
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "session_created:joebob1",
    "level": "INFO",
    "description": "User joebob1 has started a new session",
    ...
}
```

---

### session_renewed:[userid]

**說明**
當使用者被警告工作階段即將到期／被撤銷，並選擇延長其工作階段時，該活動應被記錄。此外，如果相關系統包含高度機密的資料，延長工作階段可能需要額外的驗證。

**等級：**
INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "session_renewed:joebob1",
    "level": "INFO",
    "description": "User joebob1 was warned of expiring session and extended.",
    ...
}
```

---

### session_expired:[userid,reason]

**說明**
當工作階段到期時，特別是已驗證的工作階段或涉及敏感資料時，可記錄該工作階段到期，並附上說明性的資料。原因代碼可以是例如：logout、timeout、revoked 等。工作階段絕不應被刪除，而應在需要撤銷時使其到期。

**等級：**
INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "session_expired:joebob1,revoked",
    "level": "INFO",
    "description": "User joebob1 session expired due to administrator revocation.",
    ...
}
```

---

### session_logout:[userid]

**說明**
當使用者明確登出時（相對於逾時或管理員撤銷），可記錄該事件。對於區分使用者主動登出的系統，這是 `session_expired:[userid,logout]` 較明確的替代方案。請勿包含原始的工作階段 ID 或持有者權杖（bearer token）。如果需要工作階段關聯，請遵循[工作階段管理的日誌記錄指引](Session_Management_Cheat_Sheet.md#logging-sessions-life-cycle-monitoring-creation-usage-and-destruction-of-session-ids)。

**等級：**
INFO

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "session_logout:joebob1",
    "level": "INFO",
    "description": "User joebob1 logged out",
    ...
}
```

---

### session_use_after_expire:[userid]

**說明**
如果使用者嘗試以已到期的工作階段存取系統，記錄下來可能會有幫助，特別是與後續的登入失敗結合時。這可以識別出惡意使用者正嘗試工作階段劫持，或直接存取他人機器／瀏覽器的情況。

**等級：**
CRITICAL

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "session_use_after_expire:joebob1",
    "level": "CRITICAL",
    "description": "User joebob1 attempted access after session expired.",
    ...
}
```

---

## 系統事件 [SYS]

### sys_startup:[userid]

**說明**
系統首次啟動時，記錄啟動可能很有價值，即使該系統是無伺服器（serverless）或容器也一樣，特別是如果能記錄啟動該系統的使用者。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sys_startup:joebob1",
    "level": "WARN",
    "description": "User joebob1 spawned a new instance",
    ...
}
```

---

### sys_shutdown:[userid]

**說明**
系統關閉時，記錄該事件可能很有價值，即使該系統是無伺服器或容器也一樣，特別是如果能記錄啟動該系統的使用者。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sys_shutdown:joebob1",
    "level": "WARN",
    "description": "User joebob1 stopped this instance",
    ...
}
```

---

### sys_restart:[userid]

**說明**
系統重新啟動時，記錄該事件可能很有價值，即使該系統是無伺服器或容器也一樣，特別是如果能記錄啟動該系統的使用者。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sys_restart:joebob1",
    "level": "WARN",
    "description": "User joebob1 initiated a restart",
    ...
}
```

---

### sys_crash[:reason]

**說明**
如果能捕捉到導致系統當機的不穩定狀況，記錄該事件可能會有幫助，特別是在該事件由攻擊觸發的情況下。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sys_crash:outofmemory,
    "level": "WARN",
    "description": "The system crashed due to Out of Memory error.",
    ...
}
```

---

### sys_monitor_disabled:[userid,monitor]

**說明**
如果你的系統包含負責檔案完整性、資源、日誌記錄、病毒等的代理程式，那麼得知它們是否被停止，以及是誰停止的，特別有價值。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sys_monitor_disabled:joebob1,crowdstrike",
    "level": "WARN",
    "description": "User joebob1 has disabled CrowdStrike",
    ...
}
```

---

### sys_monitor_enabled:[userid,monitor]

**說明**
如果你的系統包含負責檔案完整性、資源、日誌記錄、病毒等的代理程式，那麼得知它們在被停止之後是否又重新啟動，以及是誰啟動的，特別有價值。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "sys_monitor_enabled:joebob1,crowdstrike",
    "level": "WARN",
    "description": "User joebob1 has enabled CrowdStrike",
    ...
}
```

---

## 使用者管理 [USER]

### user_created:[userid,newuserid,attributes[one,two,three]]

**說明**
建立新使用者時，記錄使用者建立事件的細節會有幫助，特別是在能以管理權限建立新使用者的情況下。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "user_created:joebob1,user1,admin:create,update,delete",
    "level": "WARN",
    "description": "User joebob1 created user1 with admin:create,update,delete privilege attributes",
    ...
}
```

---

### user_updated:[userid,onuserid,attributes[one,two,three]]

**說明**
更新使用者時，記錄使用者更新事件的細節會有幫助，特別是在能以管理權限更新使用者的情況下。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "user_updated:joebob1,user1,admin:create,update,delete",
    "level": "WARN",
    "description": "User joebob1 updated user1 with attributes admin:create,update,delete privilege attributes",
    ...
}
```

---

### user_archived:[userid,onuserid]

**說明**
除非有所要求，否則封存使用者永遠比刪除好。封存使用者時，記錄使用者封存事件的細節會有幫助。惡意使用者可能利用此功能對合法使用者造成服務阻斷。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "user_archived:joebob1,user1",
    "level": "WARN",
    "description": "User joebob1 archived user1",
    ...
}
```

---

### user_deleted:[userid,onuserid]

**說明**
除非有所要求，否則封存使用者永遠比刪除好。刪除使用者時，記錄使用者刪除事件的細節會有幫助。惡意使用者可能利用此功能對合法使用者造成服務阻斷。

**等級：**
WARN

**範例：**

```
{
    "datetime": "2019-01-01 00:00:00,000",
    "appid": "foobar.netportal_auth",
    "event": "user_deleted:joebob1,user1",
    "level": "WARN",
    "description": "User joebob1 has deleted user1",
    ...
}
```

---

## 排除項目

不該記錄什麼，與該記錄什麼同樣重要。私人或機密資訊、原始碼、金鑰、憑證等，絕不應被記錄。

關於應從日誌記錄中排除的項目的完整概述，請參閱 [OWASP 日誌記錄 Cheat Sheet](../cheatsheets/Logging_Cheat_Sheet.md#data-to-exclude)。

## 參考資料

- [RFC 5424: The Syslog Protocol](https://datatracker.ietf.org/doc/html/rfc5424.html)
- [NIST SP 800-92: Guide to Computer Security Log Management](https://csrc.nist.gov/pubs/sp/800/92/final)
