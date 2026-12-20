# Laravel Cheat Sheet

## 簡介

本 *Cheatsheet* 旨在為開發 Laravel 應用程式的開發者提供安全提示。它的目標是涵蓋所有常見的漏洞，以及如何確保你的 Laravel 應用程式是安全的。

Laravel 框架提供內建的安全功能，並且設計上預設即為安全。然而，它也為複雜的使用情境提供了額外的彈性。這意味著不熟悉 Laravel 內部運作的開發者，可能會落入以不安全的方式使用複雜功能的陷阱。本指南旨在教育開發者避免常見的陷阱，以安全的方式開發 Laravel 應用程式。

## 基本事項

- 確保你的應用程式在正式環境中不是處於除錯（debug）模式。要關閉除錯模式，請將 `APP_DEBUG` 環境變數設為 `false`：

```ini
APP_DEBUG=false
```

- 確保已產生你的應用程式金鑰。Laravel 應用程式使用應用程式金鑰進行對稱式加密與 SHA256 雜湊，例如 cookie 加密、簽署 URL、密碼重設權杖與工作階段資料加密。要產生應用程式金鑰，可以執行 `key:generate` Artisan 指令：

```bash
php artisan key:generate
```

- 確保你的 PHP 設定是安全的。關於安全的 PHP 設定，你可以參考 [PHP Configuration Cheat Sheet](PHP_Configuration_Cheat_Sheet.md) 取得更多資訊。

- 為你的 Laravel 應用程式設定安全的檔案與目錄權限。一般而言，所有 Laravel 目錄應設定為最高 `775` 的權限等級，非可執行檔案則最高 `664`。可執行檔案（例如 Artisan 或部署指令碼）則應給予最高 `775` 的權限等級。

- 確保你的應用程式沒有有漏洞的相依套件。

## Cookie 安全與工作階段管理

預設情況下，Laravel 是以安全的方式設定的。然而，如果你更改了 cookie 或工作階段的設定，請確保下列事項：

- 如果你使用 `cookie` 工作階段儲存區，或儲存了任何不應被用戶端讀取或竄改的資料，請保持 cookie 加密為啟用。Laravel 預設透過 `web` 群組中的中介軟體（middleware）對 cookie 進行加密與簽署（[Laravel: default middleware groups](https://laravel.com/docs/12.x/middleware#laravels-default-middleware-groups)）。如果某個特定的 cookie 確實必須保持未加密，請依名稱將該 cookie 排除，而不是移除該中介軟體（[Laravel: cookies and encryption](https://laravel.com/docs/12.x/responses#cookies-and-encryption)）。

- 透過 `config/session.php` 檔案在你的工作階段 cookie 上啟用 `HttpOnly` 屬性，使 JavaScript 無法存取你的工作階段 cookie：

```php
'http_only' => true,
```

- 除非 cookie 必須與子網域共用，否則請在 `config/session.php` 中將 `domain` 設為 `null`，以省略 Domain 屬性。這會將[瀏覽器傳送該 cookie 的位置](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie#domaindomain-value)限制在設定它的主機；但它並不能防止同層級的子網域設定同名的父網域 cookie。若要更強力地防範這類 cookie 衝突，請在支援的瀏覽器上使用帶有 `Secure`、`Path=/` 且沒有 Domain 屬性的 [`__Host-` 工作階段 cookie](Session_Management_Cheat_Sheet.md#cookie-name-prefixes)：

```php
'domain' => null,
```

- 在你的 `config/session.php` 檔案中，將 `SameSite` cookie 屬性設為 `lax` 或 `strict`，以將你的 cookie 限制在第一方或同站（same-site）的情境：

```php
'same_site' => 'lax',
```

- 如果你的應用程式僅使用 HTTPS，建議在你的 `config/session.php` 檔案中將 `secure` 設定選項設為 `true`，以防範中間人攻擊。如果你的應用程式同時有 HTTP 與 HTTPS，則建議將此值設為 `null`，如此在提供 HTTPS 請求時，會自動設定 secure 屬性：

```php
'secure' => null,
```

- 確保你的工作階段閒置逾時值很低。[OWASP 建議](Session_Management_Cheat_Sheet.md)高價值應用程式採用 2-5 分鐘的閒置逾時，低風險應用程式則為 15-30 分鐘。這可以在你的 `config/session.php` 檔案中設定：

```php
'lifetime' => 15,
```

你也可以參考 [Cookie 安全指南](https://owasp.org/www-chapter-london/assets/slides/OWASPLondon20171130_Cookie_Security_Myths_Misconceptions_David_Johansson.pdf)，進一步了解 cookie 安全以及上述提到的 cookie 屬性。

## 驗證（Authentication）

### Guard 與 Provider

Laravel 驗證功能的核心由「guard」與「provider」組成。Guard 定義每個請求如何驗證使用者。Provider 定義如何從你的持久性儲存區取得使用者。

Laravel 內建一個 `session` guard，使用工作階段儲存區與 cookie 維持狀態，以及一個用於 API 權杖的 `token` guard。

在 provider 方面，Laravel 內建 `eloquent` provider，使用 Eloquent ORM 取得使用者，以及 `database` provider，使用資料庫查詢建構器取得使用者。

Guard 與 provider 可以在 `config/auth.php` 檔案中設定。Laravel 也提供建立自訂 guard 與 provider 的能力。

### 入門套件（Starter Kits）

Laravel 提供各式各樣的官方應用程式入門套件，包含內建的驗證功能：

1. [Laravel Breeze](https://laravel.com/docs/8.x/starter-kits#laravel-breeze)：對 Laravel 所有驗證功能的簡單、精簡實作，包括登入、註冊、密碼重設、電子郵件驗證與密碼確認。
2. [Laravel Fortify](https://laravel.com/docs/fortify)：無頭（headless）驗證後端，包含上述驗證功能，以及雙因素驗證。
3. [Laravel Jetstream](https://jetstream.laravel.com/)：在 Laravel Fortify 的驗證功能之上提供使用者介面的應用程式入門套件。

建議使用其中一種入門套件，以確保你的 Laravel 應用程式具有穩固且安全的驗證。

### API 驗證套件

Laravel 也提供下列 API 驗證套件：

1. [Passport](https://laravel.com/docs/passport)：OAuth2 驗證提供者。
2. [Sanctum](https://laravel.com/docs/sanctum)：API 權杖驗證提供者。

像 Fortify 與 Jetstream 這類入門套件內建支援 Sanctum。

## 大量賦值（Mass Assignment）

[大量賦值（Mass assignment）](Mass_Assignment_Cheat_Sheet.md)是在使用 ORM（例如 Laravel 的 Eloquent ORM）的現代網頁應用程式中常見的漏洞。

大量賦值是一種漏洞，ORM 模式被濫用來修改使用者通常不應被允許修改的資料項目。

請看下列程式碼：

```php
Route::any('/profile', function (Request $request) {
    $request->user()->forceFill($request->all())->save();

    $user = $request->user()->fresh();

    return response()->json(compact('user'));
})->middleware('auth');
```

上述個人資料路由允許已登入的使用者變更他們的個人資料。

然而，假設 users 資料表中有一個 `is_admin` 欄位。你大概不希望使用者被允許變更這個欄位的值。但是，上述程式碼允許使用者變更其在 users 資料表中那一列的任何欄位值。這就是大量賦值漏洞。

Laravel 預設就有內建功能可防範此漏洞。請確保下列事項以維持安全：

- 使用 `$request->only` 或 `$request->validated`，而不是 `$request->all`，來限定你想要更新的允許參數。
- 不要解除模型的防護（unguard），也不要把 `$guarded` 變數設為空陣列。這樣做實際上是停用了 Laravel 內建的大量賦值防護。
- 避免使用像 `forceFill` 或 `forceCreate` 這類會繞過防護機制的方法。不過，如果你傳入的是經過驗證的值陣列，則可以使用這些方法。

## SQL 注入

SQL 注入攻擊在現代網頁應用程式中相當常見，是指攻擊者提供惡意的請求輸入資料來干擾 SQL 查詢。本指南涵蓋 SQL 注入，以及如何針對 Laravel 應用程式特別加以防範。你也可以參考 [SQL Injection Prevention Cheatsheet](SQL_Injection_Prevention_Cheat_Sheet.md) 取得不限於 Laravel 的更多資訊。

### Eloquent ORM 的 SQL 注入防護

預設情況下，Laravel 的 Eloquent ORM 透過參數化查詢與使用 SQL 綁定來防範 SQL 注入。例如，請看下列查詢：

```php
use App\Models\User;

User::where('email', $email)->get();
```

上述程式碼會產生下列查詢：

```sql
select * from `users` where `email` = ?
```

因此，即使 `$email` 是不受信任的使用者輸入資料，你也能受到保護而不受 SQL 注入攻擊。

### 原始查詢的 SQL 注入

Laravel 也提供原始查詢運算式與原始查詢，以建構複雜的查詢或內建不支援的、特定資料庫的查詢。

雖然這在彈性上很棒，但你必須小心，這類查詢務必使用 SQL 資料綁定。請看下列查詢：

```php
use Illuminate\Support\Facades\DB;
use App\Models\User;

User::whereRaw('email = "'.$request->input('email').'"')->get();
DB::table('users')->whereRaw('email = "'.$request->input('email').'"')->get();
```

這兩行程式碼實際上執行相同的查詢，該查詢存在 SQL 注入漏洞，因為此查詢沒有對不受信任的使用者輸入資料使用 SQL 綁定。

上述程式碼會產生下列查詢：

```sql
select * from `users` where `email` = "value of email query parameter"
```

請務必記得對請求資料使用 SQL 綁定。我們可以進行下列修改來修正上述程式碼：

```php
use App\Models\User;

User::whereRaw('email = ?', [$request->input('email')])->get();
```

我們甚至可以像這樣使用具名的 SQL 綁定：

```php
use App\Models\User;

User::whereRaw('email = :email', ['email' => $request->input('email')])->get();
```

### 欄位名稱的 SQL 注入

你絕不能讓使用者輸入資料決定你的查詢所引用的欄位名稱。

下列查詢可能存在 SQL 注入漏洞：

```php
use App\Models\User;

User::where($request->input('colname'), 'somedata')->get();
User::query()->orderBy($request->input('sortBy'))->get();
```

需要注意的是，即使 Laravel 有一些內建功能（例如包裝欄位名稱）來防範上述 SQL 注入漏洞，某些資料庫引擎（視版本與設定而定）仍可能存在漏洞，因為資料庫不支援綁定欄位名稱。

至少，這可能會導致大量賦值漏洞而不是 SQL 注入，因為你可能預期的是一組特定的欄位值，但由於這裡並未驗證，使用者可以自由使用其他欄位。

在這類情況下，請務必像這樣驗證使用者輸入：

```php
use App\Models\User;

$request->validate(['sortBy' => 'in:price,updated_at']);
User::query()->orderBy($request->validated()['sortBy'])->get();
```

### 驗證規則的 SQL 注入

某些驗證規則可以選擇提供資料庫欄位名稱。這類規則與欄位名稱的 SQL 注入一樣容易受到 SQL 注入，因為它們以類似的方式建構查詢。

例如，下列程式碼可能存在漏洞：

```php
use Illuminate\Validation\Rule;

$request->validate([
    'id' => Rule::unique('users')->ignore($id, $request->input('colname'))
]);
```

在背後，上述程式碼會觸發下列查詢：

```php
use App\Models\User;

$colname = $request->input('colname');
User::where($colname, $request->input('id'))->where($colname, '<>', $id)->count();
```

由於欄位名稱是由使用者輸入決定的，這類似於欄位名稱的 SQL 注入。

## 跨站腳本攻擊（XSS）

[XSS 攻擊](https://owasp.org/www-community/attacks/xss/)是一種注入攻擊，惡意腳本（例如 JavaScript 程式碼片段）被注入到受信任的網站中。

Laravel 的 [Blade echo 陳述式](https://laravel.com/framework/docs/blade#displaying-data) `{{ }}` 會使用 `htmlspecialchars` 對一般字串值進行 HTML 跳脫。這適用於 HTML 文字以及帶引號的一般文字屬性，但不會驗證 URL 協定（scheme），也不會對 JavaScript 或 CSS 情境進行編碼。

Laravel 也提供使用未跳脫語法 `{!! !!}` 來顯示未跳脫的資料。絕不可對任何不受信任的資料使用此語法，否則你的應用程式將遭受 XSS 攻擊。

例如，如果你在任何 Blade 範本中有類似下面的內容，就會造成漏洞：

```blade
{!! request()->input('somedata') !!}
```

例如，在一般的 HTML 元素內呈現不受信任的文字：

```blade
<span>{{ request()->input('somedata') }}</span>
```

對於嵌入 JavaScript 中的資料，請遵循 Laravel 的 [`Js::from` 指引](https://laravel.com/framework/docs/blade#rendering-json)。對於 URL、CSS 與其他輸出情境，請遵循 [Cross Site Scripting Prevention Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)。

## 不受限制的檔案上傳

不受限制的檔案上傳攻擊，是指攻擊者上傳惡意檔案來入侵網頁應用程式。本節說明在建構 Laravel 應用程式時，如何防範此類攻擊。你也可以參考 [File Upload Cheatsheet](File_Upload_Cheat_Sheet.md) 進一步了解。

### 務必驗證檔案類型與大小

驗證允許的檔案類型並設定檔案大小上限，作為其中一層防護。此示意性的規則使用 [`max`](https://laravel.com/framework/docs/12.x/validation#rule-max) 來限制檔案大小，而非要求精確的大小：

```php
$request->validate([
    'photo' => 'file|max:100|mimes:jpg,bmp,png'
]);
```

儲存空間 DOS 攻擊利用缺少檔案大小驗證的弱點，上傳巨大的檔案，耗盡磁碟空間而造成阻斷服務（DOS）。

遠端程式碼執行攻擊首先是上傳惡意的可執行檔案（例如 PHP 檔案），然後造訪該檔案的 URL（如果是公開的）來觸發其惡意程式碼。

僅靠這些驗證無法防止這兩種攻擊。Laravel 的 [`mimes` 規則](https://laravel.com/framework/docs/12.x/validation#rule-mimes)是依內容推斷類型；它不會驗證使用者提供的副檔名，也不會讓檔案變成可安全執行。請自行產生儲存的檔名、將上傳檔案放在網站根目錄之外或獨立的主機上，並確保上傳的檔案無法被伺服器執行。除了單一檔案的大小之外，也要限制整體的儲存量與上傳頻率。其餘的控制措施請遵循 [File Upload Cheat Sheet](File_Upload_Cheat_Sheet.md#file-upload-protection)。

### 不要依賴使用者輸入來決定檔名或路徑

如果你的應用程式允許使用者控制的資料來組成檔案上傳的路徑，這可能導致覆寫關鍵檔案，或將檔案儲存在不當的位置。

請看下列程式碼：

```php
Route::post('/upload', function (Request $request) {
    $request->file('file')->storeAs(auth()->id(), $request->input('filename'));

    return back();
});
```

此路由將檔案儲存到特定於某個使用者 ID 的目錄。在這裡，我們依賴 `filename` 這個使用者輸入資料，這可能造成漏洞，因為檔名可能是類似 `../2/filename.pdf` 的內容。這會將檔案上傳到使用者 ID 2 的目錄，而不是屬於目前已登入使用者的目錄。

要修正這個問題，我們應該使用 `basename` 這個 PHP 函式，從 `filename` 輸入資料中去除任何目錄資訊：

```php
Route::post('/upload', function (Request $request) {
    $request->file('file')->storeAs(auth()->id(), basename($request->input('filename')));

    return back();
});
```

### 盡可能避免處理 ZIP 或 XML 檔案

XML 檔案可能讓你的應用程式暴露在各式各樣的攻擊之下，例如 XXE 攻擊、billion laughs 攻擊等。如果你處理 ZIP 檔案，可能會遭受 zip bomb DOS 攻擊。

請參考 [XML Security Cheatsheet](XML_Security_Cheat_Sheet.md) 與 [File Upload Cheatsheet](File_Upload_Cheat_Sheet.md) 進一步了解。

## 路徑遍歷

路徑遍歷攻擊的目的，是透過以 `../` 序列及其變形，或使用絕對檔案路徑來操縱請求輸入資料，以存取檔案。

如果你允許使用者依檔名下載檔案，而輸入資料未去除目錄資訊，你可能會暴露於此漏洞。

請看下列程式碼：

```php
Route::get('/download', function(Request $request) {
    return response()->download(storage_path('content/').$request->input('filename'));
});
```

在這裡，檔名沒有去除目錄資訊，所以像 `../../.env` 這種格式錯誤的檔名，可能會讓你的應用程式憑證暴露給潛在的攻擊者。

與不受限制的檔案上傳類似，你應該像這樣使用 `basename` 這個 PHP 函式來去除目錄資訊：

```php
Route::get('/download', function(Request $request) {
    return response()->download(storage_path('content/').basename($request->input('filename')));
});
```

## 開放重新導向

開放重新導向（Open Redirection）攻擊本身並不那麼危險，但它們會促成網路釣魚攻擊。

請看下列程式碼：

```php
Route::get('/redirect', function (Request $request) {
   return redirect($request->input('url'));
});
```

這段程式碼會將使用者重新導向到使用者輸入所提供的任何外部 URL。這可能讓攻擊者建立看似安全的 URL，例如 `https://example.com/redirect?url=http://evil.com`。例如，攻擊者可能使用這類 URL 來偽造密碼重設電子郵件，並引導受害者在攻擊者的網站上洩露他們的憑證。

## 跨站請求偽造（CSRF）

[跨站請求偽造（Cross-Site Request Forgery，CSRF）](https://owasp.org/www-community/attacks/csrf)是一種攻擊，當使用者已通過驗證時，惡意網站、電子郵件、部落格、即時訊息或程式，讓使用者的網頁瀏覽器在受信任的網站上執行非預期的動作。

Laravel 內建提供 CSRF 防護，透過其 CSRF 權杖驗證中介軟體，預設屬於 `web` 中介軟體群組，所以 `routes/web.php` 中的路由是受保護的。請保持它為啟用（[Laravel: CSRF protection](https://laravel.com/docs/12.x/csrf#preventing-csrf-requests)）。

接著，對於你所有的 `POST` 請求表單，可以使用 `@csrf` blade 指令來產生隱藏的 CSRF 輸入權杖欄位：

```html
<form method="POST" action="/profile">
    @csrf

    <!-- Equivalent to... -->
    <input type="hidden" name="_token" value="{{ csrf_token() }}" />
</form>
```

對於 AJAX 請求，你可以設定 [X-CSRF-Token 標頭](https://laravel.com/docs/csrf#csrf-x-csrf-token)。

Laravel 也讓你可以將某些 URI 排除在 CSRF 防護之外（[Laravel: excluding URIs](https://laravel.com/docs/12.x/csrf#csrf-excluding-uris)）。只應排除以其他方式驗證的無狀態路由，例如 webhook，因為任何其他被排除的路由都可能受到 CSRF 攻擊。

## 指令注入

指令注入（Command Injection）漏洞涉及執行以未跳脫的使用者輸入資料所建構的 shell 指令。

例如，下列程式碼對使用者提供的網域名稱執行 `whois`：

```php
public function verifyDomain(Request $request)
{
    exec('whois '.$request->input('domain'));
}
```

當 PHP 函式庫可以執行該操作時，應避免呼叫作業系統指令。如果必須使用行程，請保持執行檔固定，並使用[帶有引數陣列的 Symfony Process](https://symfony.com/doc/current/components/process.html#using-features-from-the-os-shell)分別傳遞引數。在將網域傳給 `whois` 之前，先依預期的格式驗證它；分開引數並不能阻止某個值被解讀為指令選項。關於此殘留的風險，請見[引數注入（Argument Injection）](OS_Command_Injection_Defense_Cheat_Sheet.md#argument-injection)。

不要使用 [`escapeshellcmd()`](https://www.php.net/manual/en/function.escapeshellcmd.php) 來取代分開引數：它仍然允許額外的引數。如果無法避免呼叫 shell，[`escapeshellarg()`](https://www.php.net/manual/en/function.escapeshellarg.php) 可以跳脫單一引數，但你仍必須驗證其對被呼叫程式的意義。

## 其他注入

物件注入、eval 程式碼注入與 extract 變數劫持攻擊，涉及對不受信任的使用者輸入資料進行反序列化、求值，或使用 `extract` 函式。

一些例子如下：

```php
unserialize($request->input('data'));
eval($request->input('data'));
extract($request->all());
```

一般而言，避免將任何不受信任的輸入資料傳給這些危險的函式。

## 速率限制

Laravel 提供內建機制，保護你的路由免受過多請求與潛在的濫用。

實作速率限制的兩種主要方式是：

1. **`throttle` 中介軟體** – 內建的中介軟體，可以直接套用到路由或路由群組。
2. **`RateLimiter::for()`** – 讓你以更大的彈性定義自訂的速率限制規則。

以下是有效套用速率限制的主要方式：

### 1. 依路由

使用 `throttle` 中介軟體，直接對單一路由套用限制：

```php
Route::get('/profile', function () {
    return 'User profile';
})->middleware('throttle:10,1'); // 10 requests per minute
```

### 2. 依路由群組

對一組路由套用限制：

```php
Route::middleware('throttle:20,1')->group(function () {
    Route::get('/posts', fn () => 'Posts');
    Route::get('/comments', fn () => 'Comments');
});
```

### 3. 自訂速率限制器

使用 `RateLimiter::for()` 在 `RouteServiceProvider` 中定義自訂的速率限制器：

```php
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Support\Facades\RateLimiter;

RateLimiter::for('custom-limit', function ($request) {
    return Limit::perMinute(5)->by($request->user()?->id ?: $request->ip());
});
```

將自訂限制器套用到你的路由：

```php
Route::middleware('throttle:custom-limit')->get('/dashboard', fn () => 'Dashboard');
```

### 4. 全域 API／Web 速率限制

Laravel 也可以透過將 `throttle` 中介軟體加到整個路由群組（例如 `api` 或 `web`），對該群組套用速率限制。要在哪裡註冊取決於應用程式的架構與 Laravel 版本，所以請依你的版本遵循[中介軟體群組文件](https://laravel.com/docs/12.x/middleware#laravels-default-middleware-groups)。不要假設 `api` 群組已經有限制：在以 Laravel 11 或更新版本建立的應用程式中，它只包含 `SubstituteBindings`，所以請明確加入限制。

更多詳細資訊，請參閱 Laravel 官方文件的[速率限制](https://laravel.com/docs/12.x/routing#rate-limiting)。

## 安全標頭

你應該考慮在你的網頁伺服器或 Laravel 應用程式中介軟體中加入下列安全標頭：

- X-Frame-Options
- X-Content-Type-Options
- Strict-Transport-Security（僅適用於僅使用 HTTPS 的應用程式）
- Content-Security-Policy

更多資訊請參考 [OWASP secure headers project](https://owasp.org/www-project-secure-headers/)。

## 參考資料

- [Laravel Documentation on Authentication](https://laravel.com/docs/authentication)
- [Laravel Documentation on Authorization](https://laravel.com/docs/authorization)
- [Laravel Documentation on CSRF](https://laravel.com/docs/csrf)
- [Laravel Documentation on Validation](https://laravel.com/docs/validation)
