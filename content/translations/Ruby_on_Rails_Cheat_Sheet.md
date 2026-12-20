# Ruby on Rails Cheat Sheet

## 簡介

本 *Cheatsheet* 旨在為開發人員提供快速、基本的 Ruby on Rails 安全小訣竅。它補充、擴充或強調 Rails 核心團隊所提供的 [Rails 安全指南](https://guides.rubyonrails.org/security.html)中提到的重點。

Rails 框架讓開發人員免於許多繁瑣的工作，並提供方法讓複雜的任務能快速且輕鬆地完成。新手開發人員，也就是不熟悉 Rails 內部運作的人，可能需要一組基本的指引來保護其應用程式的基礎面向。本文件的目的就是成為那份指引。

## 項目

### 指令注入

Ruby 提供了一個稱為「eval」的函式，它會根據字串動態建構新的 Ruby 程式碼。它也有多種呼叫系統指令的方式。

``` ruby
eval("ruby code here")
system("os command here")
`ls -al /` # (backticks contain os command)
exec("os command here")
spawn("os command here")
open("| os command here")
Process.exec("os command here")
Process.spawn("os command here")
IO.binread("| os command here")
IO.binwrite("| os command here", "foo")
IO.foreach("| os command here") {}
IO.popen("os command here")
IO.read("| os command here")
IO.readlines("| os command here")
IO.write("| os command here", "foo")
```

雖然這些指令的威力相當好用，但在以 Rails 為基礎的應用程式中使用它們時，必須格外小心。通常，這只是個壞主意。如有必要，應使用可能值的允許清單（allow-list），並盡可能徹底地驗證任何輸入。

[Rails](https://guides.rubyonrails.org/security.html#command-line-injection) 與 [OWASP](https://owasp.org/www-community/attacks/Command_Injection) 的指南都有關於指令注入的進一步資訊。

### SQL 注入

Ruby on Rails 常與稱為 ActiveRecord 的 ORM 搭配使用，不過它很有彈性，也可以搭配其他資料來源。通常非常簡單的 Rails 應用程式會使用 Rails 模型上的方法查詢資料。許多使用情境開箱即用就能防範 SQL 注入。然而，仍然有可能寫出允許 SQL 注入的程式碼。

``` ruby
name = params[:name]
@projects = Project.where("name like '" + name + "'");
```

這段陳述式可被注入，因為 name 參數沒有被跳脫（escape）。

以下是建構這類陳述式的慣用寫法：

``` ruby
@projects = Project.where("name like ?", "%#{ActiveRecord::Base.sanitize_sql_like(params[:name])}%")
```

請小心，不要根據使用者可控的輸入來建構 SQL 陳述式。更貼近實際且更詳細的範例清單在此：[rails-sqli.org](https://rails-sqli.org)。OWASP 有關於 [SQL 注入](https://owasp.org/www-community/attacks/SQL_Injection)的大量資訊。

### 跨站腳本攻擊（XSS）

預設情況下，對 XSS 的防護是內建的預設行為。當字串資料顯示在視圖（view）中時，會在送回瀏覽器之前先被跳脫。這很有幫助，但開發人員常在一些情況下繞過這項防護，例如為了啟用富文字編輯。如果你想把變數連同標籤原封不動地傳給前端，很容易會在你的 .erb 檔案（ruby 標記）中這樣寫。

``` ruby
# Wrong! Do not do this!
<%= raw @product.name %>

# Wrong! Do not do this!
<%== @product.name %>

# Wrong! Do not do this!
<%= @product.name.html_safe %>
```

遺憾的是，任何使用 `raw`、`html_safe` 或類似方式的欄位，都會是潛在的 XSS 目標。請注意，對於 `html_safe()` 也存在廣泛的誤解。

[這篇文章](https://stackoverflow.com/questions/4251284/raw-vs-html-safe-vs-h-to-unescape-html)詳細描述了底層的 SafeBuffer 機制。其他改變字串輸出準備方式的標籤，也可能引入類似的問題。

String 的 `html_safe` 方法命名有些令人困惑。它的意思是我們確定該字串的內容可以不經跳脫就安全地包含在 HTML 中。**這個方法本身就是不安全的！**

如果你必須接受來自使用者的 HTML 內容，請考慮在應用程式中使用標記語言來處理富文字（例如：Markdown 與 textile），並禁止 HTML 標籤。這有助於確保所接受的輸入不包含可能是惡意的 HTML 內容。

如果你無法限制使用者輸入 HTML，請考慮實作內容安全政策（content security policy）來禁止執行任何 JavaScript。最後，可考慮使用 `#sanitize` 方法，它讓你列出允許的標籤。請小心，這個方法已多次被證實有缺陷，永遠不會是完整的解決方案。

使用者可控的連結目的地，除了 HTML 跳脫之外，還需要驗證 URL：

``` ruby
<%= link_to "Personal Website", @user.website %>
```

如果 `@user.website` 包含 `javascript:` URL，點擊所產生的連結就可能執行腳本：

``` html
<a href="javascript:alert('Haxored')">Personal Website</a>
```

[`link_to`](https://api.rubyonrails.org/classes/ActionView/Helpers/UrlHelper.html#method-i-link_to) 並不會強制執行 URL scheme 的允許清單。在呈現個人網站 URL 之前，請先驗證它們，只允許 `https` 或 `http`，並保留 HTML 屬性跳脫。關於 URL 驗證與編碼的要求，請參閱 [XSS 防護規則](Cross_Site_Scripting_Prevention_Cheat_Sheet.md#xss-prevention-rules-summary)。不要使用 `html_safe` 來繞過跳脫。

嚴格的內容安全政策還能額外[阻擋 `javascript:` 導覽](https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Schemes/javascript#description)，但它不能取代 URL 驗證。

[Brakeman 掃描器](https://github.com/presidentbeef/brakeman)有助於找出 Rails 應用程式中的 XSS 問題。

OWASP 在一個頂層頁面中提供了更多關於 XSS 的一般資訊：[跨站腳本攻擊（XSS）](https://owasp.org/www-community/attacks/xss/)。

### 工作階段

預設情況下，Ruby on Rails 使用以 Cookie 為基礎的工作階段儲存。這代表除非你改變某些設定，否則工作階段在伺服器上不會過期。這意味著某些預設的應用程式可能易受重放攻擊（replay attack）。這也意味著絕對不應把敏感資訊放進工作階段中。

最佳實務是使用以資料庫為基礎的工作階段，幸運的是，這在 Rails 中非常容易：

``` ruby
Project::Application.config.session_store :active_record_store
```

另有一份[工作階段管理 Cheat Sheet](Session_Management_Cheat_Sheet.md)。

### 驗證

如同所有敏感資料，請先在設定中啟用 TLS，以確保驗證的安全：

``` ruby
# config/environments/production.rb
# Force all access to the app over SSL, use Strict-Transport-Security,
# and use secure cookies
config.force_ssl = true
```

請如上所示，取消註解設定中的第 3 行。

Rails 8.0 引入了內建的[驗證產生器](https://guides.rubyonrails.org/security.html#authentication)，提供基本的驗證與密碼重設功能。它是一個起點，必須依應用程式調整，包括實作其註冊流程。Devise 等函式庫仍是另一種選擇。

以下範例使用 Devise gem。

使用下列方式安裝：

```bash
gem 'devise'
```

然後將其安裝到使用者模型：

```bash
rails generate devise:install
```

接著，在 routes 中指定哪些資源（路由）需要經過驗證才能存取：

``` ruby
Rails.application.routes.draw do
  authenticate :user do
    resources :something do  # these resource require authentication
      ...
    end
  end

  devise_for :users # sign-up/-in/out routes

  root to: 'static#home' # no authentication required
end
```

若要強制密碼複雜度，可以使用 [zxcvbn gem](https://github.com/bitzesty/devise_zxcvbn)。以它設定你的使用者模型：

``` ruby
class User < ApplicationRecord
  devise :database_authenticatable,
    # other devise features, then
    :zxcvbnable
end
```

並設定所需的密碼複雜度：

``` ruby
# in config/initializers/devise.rb
Devise.setup do |config|
  # zxcvbn score for devise
  config.min_password_score = 4 # complexity score here.
  ...
```

你可以試試[這個 PoC](https://github.com/qutorial/revise) 以進一步了解。

接下來，[omniauth gem](https://github.com/omniauth/omniauth) 允許多種驗證策略。使用它可以設定與 Facebook、LDAP 及許多其他提供者的安全驗證。請閱讀[這裡](https://github.com/omniauth/omniauth#integrating-omniauth-into-your-application)。

#### 權杖驗證

Devise 通常使用 Cookie 進行驗證。

如果希望改用權杖驗證，可以使用 [devise_token_auth](https://github.com/lynndylanhurley/devise_token_auth) 這個 gem 來實作。

它支援多種前端技術，例如 angular2-token。

這個 gem 的設定方式與 devise gem 本身類似。它同時需要 omniauth 作為相依套件。

```bash
# token-based authentication
gem 'devise_token_auth'
gem 'omniauth'
```

然後定義一個路由：

```ruby
mount_devise_token_auth_for 'User', at: 'auth'
```

並相應地修改 User 模型。

這些動作可以用一個指令完成：

```bash
rails g devise_token_auth:install [USER_CLASS] [MOUNT_PATH]
```

你可能需要編輯所產生的 migration，依你的使用情境避免不必要的欄位及／或欄位重複。

注意：當你只使用權杖驗證時，控制器中就不再需要 [CSRF](https://owasp.org/www-community/attacks/csrf) 防護。如果你同時使用兩種方式：Cookie 與權杖，則以 Cookie 進行驗證的路徑仍必須防範偽造！

另有一份[驗證 Cheat Sheet](Authentication_Cheat_Sheet.md)。

### 不安全的直接物件參照或強制瀏覽

預設情況下，Ruby on Rails 應用程式使用 RESTful 的 URI 結構。這代表路徑通常直覺且容易猜測。為了防止使用者嘗試存取或修改屬於其他使用者的資料，必須明確地控制各個動作。在標準的 Rails 應用程式中，並沒有這種內建的防護。可以在控制器層級手動完成。

也可以（而且可能是建議的做法）考慮使用以資源為基礎的存取控制函式庫，例如 [cancancan](https://github.com/CanCanCommunity/cancancan)（cancan 的替代品）或 [pundit](https://github.com/varvet/pundit)。這能確保對資料庫物件的所有操作，都由應用程式的商業邏輯授權。

關於這類弱點的更一般資訊，請見 [OWASP Top 10:2025 A01 Broken Access Control](https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/) 與[不安全的直接物件參照防護 Cheat Sheet](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)。

### CSRF（跨站請求偽造）

Ruby on Rails 對 CSRF 權杖有專門的內建支援。若要啟用它，或確認它已啟用，請找到基底的 `ApplicationController`，並尋找類似下列的指令：

``` ruby
class ApplicationController < ActionController::Base
  protect_from_forgery
```

請注意，這類控制的語法包含新增例外的方式。例外對 API 或其他原因可能有用，但應該加以審查並有意識地納入。在下面的範例中，Rails 的 ProjectController 不會對 show 方法提供 [CSRF](https://owasp.org/www-community/attacks/csrf) 防護。

``` ruby
class ProjectController < ApplicationController
  protect_from_forgery except: :show
```

另請注意，預設情況下 Rails 不會對任何 HTTP `GET` 請求提供 CSRF 防護。

**注意：** 如果你只使用權杖驗證，就不需要像這樣在控制器中防範 CSRF。如果某些路徑使用以 Cookie 為基礎的驗證，則這些路徑仍需要該防護。

OWASP 有一個頂層頁面介紹[跨站請求偽造（CSRF）](https://owasp.org/www-community/attacks/csrf)。

### 重新導向與轉送

網頁應用程式經常需要能依客戶端提供的資料，動態地重新導向使用者。更明確地說，動態重新導向通常是由客戶端在對應用程式的請求中，於某個參數內包含一個 URL。應用程式收到之後，會將使用者重新導向到請求中指定的 URL。

例如：

`http://www.example.com/redirect?url=http://www.example_commerce_site.com/checkout`

上述請求會將使用者重新導向到 `http://www.example.com/checkout`。與這項功能相關的安全疑慮，是被利用組織的可信任品牌來對使用者進行釣魚，誘騙他們造訪惡意網站，在我們的例子中就是 `badhacker.com`。

範例：

`http://www.example.com/redirect?url=http://badhacker.com`

對於必須停留在應用程式內的重新導向，請使用 Rails 的 [`url_from`](https://api.rubyonrails.org/v8.1.3.1/classes/ActionController/Redirecting.html#method-i-url_from)，依請求主機驗證目的地，並提供固定的後備值：

```ruby
redirect_to url_from(params[:url]) || "/"
```

不要把 `URI.parse(value).path` 當作重新導向驗證：`https://trusted.example//evil.example/path` 的路徑是 `//evil.example/path`，這是一個協定相對（protocol-relative）的外部目的地。請保持 Rails 的開放式重新導向（open-redirect）防護啟用；如果應用程式需要特定的目的地，請改用應用程式自行定義的允許清單。

如果一定要用正規表示式比對使用者輸入與核准的網站或 TLD 清單，使用 `URI.parse()` 這類函式庫取得主機，再將主機值拿去比對正規表示式模式是合理的。這些正規表示式至少必須有錨點（anchor），否則攻擊者繞過驗證常式的機率會更高。

範例：

``` ruby
require 'uri'
host = URI.parse("#{params[:url]}").host
# this can be vulnerable to javascript://trusted.com/%0Aalert(0)
# so check .scheme and .port too
validation_routine(host) if host
def validation_routine(host)
  # Validation routine where we use  \A and \z as anchors *not* ^ and $
  # you could also check the host value against an allowlist
end
```

另外，盲目地重新導向到使用者輸入的參數，也可能導致 XSS。

範例程式碼：

``` ruby
redirect_to params[:to]
```

會產生這個 URL：

`http://example.com/redirect?to[status]=200&to[protocol]=javascript:alert(0)//`

這類弱點顯而易見的修正方式，是限制為特定的頂級網域（TLD）、以靜態方式定義特定網站，或將一個鍵對應到它的值。

範例程式碼：

``` ruby
ACCEPTABLE_URLS = {
  'our_app_1' => "https://www.example_commerce_site.com/checkout",
  'our_app_2' => "https://www.example_user_site.com/change_settings"
}
```

會產生這個 URL：

`http://www.example.com/redirect?url=our_app_1`

重新導向處理程式碼：

``` ruby
def redirect
  url = ACCEPTABLE_URLS["#{params[:url]}"]
  redirect_to url if url
end
```

另有更一般的 OWASP 資源介紹[未驗證的重新導向與轉送](Unvalidated_Redirects_and_Forwards_Cheat_Sheet.md)。

### 動態轉譯路徑

在 Rails 中，控制器動作與視圖可以透過呼叫 `render` 方法，動態決定要轉譯哪個視圖或局部視圖（partial）。如果使用者輸入被用在範本名稱中或用來決定範本名稱，攻擊者就可能使應用程式轉譯任意視圖，例如管理頁面。

使用使用者輸入來決定要轉譯哪個視圖時，應格外小心。如果可能，請避免在視圖的名稱或路徑中使用任何使用者輸入。

### 跨來源資源共用

偶爾會需要與另一個網域共用資源。例如，透過 AJAX 請求將資料傳送到另一個網域的檔案上傳功能。在這些情況下，必須處理網頁瀏覽器所遵循的同源規則。符合 HTML5 標準的現代瀏覽器允許這件事發生，但要做到這點，必須採取幾項預防措施。

使用非標準的 HTTP 構造時（例如非典型的 Content-Type 標頭），適用下列規定：

接收端網站應只列出允許發出這類請求的網域，並在對 `OPTIONS` 請求與 `POST` 請求的回應中都設定 `Access-Control-Allow-Origin` 標頭。這是因為會先送出 OPTIONS 請求，以判斷遠端或接收端網站是否允許發出請求的網域。接著會送出第二個請求，也就是 `POST` 請求。同樣地，必須設定該標頭，交易才會顯示為成功。

使用標準 HTTP 構造時：

*請求會被送出，瀏覽器在收到回應時，會檢查回應標頭，以判斷該回應是否可以且應該被處理。*

Rails 中的允許清單：

**Gemfile：**

```bash
gem 'rack-cors', :require => 'rack/cors'
```

**config/application.rb：**

```ruby
module Sample
  class Application < Rails::Application
    config.middleware.use Rack::Cors do
      allow do
        origins 'someserver.example.com'
        resource %r{/users/\d+.json},
        :headers => ['Origin', 'Accept', 'Content-Type'],
        :methods => [:post, :get]
      end
    end
  end
end
```

### 與安全相關的標頭

要設定標頭值，只需在你的控制器內（通常在 before/after_filter 中）把 response.headers 物件當作雜湊（hash）來存取。

```ruby
response.headers['X-header-name'] = 'value'
```

Rails 提供了 `default_headers` 功能，會自動套用所提供的值。這在幾乎所有情況下，對大多數標頭都適用。

```ruby
ActionDispatch::Response.default_headers = {
  'X-Frame-Options' => 'SAMEORIGIN',
  'X-Content-Type-Options' => 'nosniff',
  'X-XSS-Protection' => '0'
}
```

[Strict transport security](https://owasp.org/www-project-secure-headers/#headers-link) 是個特例，它是在環境檔案（例如 `production.rb`）中設定的

```ruby
config.force_ssl = true
```

對於不使用最新版本的人，有一個函式庫（[secure_headers](https://github.com/twitter/secureheaders)）可達到相同的行為，並提供內容安全政策的抽象化。它會根據使用者代理（user agent）自動套用邏輯，產生簡潔的標頭集合。

### 商業邏輯錯誤

任何技術上的任何應用程式，都可能包含導致安全錯誤的商業邏輯錯誤。使用自動化工具很難，甚至不可能偵測到商業邏輯錯誤。預防商業邏輯安全錯誤的最佳方法，是進行程式碼審查、結對程式設計（pair programming）與撰寫單元測試。

### 攻擊面

一般而言，Rails 能避免開放式重新導向與路徑遍歷（path traversal）類型的弱點，因為它的 /config/routes.rb 檔案規定了哪些 URL 應可存取，以及由哪些控制器處理。在思考攻擊面的範圍時，routes 檔案是個很好的查看位置。

範例如下：

```ruby
# this is an example of what NOT to do
match ':controller(/:action(/:id(.:format)))'
```

在這個例子中，此路由允許任何控制器上的任何公開方法被當作動作呼叫。身為開發人員，你要確保使用者只能以預期的方式存取預期的控制器方法。

### 敏感檔案

許多 Ruby on Rails 應用程式是開源的，並託管在公開可用的原始碼儲存庫上。無論是這種情況，還是程式碼提交到企業內部的原始碼控制系統，都有某些檔案應該被排除或謹慎管理。

```text
/config/database.yml                 -  May contain production credentials.
/config/master.key                   -  Decrypts config/credentials.yml.enc, including secret_key_base.
/config/credentials/*.key            -  Decrypt per-environment credentials files.
/db/seeds.rb                         -  May contain seed data including bootstrap admin user.
/db/development.sqlite3              -  May contain real data.
```

加密後的憑證檔案可以提交，但絕不要提交金鑰檔案。Rails 從 `config/master.key` 或 `RAILS_MASTER_KEY` 環境變數讀取金鑰，因此請從你的機密儲存區或部署平台提供它（[Rails 安全指南：自訂憑證](https://guides.rubyonrails.org/security.html#custom-credentials)）。各環境的憑證有自己的金鑰檔案，例如 `config/credentials/production.key`（[Rails credentials 指令用法](https://github.com/rails/rails/blob/main/railties/lib/rails/commands/credentials/USAGE)）。

### 加密

Rails 使用作業系統的加密。一般而言，自己撰寫加密永遠是個壞主意。

Devise 預設使用 bcrypt 進行密碼雜湊，這是個適當的解決方案。

bcrypt 的成本（cost）透過 `/config/initializers/devise.rb` 中的 `config.stretches` 設定。目前的 Devise initializer 範本在測試環境以外使用的成本為 12（[Devise initializer 範本](https://github.com/heartcombo/devise/blob/main/lib/generators/templates/devise.rb)）：

```ruby
config.stretches = Rails.env.test? ? 1 : 12
```

以較舊版本 Devise 產生的應用程式，可能仍是 10。關於如何選擇成本，請參閱[密碼儲存 Cheat Sheet](Password_Storage_Cheat_Sheet.md#bcrypt)。

## 更新 Rails 並建立更新相依套件的流程

2013 年初，Rails 框架中發現了數個嚴重弱點。未跟上最新版本的組織，在更新時遇到更多困難，過程中也面臨更艱難的決策，包括修補框架本身的原始碼。

Ruby 應用程式普遍還有一項額外的疑慮：大多數函式庫（gems）並未由其作者簽署。要建構一個完全使用來自可信任來源的函式庫的 Rails 專案，幾乎是不可能的。一個好的做法可能是稽核你所使用的 gem。

一般而言，建立更新相依套件的流程很重要。範例流程可能定義三種觸發更新回應的機制：

- 每月／每季，一般性地更新相依套件。
- 每週，考量重要的安全弱點，並可能觸發更新。
- 在特殊（EXCEPTIONAL）情況下，可能需要套用緊急更新。

## 工具

使用 [brakeman](https://brakemanscanner.org/)，一個針對 Rails 應用程式的開源程式碼分析工具，來找出許多潛在問題。它不一定會產生全面的安全發現，但能找出容易暴露的問題。要了解 Rails 中的潛在問題，閱讀 brakeman 關於警告類型的文件是個很好的方法。

較新的替代方案是 [bearer](https://github.com/Bearer/bearer)，這是一個針對 Ruby 與 JavaScript/TypeScript 程式碼的開源程式碼安全與隱私分析工具，用來找出廣泛的 OWASP Top 10 潛在問題。它提供許多設定選項，並能輕鬆整合到你的 CI/CD 管線中。

另有一些新興工具可用於追蹤相依套件集合中的安全問題，例如 [GitHub](https://github.blog/2017-11-16-introducing-security-alerts-on-github/) 與 [GitLab](https://docs.gitlab.com/ee/user/application_security/dependency_scanning/) 的自動掃描。

另一個工具領域是安全測試工具 [Gauntlt](http://gauntlt.org)，它建立在 cucumber 之上，並使用 gherkin 語法來定義攻擊檔案。

[dawnscanner](https://github.com/thesp0nge/dawnscanner) rubygem 於 2013 年 5 月推出，與 brakeman 掃描器非常相似，它是一個針對安全問題的靜態分析器，可用於 Rails、Sinatra 與 Padrino 網頁應用程式。1.6.6 版有超過 235 項 Ruby 專屬的 CVE 安全檢查。

## 參考資料

- [Securing Rails Applications](https://guides.rubyonrails.org/security.html)
- [Rails security policy](https://rubyonrails.org/security)
