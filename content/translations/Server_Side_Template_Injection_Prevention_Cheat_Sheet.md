# 伺服器端範本注入防範 Cheat Sheet

## 簡介

當伺服器端範本引擎（template engine）把不受信任的輸入當成範本程式碼來求值，而不是當成資料來呈現時，就會發生伺服器端範本注入（Server-Side Template Injection，SSTI）（Common Weakness Enumeration [CWE-1336](https://cwe.mitre.org/data/definitions/1336.html)）。Jinja2、Twig 和 FreeMarker 等引擎都有自己的運算式語言，因此注入的語法會以引擎對應用程式物件的存取權限執行。依引擎及其設定的不同，影響範圍可從讀取敏感資料與檔案，一直到遠端程式碼執行。

不受信任的輸入會以三種方式進入範本程式碼：

- **輸入成為範本原始碼。** 不受信任的資料（例如請求參數、儲存的使用者內容或第三方檔案）被串接到範本字串中，即使是在像 `"Hello {{" + name + "}}"` 這樣的運算式內也一樣；或是被傳給字串轉範本的 API，例如 Jinja2 的 `from_string()` 或 Flask 的 `render_template_string()`。
- **範本把輸入當成程式碼求值。** 固定的範本把某個值傳給會將字串解析為範本程式碼的功能，例如 FreeMarker 的 `?interpret` 與 `?eval` 內建函式，或 Twig 的 `template_from_string()` 函式。
- **輸入決定使用哪個範本。** 使用者輸入選擇了範本名稱、路徑或引入（include）目標，這可能讓引擎載入不該載入的檔案。

不要試圖從輸入中過濾範本語法。不同引擎與情境的語法各不相同，因此黑名單會漏掉攻擊酬載（payload）。

本 cheat sheet 涵蓋的是預防措施。若要測試執行中的應用程式，請使用 [OWASP Web Security Testing Guide (WSTG-INJT-07)](https://wstg.owasp.org/latest/11-Injection/07-Server-side_Template_Injection/)。

## 預防

### 把範本視為程式碼

將範本與應用程式原始碼放在一起，像審查程式碼一樣審查範本的變更，並且絕不使用不受信任的資料來建構範本。也不要讓不受信任的資料決定範本名稱、路徑或引入目標：請在伺服器端把使用者的選擇對應到固定的範本名稱清單。如果使用者必須自行編寫範本，請遵循下方「使用者提供的範本」一節。

### 只把不受信任的輸入當成資料傳入

呈現固定的範本，並把使用者的值當成具名變數傳入，就像參數化查詢（parameterized query）讓資料遠離 SQL 一樣。

### 讓呈現情境（render context）保持最小

範本可以讀取其呈現情境中的所有內容，而且依引擎而定，還能呼叫您所傳入物件上的方法。只傳入範本需要的值。不要傳入機密、設定、服務用戶端，或其方法具有副作用的物件。這會限制被注入的範本能觸及的範圍，但無法阻止未啟用沙箱（sandbox）的引擎執行程式碼。

### 優先選用功能最弱的引擎

除非確實需要更多功能，否則請選擇[限制運算式、函式呼叫或命令能力](https://cwe.mitre.org/data/definitions/1336.html#Potential_Mitigations)的引擎，例如 Mustache 這類無邏輯（logic-less）引擎。您所註冊的自訂輔助函式（helper）與 lambda 仍然會以應用程式程式碼的身分執行。

### 保持輸出跳脫（escaping）開啟

自動跳脫有助於防止 HTML 輸出中的[跨站腳本攻擊](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)。但它無法防止 SSTI，因為跳脫作用於範本所輸出的值，而不是引擎已經解析過的範本程式碼。請保持啟用，並且絕不要把不受信任的值標記為安全。

### 找出有弱點的範本程式碼

- 盤點應用程式呈現範本的每一個地方，包括電子郵件與通知內文、PDF 與報表產生、大型語言模型的提示詞（prompt），以及每個允許使用者建立或編輯範本的功能。將第三方檔案中附帶的範本視為不是您自己撰寫的範本。
- 搜尋字串轉範本的 API 與功能，例如 Jinja2 的 `from_string()`、Flask 的 `render_template_string()`、Twig 的 `createTemplate()` 與 `template_from_string()`，以及 FreeMarker 的 `Template` 建構子與 `?interpret`、`?eval` 內建函式。也要搜尋依輸入建構範本原始碼或範本名稱的程式碼。
- 對每個呼叫位置，確認不受信任的資料只會進入呈現變數，且沒有任何範本把它傳給會將字串當成程式碼求值的功能。

## 引擎設定

框架可能會改變引擎的預設值，因此請檢查應用程式中實際生效的設定。至於其他引擎，請查閱其文件中關於不受信任範本的限制。

| 引擎 | 對不受信任範本的限制 |
| --- | --- |
| Jinja2 | 使用 [`SandboxedEnvironment`](https://jinja.palletsprojects.com/en/stable/sandbox/)，或使用 `ImmutableSandboxedEnvironment` 以同時阻止對清單、集合與字典的修改。可透過覆寫 `is_safe_attribute()` 進一步限制屬性，並用 `unsafe()` 裝飾危險的方法。 |
| Twig | Twig 把範本視為受信任的程式碼，因此其[沙箱](https://twig.symfony.com/doc/3.x/sandbox.html)是對付不受信任作者的唯一邊界。請為沙箱提供獨立的環境，以及嚴格的 `SecurityPolicy`，以允許清單的方式列出範本可使用的標籤、過濾器、函式、測試、方法與屬性。`Sandbox` 類別需要 Twig 3.29 或更新版本。在沙箱化的範本中，絕不要允許 [`template_from_string()`](https://twig.symfony.com/doc/3.x/functions/template_from_string.html)。 |
| FreeMarker | 請遵循[關於上傳範本的 FAQ](https://freemarker.apache.org/docs/app_faq.html#faq_template_uploading_security)：將 `?new` 的類別解析器設為 `ALLOWS_NOTHING_RESOLVER`，而不是 `SAFER_RESOLVER`；保持 `?api` 停用（預設值）；以 `SimpleObjectWrapper` 或 `WhitelistMemberAccessPolicy` 限制成員存取；停用 DOM 節點包裝；並使用只載入核准檔案的範本載入器。 |

## 使用者提供的範本

有些產品在設計上就讓使用者編寫範本，例如電子郵件編輯器、內容管理系統的佈景主題，以及報表設計工具。請把這視為會執行使用者所寫程式碼的特權功能：

- 將範本編輯限制在已授權的角色，並記錄範本的變更以供稽核。
- 使用上表中引擎的沙箱或受限設定來呈現，並保持引擎為最新版本。
- 只註冊在範本作者選擇任何引數下呼叫都安全的過濾器、函式與全域變數。一旦您自己的程式碼被呼叫，沙箱就不會限制它的行為。
- 控制沙箱無法涵蓋的部分。正如 [Twig 的文件所說明](https://twig.symfony.com/doc/3.x/sandbox.html#what-the-sandbox-does-not-protect-against)，沙箱不會限制 CPU 或記憶體使用量，也不會讓呈現的輸出變得安全，Jinja2 與 FreeMarker 對於資源也有相同的警告。請將輸出視為不受信任，並在隔離的行程或容器中呈現，設定時間與記憶體限制、不放置機密，並限制網路存取。

## 參考資料

- [CWE-1336: Improper Neutralization of Special Elements Used in a Template Engine](https://cwe.mitre.org/data/definitions/1336.html)
- [Twig Documentation: Twig Sandbox](https://twig.symfony.com/doc/3.x/sandbox.html)
- [Apache FreeMarker FAQ: Can I allow users to upload templates?](https://freemarker.apache.org/docs/app_faq.html#faq_template_uploading_security)
