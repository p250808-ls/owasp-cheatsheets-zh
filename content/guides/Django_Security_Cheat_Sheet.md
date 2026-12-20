---
title_zh: Django 安全
category: frameworks
level: 入門
summary: 把 Django 內建的安全功能設定到位，並用 check --deploy 檢查上線設定。
---

## 一句話重點

善用 Django 內建防護並正確設定，上線前跑 `check --deploy`。

## 白話解釋

Django 預設就帶了很多安全功能，像是防 CSRF、自動轉義 HTML、密碼雜湊。但這些功能像房子裡的保全系統：裝了還得打開、設定對，否則等於沒裝。原文提醒，開發者若不了解元件的運作，很容易把它們設成不安全的樣子。

最常見的問題有：正式環境還開著 `DEBUG`（錯誤頁會洩漏程式細節）、`SECRET_KEY` 寫死在程式碼裡、Cookie 沒限制只能走 HTTPS、忘了啟用中介層（middleware）。這些設定多半集中在 `settings.py`，所以檢查起來很有系統。

後果輕則資訊洩漏，重則工作階段被竊取、表單被偽造送出，或簽章被偽造。

## 核心觀念

- **一般建議**：保持 Django 與套件更新；正式環境絕不開 `DEBUG`；`SECRET_KEY`、`ALLOWED_HOSTS` 從環境變數讀取、沒給就讓程式啟動失敗；用 `django_ratelimit` 或 `django-axes` 防暴力破解。
- **驗證**：使用 `django.contrib.auth`、`@login_required`、`AUTH_PASSWORD_VALIDATORS`，密碼用 `make_password`／`check_password` 處理。
- **金鑰管理**：`SECRET_KEY` 至少 50 字元、用 `get_random_secret_key()` 產生、不寫死、定期輪替（會讓工作階段與重設密碼權杖失效），外洩要立刻換。
- **安全標頭**：啟用 `SecurityMiddleware`（nosniff、HSTS、Referrer-Policy、COOP）與 `XFrameOptionsMiddleware`（`X_FRAME_OPTIONS` 設 DENY 或 SAMEORIGIN）。
- **Cookie**：`SESSION_COOKIE_SECURE`、`CSRF_COOKIE_SECURE` 設為 True，並可加 `__Host-` 前綴。
- **CSRF**：啟用 `CsrfViewMiddleware`，表單加 `{% csrf_token %}`。
- **XSS**：使用內建模板自動轉義，避免 `safe`／`mark_safe`，傳資料給 JS 用 `json_script`。
- **HTTPS**：`SECURE_SSL_REDIRECT = True`；`SECURE_PROXY_SSL_HEADER` 只在可信代理後面才設。
- **CSP**：Django 6.0 起有內建支援；用 nonce 時不要讓含 nonce 的頁面被整頁快取。

## 實際例子

情境：團隊把 `SECRET_KEY` 直接寫在 `settings.py` 並推上公開的程式碼庫，攻擊者拿到後就能偽造簽章資料。

```python
# ❌ 不安全
SECRET_KEY = "abc123"
DEBUG = True

# ✅ 安全：從環境變數讀，缺少就啟動失敗
import os
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.environ.get("DJANGO_DEBUG") == "True"
```

上線前執行 `./manage.py check --deploy`，它會列出像 `SECURE_HSTS_SECONDS` 未設定、`SESSION_COOKIE_SECURE` 未開、`DEBUG` 為 True、`ALLOWED_HOSTS` 為空等警告，逐項處理即可。

## 自我檢查清單

- [ ] 正式環境 `DEBUG` 是否為 False？
- [ ] `SECRET_KEY` 是否來自環境變數或密鑰管理，且不在版本控制裡？
- [ ] `ALLOWED_HOSTS` 是否已設定？
- [ ] `SESSION_COOKIE_SECURE` 與 `CSRF_COOKIE_SECURE` 是否為 True？
- [ ] `SecurityMiddleware`、`CsrfViewMiddleware`、`XFrameOptionsMiddleware` 是否都在 `MIDDLEWARE`？
- [ ] 模板中有沒有不必要的 `safe` 或 `mark_safe`？
- [ ] 是否已啟用 `SECURE_SSL_REDIRECT`？
- [ ] 部署前是否跑過 `check --deploy` 並處理警告？

## 常見誤解

- **誤解**：把後台網址從 `/admin/` 改掉就安全了。
  **事實**：原文只說這是「稍微增加自動化攻擊難度」的額外一層，並非真正的防護。
- **誤解**：設定 HSTS 就能保護使用者第一次連線。
  **事實**：HSTS 只在瀏覽器已知政策後才生效，不保護第一次連線；預載（preload）才能補這個缺口，但很難反悔，要謹慎。
- **誤解**：Referrer-Policy 越嚴越好，直接設 `no-referrer`。
  **事實**：這會干擾 Django 的 CSRF 檢查，原文建議保留預設的 `same-origin`。

## 延伸閱讀

- [Django REST Framework 安全](Django_REST_Framework_Cheat_Sheet.md)
- [HTTP 標頭](HTTP_Headers_Cheat_Sheet.md)
- [HTTP 嚴格傳輸安全（HSTS）](HTTP_Strict_Transport_Security_Cheat_Sheet.md)
- [內容安全政策（CSP）](Content_Security_Policy_Cheat_Sheet.md)
- [工作階段管理](Session_Management_Cheat_Sheet.md)
