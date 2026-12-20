---
title_zh: Ruby on Rails 安全
category: frameworks
level: 入門
summary: Rails 開發者常見的安全設定與陷阱：注入、XSS、Session、CSRF、重新導向與機密檔案。
---

## 一句話重點

Rails 預設有不少防護，但多個便利功能一用錯就會出洞。

## 白話解釋

Rails 像一輛已經幫你裝好安全帶與氣囊的車：資料庫查詢、頁面輸出、CSRF 等基本防護，預設就替你處理。但如果你拆掉安全帶（例如用 `raw` 或 `html_safe` 輸出內容）、把方向盤交給陌生人（把使用者輸入丟進 `eval`、`system` 或 `render`），車子再安全也沒用。

這份文件針對 Rails 開發者整理基礎安全提示，補充 Rails 官方安全指南。內容涵蓋指令注入、SQL 注入、XSS、Session、驗證、IDOR、CSRF、重新導向、動態渲染路徑、CORS、安全標頭、商業邏輯、攻擊面、敏感檔案、加密以及更新依賴套件。

重點在「預設安全，但別自己繞過」，並用 Brakeman 這類工具自動檢查。

## 核心觀念

- **指令注入**：`eval`、`system`、反引號、`exec`、`spawn`、`IO.popen`、`open("| ...")` 等都很危險；盡量避免，必要時用允許清單並嚴格驗證。
- **SQL 注入**：不要用字串拼接 `where("name like '" + name + "'")`；改用 `where("name like ?", ...)`，LIKE 可搭配 `sanitize_sql_like`。
- **XSS**：預設會跳脫；`raw`、`<%==`、`html_safe` 都會繞過保護。需要豐富文字時可用 Markdown，搭配 CSP；`sanitize` 方法被發現多次有缺陷，不是完整解法。`link_to` 不檢查網址協定，要自行限制 `http`／`https`。
- **Session**：預設是 Cookie 儲存，伺服器端不會過期，可能被重放；敏感資訊別放 session，建議改用資料庫儲存（`active_record_store`）。
- **驗證**：正式環境設定 `config.force_ssl = true`；Rails 8 有內建驗證產生器，Devise 是另一選擇；可用 zxcvbn 強化密碼強度。只用 token 驗證時不需 CSRF 保護，但同時用 Cookie 的路徑仍須保護。
- **IDOR**：Rails 沒有內建的物件授權；用控制器邏輯，或 cancancan、pundit 等資源式授權函式庫。
- **CSRF**：確認 `protect_from_forgery` 啟用，例外要有意識地審查；預設不保護 GET。
- **重新導向**：用 `url_from` 驗證並提供預設值；不要用 `URI.parse(...).path` 當驗證；避免 `redirect_to params[:to]`；改用固定對照表。
- **動態渲染路徑**：不要讓使用者輸入決定要 render 哪個模板。
- **安全標頭與 CORS**：用 `default_headers` 設定，HSTS 由 `force_ssl` 處理；CORS 用 `rack-cors` 的來源允許清單。
- **攻擊面**：留意 `routes.rb`，不要使用萬用路由 `:controller(/:action...)`。
- **敏感檔案**：`config/master.key`、`config/credentials/*.key`、`database.yml` 不可提交到版本庫，金鑰改由密碼庫或部署平台提供。
- **加密與密碼雜湊**：不要自己寫加密；Devise 預設 bcrypt，目前範本成本為 12（舊專案可能是 10）。
- **依賴更新流程**：定期（月／季）更新、每週評估重大漏洞、必要時緊急更新。
- **工具**：Brakeman、bearer、依賴掃描、Gauntlt、dawnscanner。

## 實際例子

情境：商品列表用名稱搜尋。

```ruby
# ❌ 不安全：字串拼接，可被 SQL 注入
Project.where("name like '" + params[:name] + "'")

# ✅ 安全：參數化，並跳脫 LIKE 的特殊字元
Project.where("name like ?", "%#{ActiveRecord::Base.sanitize_sql_like(params[:name])}%")
```

另一個例子是「登入後導回原頁面」功能：

```ruby
# ❌ 不安全：可被導向釣魚網站，甚至構造 javascript: 協定
redirect_to params[:to]

# ✅ 較安全：驗證是否為本站，並提供預設值
redirect_to url_from(params[:url]) || "/"
```

## 自我檢查清單

- [ ] 程式裡是否有 `eval`、`system`、反引號等把使用者輸入送進指令的地方？
- [ ] 所有 `where`、`find_by_sql` 是否使用參數化而非字串拼接？
- [ ] 專案中 `raw`、`html_safe`、`<%==` 的使用處是否都有必要？
- [ ] `link_to` 使用使用者網址時，是否限制協定？
- [ ] 正式環境是否 `config.force_ssl = true`？
- [ ] `ApplicationController` 是否啟用 `protect_from_forgery`，例外是否有審查？
- [ ] 是否有控制器級或函式庫（pundit／cancancan）授權，防止存取他人資料？
- [ ] `redirect_to` 是否避免直接使用使用者輸入？
- [ ] `master.key` 與 `credentials/*.key` 是否沒有被提交到版本庫？
- [ ] 是否定期更新 Rails 與 gem，並以 Brakeman 掃描？

## 常見誤解

- **誤解**：`html_safe` 的意思是讓字串變安全。
  **事實**：它只是宣告「這段已確定安全，不需跳脫」，用在不可信內容上反而會造成 XSS。
- **誤解**：Rails 有 CSRF 保護，所以所有請求都安全。
  **事實**：預設不保護 GET，例外也可能被誤加；使用 Cookie 驗證的路徑仍須保護。
- **誤解**：加密過的 credentials 檔案連同金鑰一起放進版本庫也沒關係。
  **事實**：加密檔可以提交，但金鑰檔不可以。

## 延伸閱讀

- [SQL 注入防禦](SQL_Injection_Prevention_Cheat_Sheet.md)
- [跨站腳本防禦（XSS）](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [跨站請求偽造防禦（CSRF）](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [不安全的直接物件參考防禦](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)
- [未驗證的重新導向與轉送](Unvalidated_Redirects_and_Forwards_Cheat_Sheet.md)
- [密碼儲存](Password_Storage_Cheat_Sheet.md)
