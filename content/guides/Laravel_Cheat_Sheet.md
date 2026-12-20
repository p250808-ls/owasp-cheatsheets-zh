---
title_zh: Laravel 安全
category: frameworks
level: 中級
summary: Laravel 應用的常見安全設定與陷阱：除錯模式、Session、大量賦值、SQL 注入、XSS、檔案上傳等。
---

## 一句話重點

Laravel 預設相當安全，但用錯進階功能就會破功。

## 白話解釋

Laravel 是流行的 PHP 網站框架，預設已內建不少防護，例如查詢參數化、輸出跳脫、CSRF 權杖。可以把它想成一輛出廠就配有安全帶與氣囊的車；但如果你拆掉安全帶（例如把模型的保護全關掉），或在特殊情況下自己改裝，就可能反而更危險。

原文的目標是讓不熟悉 Laravel 內部運作的開發者，避開常見的坑。它依主題逐項說明：正式環境的基本設定、Cookie 與 Session、驗證、大量賦值、SQL 注入、XSS、檔案上傳、路徑穿越、開放重新導向、CSRF、指令注入、其他注入、限流以及安全標頭。

## 核心觀念

- **基本設定**：正式環境把 APP_DEBUG 設為 false；產生應用程式金鑰（php artisan key:generate），它用於 Cookie 加密、簽章網址、重設密碼權杖等；檔案權限目錄最高 775、一般檔案最高 664；相依套件不能有已知漏洞。
- **Cookie 與 Session**：保持 Cookie 加密；啟用 HttpOnly；除非要跨子網域，否則 domain 設為 null；SameSite 設 lax 或 strict；僅 HTTPS 時 secure 設為 true；閒置逾時要短（原文引用 OWASP：高價值應用 2 到 5 分鐘，低風險 15 到 30 分鐘）。
- **驗證**：優先使用官方套件，如 Breeze、Fortify、Jetstream；API 可用 Passport（OAuth2）或 Sanctum（API 權杖）。
- **大量賦值**：用 $request->only 或 $request->validated，不要用 $request->all；不要把 $guarded 設為空陣列；避免 forceFill 與 forceCreate。
- **SQL 注入**：Eloquent 預設參數化，但 whereRaw 等原始查詢必須用綁定參數；使用者輸入不可決定欄位名稱，要先用 in: 驗證規則限制；部分驗證規則（如 unique 的欄位名稱）同樣有此風險。
- **XSS**：Blade 的 {{ }} 會跳脫；{!! !!} 不可用於不可信資料；JavaScript、URL 等情境要另外處理。
- **檔案上傳**：驗證類型與大小，只是其中一層；檔名由程式產生、存放在網站根目錄之外、確保不能被伺服器執行；用 basename 去除使用者提供的路徑；盡量避免處理 ZIP 與 XML。
- **路徑穿越**：下載功能同樣要用 basename，避免 ../../.env 這種輸入。
- **開放重新導向**：不要把使用者提供的 URL 直接丟給 redirect()。
- **CSRF**：保持 web 中介層啟用，表單加 @csrf；排除 CSRF 的路由只限以其他方式驗證的無狀態路由（如 webhook）。
- **指令注入**：盡量用 PHP 函式庫取代系統指令；必須執行時固定執行檔、用 Symfony Process 傳引數陣列並驗證輸入；escapeshellcmd 不能取代引數分離。
- **其他危險函式**：不要把不可信輸入給 unserialize、eval、extract。
- **限流**：用 throttle 中介層或自訂 RateLimiter；Laravel 11 以後的 api 群組預設沒有限流，需自行加入。
- **安全標頭**：X-Frame-Options、X-Content-Type-Options、HSTS、Content-Security-Policy。

## 實際例子

情境：個人資料更新路由直接使用 $request->all()。使用者在表單多送 `is_admin=1`，就把自己升為管理員。

```php
// ❌ 不安全：所有欄位都能被改
$request->user()->forceFill($request->all())->save();
```

```php
// ✅ 安全：只接受驗證過的欄位
$request->user()->update($request->validated());
```

另一個情境：排序欄位由使用者決定。

```php
// ❌ 不安全
User::query()->orderBy($request->input('sortBy'))->get();

// ✅ 安全：只允許白名單中的值
$request->validate(['sortBy' => 'in:price,updated_at']);
User::query()->orderBy($request->validated()['sortBy'])->get();
```

## 自我檢查清單

- [ ] 正式環境的 APP_DEBUG 是否為 false，且已設定應用程式金鑰？
- [ ] Session Cookie 是否啟用 HttpOnly、SameSite，並依 HTTPS 情況設定 secure？
- [ ] 是否沒有使用 $request->all() 做大量賦值，模型也沒有清空 $guarded？
- [ ] 所有 whereRaw 等原始查詢是否使用綁定參數？
- [ ] 欄位名稱與排序依據是否經過允許清單驗證？
- [ ] 模板中的 {!! !!} 是否都沒有輸出不可信資料？
- [ ] 上傳檔案是否限制大小、重新命名、放在網站根目錄之外？
- [ ] 檔名下載與上傳是否使用 basename 或等效處理？
- [ ] redirect() 是否不直接使用使用者提供的網址？
- [ ] 登入與敏感路由是否有限流？
- [ ] 是否已加入基本安全標頭？

## 常見誤解

- **誤解**：用了 Eloquent 就完全不會有 SQL 注入。
  **事實**：Eloquent 只保護值的綁定；原始查詢與使用者控制的欄位名稱仍可能被注入。
- **誤解**：驗證 mimes 規則就能防止惡意檔案上傳。
  **事實**：它只依內容推斷類型，不會使檔案安全，還需要重新命名、隔離存放並確保不可執行。
- **誤解**：{{ }} 在所有位置都安全。
  **事實**：它適合 HTML 文字，不會驗證 URL 協定，也不處理 JavaScript 或 CSS 情境。

## 延伸閱讀

- [PHP 設定](PHP_Configuration_Cheat_Sheet.md)
- [大量賦值](Mass_Assignment_Cheat_Sheet.md)
- [SQL 注入防範](SQL_Injection_Prevention_Cheat_Sheet.md)
- [檔案上傳](File_Upload_Cheat_Sheet.md)
- [跨站請求偽造防範（CSRF）](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [Session 管理](Session_Management_Cheat_Sheet.md)
