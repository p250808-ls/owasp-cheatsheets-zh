# Django 資安 Cheat Sheet

## 簡介

Django 框架是一個功能強大的 Python 網頁框架，內建了可直接使用的安全功能，以預防常見的網頁漏洞。本 Cheat Sheet 列出開發者可以採取的行動與資安提示，以開發安全的 Django 應用程式。它的目標是涵蓋常見漏洞，以提升你的 Django 應用程式的資安態勢。每個項目都有簡短的說明與適用於 Django 環境的相關程式碼範例。

Django 框架提供了一些內建的安全功能，目標是預設即安全（secure-by-default）。這些功能同時也相當靈活，讓開發者能為複雜的使用情境重複使用元件。這也造成了一些情況：不熟悉元件內部運作的開發者，可能會以不安全的方式設定它們。本 Cheat Sheet 的目的就是列舉其中一些使用情境。

## 一般建議

- 務必讓 Django 與你的應用程式相依套件保持在最新版本，以跟上資安漏洞的修補。
- 確保應用程式在正式環境中絕不處於 `DEBUG` 模式。絕不要在正式環境執行 `DEBUG = True`。
- 讓 `settings.py` 的預設值就是正式環境的值，只透過明確的開發用覆寫來放寬它們。每個部署都必須提供的值，例如 `SECRET_KEY` 與 `ALLOWED_HOSTS`，請從環境變數讀取且不要設定後備值，正如 Django 的[部署檢查清單](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/#secret-key)對 `SECRET_KEY` 所示範的。這樣一來，缺少值時應用程式就會在啟動時停止：

  ```python
  import os
  SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
  ALLOWED_HOSTS = [host.strip() for host in os.environ["DJANGO_ALLOWED_HOSTS"].split(",") if host.strip()]
  DEBUG = os.environ.get("DJANGO_DEBUG") == "True"  # enabled only by an explicit override
  ```

- 其安全性取決於基礎設施的設定，不要放進這些預設值中，只在符合其條件的部署中啟用它們。這適用於 `SECURE_PROXY_SSL_HEADER`（請參閱 [HTTPS](#https)），以及 HSTS 的 `preload`，後者[很難復原](HTTP_Strict_Transport_Security_Cheat_Sheet.md#examples)。
- 使用像 [`django_ratelimit`](https://django-ratelimit.readthedocs.io/en/stable/) 或 [`django-axes`](https://django-axes.readthedocs.io/en/latest/index.html) 這類套件來預防暴力破解攻擊。

## 驗證

- 使用 `django.contrib.auth` 應用程式的 view 與表單來處理使用者驗證操作，例如登入、登出、變更密碼等。請在 `settings.py` 檔案的 `INSTALLED_APPS` 設定中，包含此模組及其相依模組 `django.contrib.contenttypes` 與 `django.contrib.sessions`。

  ```python
  INSTALLED_APPS = [
      # ...
      'django.contrib.auth',
      'django.contrib.contenttypes',
      'django.contrib.sessions',
      # ...
  ]
  ```

- 使用 `@login_required` 裝飾器，確保只有已驗證的使用者能存取某個 view。以下範例程式碼說明了 `@login_required` 的用法。

  ```python
  from django.contrib.auth.decorators import login_required

  # User is redirected to default login page if not authenticated.
  @login_required
  def my_view(request):
    # Your view logic

  # User is redirected to custom '/login-page/' if not authenticated.
  @login_required(login_url='/login-page/')
  def my_view(request):
    # Your view logic
  ```

- 使用密碼驗證器（password validator）來強制執行密碼政策。在 `settings.py` 檔案中新增或更新 `AUTH_PASSWORD_VALIDATORS` 設定，以包含你的應用程式所需的特定驗證器。

  ```python
  AUTH_PASSWORD_VALIDATORS = [
    {
      # Checks the similarity between the password and a set of attributes of the user.
      'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
      'OPTIONS': {
        'user_attributes': ('username', 'email', 'first_name', 'last_name'),
        'max_similarity': 0.7,
      }
    },
    {
      # Checks whether the password meets a minimum length.
      'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
      'OPTIONS': {
        'min_length': 8,
      }
    },
    {
      # Checks whether the password occurs in a list of common passwords
      'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
      # Checks whether the password isn’t entirely numeric
      'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    }
  ]
  ```

- 使用 `make-password` 工具函式把明文密碼雜湊後再儲存。

  ```python
  from django.contrib.auth.hashers import make_password
  #...
  hashed_pwd = make_password('plaintext_password')
  ```

- 使用 `check-password` 工具函式，比對明文密碼與已雜湊的密碼。

  ```python
  from django.contrib.auth.hashers import check_password
  #...
  plain_pwd = 'plaintext_password'
  hashed_pwd = 'hashed_password_from_database'

  if check_password(plain_pwd, hashed_pwd):
    print("The password is correct.")
  else:
    print("The password is incorrect.")
  ```

## 金鑰管理

settings.py 中的 `SECRET_KEY` 參數用於密碼學簽章，應該保持機密。請考慮以下建議：

- 產生長度至少 50 個字元的金鑰，並混合字母、數字與符號。
- 確保 `SECRET_KEY` 是使用強隨機產生器產生的，例如 Django 中的 `get_random_secret_key()` 函式。
- 避免把 `SECRET_KEY` 的值寫死在 settings.py 或任何其他地方。考慮把金鑰值存放在環境變數或機密管理工具中。

  ```python
  import os
  SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
  ```

- 定期輪替金鑰，並記住這個動作可能會使工作階段、密碼重設權杖等失效。如果金鑰曾經外洩，請立即輪替。

## 標頭

在專案的 `settings.py` 的 `MIDDLEWARE` 設定中包含 `django.middleware.security.SecurityMiddleware` 模組，以便在回應中加入與資安相關的標頭。此模組用於設定以下參數：

- `SECURE_CONTENT_TYPE_NOSNIFF`：把這個鍵設為 `True`。透過啟用標頭 `X-Content-Type-Options: nosniff`，防範 MIME 類型嗅探（sniffing）攻擊。
- `SECURE_HSTS_SECONDS`：設為正值時，會對 HTTPS 回應加入 [HTTP Strict Transport Security（HSTS）](https://docs.djangoproject.com/en/5.2/ref/middleware/#http-strict-transport-security)，指示支援的瀏覽器在指定的期間內使用 HTTPS。它不會在伺服器端拒絕 HTTP 請求，也無法保護瀏覽器在得知政策之前的第一次連線；[預載（preloading）可以解決這個初始連線的缺口](https://www.rfc-editor.org/rfc/rfc6797.html#section-12.3)。
- `SECURE_REFERRER_POLICY`：保留[預設值](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-referrer-policy) `same-origin`，它不會對其他來源傳送 referrer。這比 [HTTP Headers Cheat Sheet](HTTP_Headers_Cheat_Sheet.md#referrer-policy) 中的 `strict-origin-when-cross-origin` 基準更嚴格。不要再收緊成 `no-referrer`，它會[干擾 Django 的 CSRF 保護](https://docs.djangoproject.com/en/5.2/ref/middleware/#referrer-policy)。在該政策下，瀏覽器送出表單 POST 時會帶有 [`Origin: null`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy#effect_on_the_origin_header)，這會讓 Django 的來源檢查失敗；而沒有 `Origin` 標頭的 HTTPS 請求，則會失去 [Django 改為檢查的](https://docs.djangoproject.com/en/5.2/ref/csrf/#how-csrf-works) `Referer` 標頭。
- `SECURE_CROSS_ORIGIN_OPENER_POLICY`：保留[預設值](https://docs.djangoproject.com/en/5.2/ref/middleware/#cross-origin-opener-policy) `same-origin`，[HTTP Headers Cheat Sheet](HTTP_Headers_Cheat_Sheet.md#cross-origin-opener-policy-coop) 也建議這個值。如果你的頁面會開啟必須透過 `window.opener` 回頭存取的跨來源彈出視窗（例如某些登入流程），請改用 `same-origin-allow-popups`，而不是停用這個標頭。

在專案的 `settings.py` 的 `MIDDLEWARE` 設定中包含 `django.middleware.clickjacking.XFrameOptionsMiddleware` 模組（此模組應列在 `django.middleware.security.SecurityMiddleware` 模組之後，因為順序很重要）。此模組用於設定以下參數：

- `X_FRAME_OPTIONS`：把這個鍵設為 'DENY' 或 'SAMEORIGIN'。此設定會對所有 HTTP 回應加入 `X-Frame-Options` 標頭，以防範點擊劫持（clickjacking）攻擊。

## Content Security Policy（內容安全政策）

Django 6.0 以上版本內建支援 Content Security Policy（CSP）。啟用 `django.middleware.csp.ContentSecurityPolicyMiddleware`，並設定 `SECURE_CSP` 來強制執行政策，或設定 `SECURE_CSP_REPORT_ONLY` 來監控違規但不阻擋內容。請遵循 [Django 的 CSP 設定指南](https://docs.djangoproject.com/en/6.1/howto/csp/)。較早的版本需要第三方函式庫（例如 `django-csp`），或自行設定 HTTP 回應標頭。

如果政策使用 [nonce](Content_Security_Policy_Cheat_Sheet.md#nonce-based)（`CSP.NONCE`）：

- 加入 `django.template.context_processors.csp` 情境處理器（context processor），因為[範本只能透過它取得 nonce](https://docs.djangoproject.com/en/6.1/ref/csp/#nonce-usage)。Django 6.1 以上版本在缺少它時，會透過 `security.W027` 系統檢查[發出警告](https://docs.djangoproject.com/en/6.1/releases/6.1/#csp)。
- 在內嵌的 `<script>` 與 `<style>` 元素上加入 `nonce="{{ csp_nonce }}"`。在 Django 6.1 以上版本中，對外部的 `<script>` 與 `<link>` 元素以及表單媒體（form media）使用 `{% csp_nonce_attr %}` 標籤；一旦設定了情境處理器，管理後台與其他內建範本[會自行加上 nonce](https://docs.djangoproject.com/en/6.1/releases/6.1/#csp)。
- 不要從整頁快取或 CDN 快取提供帶有 nonce 的頁面：[快取的回應會在不同使用者之間重複使用其 nonce](https://docs.djangoproject.com/en/6.1/ref/csp/#nonce-generation-and-caching)，即使頁面看起來仍正常運作，也會使 nonce 失去效果。

更多詳細資訊：

- [OWASP Content Security Policy Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)
- [Django Security Documentation](https://docs.djangoproject.com/en/stable/topics/security/)

## Cookie

- `SESSION_COOKIE_SECURE`：在 `settings.py` 檔案中把這個鍵設為 `True`。這會讓工作階段 cookie 只透過安全（HTTPS）連線傳送。
- `CSRF_COOKIE_SECURE`：在 `settings.py` 檔案中把這個鍵設為 `True`。這會確保 CSRF cookie 只透過安全連線傳送。
- 為工作階段與 CSRF cookie 名稱加上 [`__Host-`](Session_Management_Cheat_Sheet.md#cookie-name-prefixes) 前綴，例如 `SESSION_COOKIE_NAME = "__Host-sessionid"` 與 `CSRF_COOKIE_NAME = "__Host-csrftoken"`。這樣子網域就無法為你的主機設定這些 cookie，減輕 Django 所記載的[子網域 CSRF 繞過](https://docs.djangoproject.com/en/5.2/ref/csrf/#limitations)。瀏覽器只接受帶有 `Secure`、`Path=/` 且沒有 `Domain` 的 cookie 使用此前綴，所以它需要上述兩項設定，以及預設的 `SESSION_COOKIE_PATH`、`SESSION_COOKIE_DOMAIN`、`CSRF_COOKIE_PATH` 與 `CSRF_COOKIE_DOMAIN`。重新命名 cookie 會讓既有使用者登出，並使以舊名稱讀取 CSRF cookie 的 JavaScript 失效。
- 每當你在 view 中使用 `HttpResponse.set_cookie()` 方法設定自訂 cookie 時，務必把它的 secure 參數設為 `True`。

  ```python
  response = HttpResponse("Some response")
  response.set_cookie('my_cookie', 'cookie_value', secure=True)
  ```

## 跨站請求偽造（CSRF）

- 在專案的 `settings.py` 的 `MIDDLEWARE` 設定中包含 `django.middleware.csrf.CsrfViewMiddleware` 模組，以便在回應中加入與 CSRF 相關的標頭。
- 在表單中使用 `{% csrf_token %}` 範本標籤來包含 CSRF 權杖。範例如下。

  ```html
  <form method="post">
      {% csrf_token %}
      <!-- Your form fields here -->
  </form>
  ```

- 對於 AJAX 呼叫，必須先擷取該請求的 CSRF 權杖，才能在 AJAX 呼叫中使用。
- 更多建議與控制措施，請參閱 Django 的 [Cross Site Request Forgery protection](https://docs.djangoproject.com/en/5.2/ref/csrf/) 文件。

## 跨站腳本（XSS）

本節的建議是前面已提到的 XSS 建議之外的補充。

- 使用內建的範本系統在 Django 中算繪範本。若要深入了解，請參閱 Django 的 [Automatic HTML escaping](https://docs.djangoproject.com/en/5.2/ref/templates/language/#automatic-html-escaping) 文件。
- 盡量避免使用 `safe` 過濾器（或 `mark_safe` 函式）來停用 Django 的範本自動跳脫。如果你確實需要使用，請確保輸入來自受信任的來源。處理使用者可控制的輸入時需要格外小心。
- 在 Django 範本中，使用 [`json_script`](https://docs.djangoproject.com/en/5.2/ref/templates/builtins/#json-script) 範本過濾器把資料傳遞給 JavaScript。
- 若要深入了解，請參閱 Django 的 [Cross Site Scripting (XSS) protection](https://docs.djangoproject.com/en/5.2/topics/security/#cross-site-scripting-xss-protection) 文件。

## HTTPS

- 如果尚未加入，請在專案的 `settings.py` 的 `MIDDLEWARE` 設定中包含 `django.middleware.security.SecurityMiddleware` 模組。
- 在 `settings.py` 檔案中設定 `SECURE_SSL_REDIRECT = True`，以確保所有通訊都透過 HTTPS 進行。這會自動把任何 HTTP 請求重新導向到 HTTPS。這也是 301（永久）重新導向，因此你的瀏覽器會在後續的請求中記住這個重新導向。
- 只在受信任的代理（proxy）後方設定 `SECURE_PROXY_SSL_HEADER`，且該代理必須移除用戶端自行提供的所選標頭副本，並只對原本就透過 HTTPS 收到的請求設定代表 HTTPS 的值。要防止用戶端繞過該代理直接提供受信任的標頭。如果無法保證這些條件，請把設定保持為 `None`；請參閱 [Django 對代理標頭的安全警告](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header)。

## 管理後台網址

建議修改通往管理後台的預設 URL（example.com/admin/），以略微提高自動化攻擊的難度。做法如下：

在專案的預設應用程式資料夾中，找到管理頂層 URL 的 `urls.py` 檔案。在檔案中，修改 `urlpatterns` 變數（一個清單），讓通往 `admin.site.urls` 的 URL 不同於 "admin/"。這種做法透過隱藏管理存取常用的端點，增加了一層額外的安全性。

## Django 內建指令 `check --deploy`

Django 內建了用於資安檢查的指令 [`check --deploy`](https://docs.djangoproject.com/en/stable/ref/django-admin/#cmdoption-check-deploy)。範例：

```
$ ./manage.py check --deploy
System check identified some issues:

WARNINGS:
?: (security.W004) You have not set a value for the SECURE_HSTS_SECONDS setting. If your entire site is served only over SSL, you may want to consider setting a value and enabling HTTP Strict Transport Security. Be sure to read the documentation first; enabling HSTS carelessly can cause serious, irreversible problems.
?: (security.W008) Your SECURE_SSL_REDIRECT setting is not set to True. Unless your site should be available over both SSL and non-SSL connections, you may want to either set this setting True or configure a load balancer or reverse-proxy server to redirect all connections to HTTPS.
?: (security.W009) Your SECRET_KEY has less than 50 characters, less than 5 unique characters, or it's prefixed with 'django-insecure-' indicating that it was generated automatically by Django. Please generate a long and random value, otherwise many of Django's security-critical features will be vulnerable to attack.
?: (security.W012) SESSION_COOKIE_SECURE is not set to True. Using a secure-only session cookie makes it more difficult for network traffic sniffers to hijack user sessions.
?: (security.W016) You have 'django.middleware.csrf.CsrfViewMiddleware' in your MIDDLEWARE, but you have not set CSRF_COOKIE_SECURE to True. Using a secure-only CSRF cookie makes it more difficult for network traffic sniffers to steal the CSRF token.
?: (security.W018) You should not have DEBUG set to True in deployment.
?: (security.W020) ALLOWED_HOSTS must not be empty in deployment.

System check identified 7 issues (0 silenced).

```

你可以透過處理此指令產生的警告，來強化你的 Django 專案。

## 參考資料

- [Django 5.2: Clickjacking Protection](https://docs.djangoproject.com/en/5.2/topics/security/#clickjacking-protection)
- [Django 5.2: Security Middleware](https://docs.djangoproject.com/en/5.2/ref/middleware/#module-django.middleware.security)
