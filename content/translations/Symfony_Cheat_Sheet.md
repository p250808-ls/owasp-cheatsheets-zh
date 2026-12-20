# Symfony Cheat Sheet

## 簡介

本 Cheat Sheet 旨在為使用 Symfony 框架建構應用程式的開發人員，提供安全方面的提示。
它涵蓋常見的漏洞與最佳實務，以確保你的 Symfony 應用程式是安全的。

雖然 Symfony 內建安全機制，開發人員仍必須了解潛在的漏洞與最佳實務，才能確保所建構的應用程式是安全的。
本指南旨在涵蓋常見的安全問題，強調了解 Symfony 安全功能以及如何有效運用它們的重要性。
無論你是剛接觸 Symfony 的新手，還是想強化自身安全實務的資深開發人員，本文件都是很有價值的資源。
遵循這裡列出的指引，你可以強化 Symfony 應用程式的安全，為使用者與資料創造更安全的數位環境。

## 主要章節

### 跨站腳本（XSS）

跨站腳本（Cross-Site Scripting，XSS）是一種攻擊，惡意的 JavaScript 程式碼被注入到所顯示的變數中。
例如，如果變數 name 的值是 `<script>alert('hello')</script>`，而我們像這樣在 HTML 中顯示它：`Hello {{name}}`，那麼在渲染 HTML 時，被注入的腳本就會被執行。

Symfony 預設搭配 twig 範本，它透過**輸出跳脫（output escaping）**，將包含特殊字元的變數（以 `{{ }}` 敘述包住變數）轉換，自動保護應用程式免受 XSS 攻擊。

```twig
<p>Hello {{name}}</p>
{# if 'name' is '<script>alert('hello!')</script>', Twig will output this:
'<p>Hello &lt;script&gt;alert(&#39;hello!&#39;)&lt;/script&gt;</p>' #}
```

如果你要渲染的變數是受信任的，且包含 HTML 內容，可以使用 *Twig raw filter* 停用輸出跳脫。

```twig
<p>{{ product.title|raw }}</p>
{# if 'product.title' is 'Lorem <strong>Ipsum</strong>', Twig will output
exactly that instead of 'Lorem &lt;strong&gt;Ipsum&lt;/strong&gt;' #}
```

請參閱 [Twig 輸出跳脫文件](https://twig.symfony.com/doc/3.x/api.html#escaper-extension)，了解如何針對特定區塊或整個範本停用輸出跳脫。

關於與 Symfony 無關的其他 XSS 防範資訊，你可以參考 [Cross Site Scripting Prevention Cheatsheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)。

### 跨站請求偽造（CSRF）

Symfony Form 元件會自動在表單中加入 CSRF 權杖，提供針對 CSRF 攻擊的內建保護。
Symfony 會自動驗證這些權杖，無須手動介入就能保護你的應用程式。

預設情況下，CSRF 權杖會以名為 `_token` 的隱藏欄位加入，但可以逐表單以其他設定自訂：

```php
use Symfony\Component\Form\AbstractType;
use Symfony\Component\OptionsResolver\OptionsResolver;

class PostForm extends AbstractType
{

    public function configureOptions(OptionsResolver $resolver): void
    {
        $resolver->setDefaults([
            // ... 
            'csrf_protection' => true,  // enable/disable csrf protection for this form
            'csrf_field_name' => '_csrf_token',
            'csrf_token_id'   => 'post_item', // change arbitrary string used to generate
        ]);
    }

}
```

如果你不使用 Symfony Forms，請遵循 Symfony 的[手動產生與驗證 CSRF 權杖](https://symfony.com/doc/current/security/csrf.html#generating-and-checking-csrf-tokens-manually)方式。首先，安裝 `symfony/security-csrf` 元件：

```bash
composer require symfony/security-csrf
```

在 `config/packages/framework.yaml` 中啟用 CSRF 保護：

```yaml
framework:
    csrf_protection: true
```

接著，請看以下這份 HTML Twig 範本，其中 CSRF 權杖由 `csrf_token()` Twig 函式產生

```twig
<form action="{{ url('delete_post', { id: post.id }) }}" method="post">
    <input type="hidden" name="token" value="{{ csrf_token('delete-post') }}">
    <button type="submit">Delete post</button>
</form>
```

將 `delete_post` 路由設定為接受 `POST`，以符合表單。在其 controller action 一開始，使用與 Twig 相同的權杖 ID（`delete-post`）驗證所提交的權杖。在執行任何狀態變更之前，拒絕缺少或無效的權杖：

```php
$token = $request->request->get('token');
if (!is_string($token) || !$this->isCsrfTokenValid('delete-post', $token)) {
    throw $this->createAccessDeniedException('Invalid CSRF token.');
}
```

這個示意性的檢查假設是一個 `AbstractController` 的 action，且有一個名為 `$request` 的 `Request` 引數。CSRF 驗證並不授權刪除操作：在刪除之前，請另外檢查呼叫者對目標貼文的權限。

你可以在 [Cross-Site Request Forgery (CSRF) Cheat Sheet](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md) 中找到更多與 Symfony 無關的 CSRF 資訊。

### SQL 注入

SQL 注入（SQL Injection）是一種安全漏洞，發生在攻擊者能夠操縱 SQL 查詢，使其執行任意 SQL 程式碼時。
這可讓攻擊者檢視、修改或刪除資料庫中的資料，可能導致未經授權的存取或資料遺失。

Symfony，特別是搭配 Doctrine ORM（Object-Relational Mapping）使用時，透過預備陳述式（prepared statement）參數提供針對 SQL 注入的保護。
有了這點，就較不容易誤寫出未受保護的查詢，但仍有可能發生。
以下範例展示**不安全的 DQL 用法**：

```php
use Doctrine\ORM\EntityManagerInterface;
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\Request;
use Symfony\Component\HttpFoundation\Response;

class ExampleController extends AbstractController {
    
    public function getPost(Request $request, EntityManagerInterface $em): Response
    {
        $id = $request->query->get('id');

        $dql = "SELECT p FROM App\Entity\Post p WHERE p.id = " . $id . ";";
        $query = $em->createQuery($dql);
        $post = $query->getSingleResult();

        // ...
    }
}

```

以下範例展示提供 SQL 注入保護的**正確做法**：

- 使用實體儲存庫（entity repository）的內建方法

```php
$id = $request->query->get('id');
$post = $em->getRepository(Post::class)->findOneBy(['id' => $id]);
```

- 使用 Doctrine DQL 語言

```php
$query = $em->createQuery("SELECT p FROM App\Entity\Post p WHERE p.id = :id");
$query->setParameter('id', $id);
$post = $query->getSingleResult();
```

- 使用 DBAL Query Builder

```php
$qb = $em->createQueryBuilder();
$post = $qb->select('p')
            ->from('posts','p')
            ->where('id = :id')
            ->setParameter('id', $id)
            ->getQuery()
            ->getSingleResult();
```

關於 Doctrine 的更多資訊，你可以參考[其文件](https://www.doctrine-project.org/index.html)。
你也可以參考 [SQL Injection Prevention Cheatsheet](SQL_Injection_Prevention_Cheat_Sheet.md)，了解與 Symfony 或 Doctrine 皆無關的更多資訊。

### 命令注入

命令注入（Command Injection）發生在惡意程式碼被注入應用程式系統並被執行時。
更多資訊請參閱 [Command Injection Defense Cheat Sheet](OS_Command_Injection_Defense_Cheat_Sheet.md)。

請看以下範例，其中使用 exec() 函式移除檔案，卻沒有對輸入做任何跳脫：

```php
use Symfony\Component\HttpFoundation\Request;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\HttpKernel\Attribute\AsController;
use Symfony\Component\Routing\Annotation\Route;

#[AsController]
class ExampleController 
{

    #[Route('/remove_file', methods: ['POST'])]
    public function removeFile(Request $request): Response
    {
        $filename =  $request->request->get('filename');
        exec(sprintf('rm %s', $filename));

        // ...
    }
}
```

在上述程式碼中，沒有對使用者的輸入做任何驗證。想像一下，如果使用者提供像 `test.txt && rm -rf .` 這樣的惡意值，會發生什麼事。為了降低這個風險，建議改用原生 PHP 函式（在此例中是 `unlink()`）或 Symfony Filesystem 元件的 `remove()` 方法，而不要使用 `exec()`。

針對你的情況所適用的特定 PHP 檔案系統函式，你可以參考 [PHP 文件](https://www.php.net/manual/en/refs.fileprocess.file.php)或 [Symfony Filesystem 元件文件](https://symfony.com/doc/current/components/filesystem.html)。

### 開放重新導向

開放重新導向（Open Redirection）是一種安全缺陷，發生在網頁應用程式將使用者重新導向到某個未經驗證的參數所指定的 URL 時。攻擊者利用這個漏洞，將使用者導向惡意網站。

在所提供的 PHP 程式碼片段中：

```php
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\Request;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\HttpKernel\Attribute\MapQueryParameter;
use Symfony\Component\Routing\Annotation\Route;

class ExampleController extends AbstractController 
{

    #[Route('/dynamic_redirect', methods: ['GET'])]
    public function dynamicRedirect(#[MapQueryParameter] string $url): Response 
    {
        return $this->redirect($url);
    }
}
```

該 controller 函式依據 `url` 查詢參數重新導向使用者，卻沒有適當的驗證。攻擊者可以精心製作惡意 URL，將毫無戒心的使用者導向惡意網站。為了防止開放重新導向，請務必在重新導向之前驗證並清理使用者輸入，並避免在重新導向函式中直接使用不受信任的輸入。

### 檔案上傳漏洞

檔案上傳漏洞是應用程式未能妥善驗證與處理檔案上傳時所產生的安全問題。確保檔案上傳被安全地處理，以防止各種類型的攻擊，是很重要的。以下是在 Symfony 中協助緩解此問題的一些一般性指引：

#### 驗證檔案類型與大小

請務必在伺服器端驗證檔案類型，以確保只接受允許的檔案類型。請參閱 [Symfony 驗證文件](https://symfony.com/doc/current/validation.html)。
此外，也請考慮限制上傳檔案的大小，以防止阻斷服務攻擊，並確保你的伺服器有足夠的資源處理上傳。

使用 PHP Attributes 的範例：

```php
use Symfony\Component\HttpFoundation\File\UploadedFile;
use Symfony\Component\Validator\Constraints\File;

class UploadDto
{
    public function __construct(
        #[File(
            maxSize: '1024k',
            mimeTypes: [
                'application/pdf',
                'application/x-pdf',
            ],
        )]
        public readonly UploadedFile $file,
    ){}
}
```

使用 Symfony Form 的範例：

```php
use Symfony\Component\Form\AbstractType;
use Symfony\Component\Form\Extension\Core\Type\FileType;
use Symfony\Component\Form\FormBuilderInterface;
use Symfony\Component\Validator\Constraints\File;

class FileForm extends AbstractType
{
    public function buildForm(FormBuilderInterface $builder, array $options)
    {
        $builder
            ->add('file', FileType::class, [
                'constraints' => [
                    new File([
                        'maxSize' => '1024k', 
                        'mimeTypes' => [
                            'application/pdf',
                            'application/x-pdf',
                        ],
                    ]),
                ],
            ]);
    }
}
```

#### 使用唯一的檔名

確保每個上傳的檔案都有唯一的名稱，以避免覆寫現有的檔案。你可以結合唯一識別碼與原始檔名，來產生唯一的名稱。

#### 安全地儲存上傳的檔案

請將上傳的檔案儲存在公開目錄之外，以防止被直接存取。如果你使用公開目錄儲存它們，請設定你的網頁伺服器拒絕存取該上傳目錄。

請參閱 [File Upload Cheatsheet](File_Upload_Cheat_Sheet.md) 了解更多。

### 目錄遍歷

目錄或路徑遍歷（directory traversal）攻擊的目的，是透過操縱參照檔案的輸入資料，使用「../」*dot-dot-slash* 序列及其變形，或使用絕對檔案路徑，來存取儲存在伺服器上的檔案與目錄。
更多細節請參閱 [OWASP Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)。

你可以透過驗證所請求檔案位置的絕對路徑是否正確，或從檔名輸入中移除目錄資訊，來保護你的應用程式免受目錄遍歷攻擊。

- 以 [`realpath()`](https://www.php.net/manual/en/function.realpath.php) 解析基底目錄與所請求的路徑，並拒絕失敗的情況。在包含關係的檢查中要納入目錄分隔符號，這樣像 `/storage-private` 這樣的同層目錄就不會被誤判為符合 `/storage`。

```php
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\HttpKernel\Attribute\MapQueryParameter;
use Symfony\Component\Routing\Annotation\Route;

class ExampleController extends AbstractController 
{

    #[Route('/download', methods: ['GET'])]
    public function download(#[MapQueryParameter] string $filename): Response 
    {
        $storagePath = $this->getParameter('kernel.project_dir') . '/storage';
        $filePath = $storagePath . '/' . $filename;

        $realBase = realpath($storagePath);
        $realPath = realpath($filePath);

        if ($realBase === false || $realPath === false
            || !str_starts_with($realPath, $realBase . DIRECTORY_SEPARATOR))
        {
            throw $this->createNotFoundException();
        }

        // Use $realPath for the authorized file operation.

    }
}
```

這個示意性的檢查假設不受信任的使用者無法在驗證與檔案存取之間更改目錄或符號連結。請另外檢查呼叫者對所解析檔案的存取權限。

- 使用 PHP *basename* 函式移除目錄資訊

```php
// ...

$storagePath = $this->getParameter('kernel.project_dir') . '/storage';
$filePath = $storagePath . '/' . basename($filename);

// ...
```

### 相依套件漏洞

相依套件漏洞可能讓你的應用程式暴露於各種風險，因此採用最佳實務至關重要。
請讓所有 Symfony 元件與第三方函式庫保持最新。

PHP 的相依性管理工具 Composer，讓更新 PHP 套件變得容易：

```bash
composer update
```

使用多個相依套件時，其中一些可能含有安全漏洞。
為了解決這個問題，Symfony 提供 [Symfony Security Checker](https://symfony.com/doc/current/setup.html#checking-security-vulnerabilities)。這個工具會專門檢查專案中的 *composer.lock* 檔案，找出所安裝相依套件中的任何已知安全漏洞，並處理 Symfony 專案中任何潛在的安全問題。

若要使用 Security Checker，請使用 [Symfony CLI](https://github.com/symfony-cli/symfony-cli) 執行下列命令：

```bash
symfony check:security
```

### 跨來源資源共用（CORS）

CORS 是網頁瀏覽器中實作的一項安全功能，用來控制某個網域中的網頁應用程式，如何請求並與託管於其他網域的資源互動。

在 Symfony 中，你可以使用 `nelmio/cors-bundle` 管理 CORS 政策。這個 bundle 讓你不必更改伺服器設定，就能精確控制 CORS 規則。

若要使用 Composer 安裝，請執行：

```bash
composer require nelmio/cors-bundle
```

對於 Symfony Flex 使用者，安裝時會自動在 `config/packages` 目錄中產生基本的設定檔。請看以下針對以 */API* 前綴開頭之路由的範例設定。

```yaml
# config/packages/nelmio_cors.yaml
nelmio_cors:
    defaults:
        origin_regex: true
        allow_origin: ['*']
        allow_methods: ['GET', 'OPTIONS', 'POST', 'PUT', 'PATCH', 'DELETE']
        allow_headers: ['*']
        expose_headers: ['Link']
        max_age: 3600
    paths:
        '^/api': ~  # ~ means that configurations for this path is inherited from defaults
```

### 與安全相關的標頭

建議在你的回應中加入下列重要的安全標頭，以強化 Symfony 應用程式的安全：

- Strict-Transport-Security
- X-Frame-Options
- X-Content-Type-Options
- Content-Security-Policy
- X-Permitted-Cross-Domain-Policies
- Referrer-Policy
- Clear-Site-Data
- Cross-Origin-Embedder-Policy
- Cross-Origin-Opener-Policy
- Cross-Origin-Resource-Policy
- Cache-Control

若要了解個別標頭的更多細節，請參閱 [OWASP secure headers project](https://owasp.org/www-project-secure-headers/)。

在 Symfony 中，你可以手動加入這些標頭，或透過監聽 [ResponseEvent](https://symfony.com/doc/current/reference/events.html#kernel-response)，自動將它們加到每個回應，也可以設定 Nginx 或 Apache 等網頁伺服器來加入。

```php
use Symfony\Component\HttpFoundation\Request;

$response = new Response();
$response->headers->set('X-Frame-Options', 'SAMEORIGIN');
```

### 工作階段與 Cookie 管理

在 `config/packages/framework.yaml` 的 `framework.session` 下設定工作階段 cookie。對於 HTTPS 應用程式，請明確設定 [`cookie_secure: true`](https://symfony.com/doc/current/reference/configuration/framework.html#cookie-secure)；`auto` 在 HTTP 請求時會將其設為 `false`，並不保證 cookie 是安全的。請保持 [`cookie_httponly: true`](https://symfony.com/doc/current/reference/configuration/framework.html#cookie-httponly)，以防止 JavaScript 讀取該 cookie。

```yaml
framework:
    session:
        cookie_secure: true
        cookie_httponly: true
        cookie_samesite: lax
```

請使用 `cookie_samesite: lax`，或在應用程式的導覽流程允許時使用 `strict`。[SameSite 限制跨站傳送 cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie#samesitesamesite-value)；它並不會隔離所有來源。例如，使用相同協定的同層子網域可以是[同站（same-site）](https://developer.mozilla.org/en-US/docs/Glossary/Site)。對於會變更狀態的請求，仍需保留 CSRF 保護。

[`cookie_lifetime`](https://symfony.com/doc/current/reference/configuration/framework.html#cookie-lifetime) 的單位是秒：`5` 代表五秒，而不是五分鐘。Cookie 到期並不會強制執行伺服器端的工作階段逾時。請依照 [Session Management Cheat Sheet](Session_Management_Cheat_Sheet.md#automatic-session-expiration) 的說明，實作伺服器端的閒置與絕對逾時。

---
在 Symfony 中，工作階段由框架本身管理，依賴的是 Symfony 的工作階段處理機制，而不是透過 php.ini 檔案中的 `session.auto_start = 1` 指令所使用的 PHP 預設工作階段處理。
PHP 中的 `session.auto_start = 1` 指令用於在每個請求時自動啟動工作階段，略過對 `session_start()` 的明確呼叫。然而，使用 Symfony 進行工作階段管理時，建議停用 `session.auto_start`，以避免衝突與非預期的行為。

### 驗證

[Symfony Security](https://symfony.com/doc/current/security.html) 提供強健的驗證系統，包括 provider、firewall 與存取控制，以確保安全且受控的存取環境。驗證設定可在 `config/packages/security.yaml` 中設定。

- **Providers**

    Symfony 的驗證依賴 provider 從資料庫、LDAP 或自訂來源等各種儲存類型中取得使用者資訊。Provider 依據所定義的屬性取得使用者，並載入對應的使用者物件。

    下方範例展示 [Entity User Provider](https://symfony.com/doc/current/security/user_providers.html#security-entity-user-provider)，它使用 Doctrine 依唯一識別碼取得使用者。

    ```yaml
    providers:
        app_user_provider:
            entity:
                class: App\Entity\User
                property: email
    ```

- **Firewalls**

    Symfony 使用 firewall 為應用程式的不同部分定義安全設定。每個 firewall 為傳入的請求定義一組特定的規則與動作。它們透過指定哪些路由或 URL 受到保護、使用哪些驗證機制，以及如何處理未經授權的存取，來保護應用程式的不同區段。Firewall 可以與特定的模式、請求方法、存取控制及驗證 provider 相關聯。

    ```yaml
    firewalls:
        dev: # disable security on routes used in development env
            pattern: ^/(_(profiler|wdt)|css|images|js)/
            security: false
        admin: # handle authentication in /admin pattern routes
            lazy: true
            provider: app_user_provider
            pattern: ^/admin
            custom_authenticator: App\Security\AdminAuthenticator
            logout:
                path: app_logout
                target: app_login
        main: # main firewall that include all remaining routes
            lazy: true
            provider: app_user_provider
    ```

- **Access Control**

    存取控制決定哪些使用者可以存取應用程式的特定部分。這些規則由路徑模式與所需的角色或權限組成。存取控制規則設定在 `access_control` 鍵之下。

    ```yaml
    access_control:
        - { path: ^/admin, roles: ROLE_ADMIN } # only user with ROLE_ADMIN role is allowed
        - { path: ^/login, roles: PUBLIC_ACCESS } # everyone can access this route
    ```

### 錯誤處理資訊洩露

Symfony 有強健的錯誤處理系統。基於安全考量，Symfony 應用程式預設只在開發環境顯示詳細的錯誤訊息。在正式環境中，則顯示通用的錯誤頁面。Symfony 的錯誤處理系統也允許依不同的 HTTP 狀態碼自訂錯誤頁面，提供流暢且具品牌風格的使用者體驗。此外，Symfony 會記錄詳細的錯誤資訊，協助開發人員有效率地找出並解決問題。

關於與 Symfony 無關的錯誤處理，更多資訊請參閱 [Error Handling Cheat Sheet](Error_Handling_Cheat_Sheet.md)。

### 敏感資料

在 Symfony 中，儲存 API 金鑰等設定的最佳方式，是使用環境變數，這些變數取決於應用程式所在的位置。
為了確保敏感值的安全，Symfony 提供*機密管理系統（secrets management system）*，其中的值會額外以密碼學金鑰編碼，並儲存為**機密（secrets）**。

請看一個將 API_KEY 儲存為機密的範例：

要產生一對密碼學金鑰，你可以執行以下命令。私鑰檔案高度敏感，不應提交到儲存庫中。

```bash
bin/console secrets:generate-keys
```

這個命令會在 `config/secrets/env(dev|prod|etc.)` 中為 API_KEY 機密產生一個檔案

```bash
bin/console secret:set API_KEY
```

你可以在程式碼中以與環境變數相同的方式存取機密的值。
請特別注意，如果存在名稱相同的環境變數與機密，**環境變數的值一律會覆寫機密**。

更多細節請參閱 [Symfony Secrets 文件](https://symfony.com/doc/current/configuration/secrets.html)。

### 摘要

- 確保你的應用程式在正式環境中不處於除錯模式。若要關閉除錯模式，請將你的 `APP_ENV` 環境變數設為 `prod`：

    ```ini
    APP_ENV=prod
    ```

- 確保你的 PHP 設定是安全的。關於安全的 PHP 設定，你可以參考 [PHP Configuration Cheat Sheet](PHP_Configuration_Cheat_Sheet.md) 了解更多資訊。

- 確保 SSL 憑證在你的網頁伺服器中已妥善設定，並將其設定為透過把 HTTP 流量重新導向到 HTTPS 來強制使用 HTTPS。

- 實作安全標頭，以強化應用程式的安全態勢。

- 確保檔案與目錄權限設定正確，以將安全風險降到最低。

- 定期備份你的正式資料庫與重要檔案。備妥復原計畫，以便在發生任何問題時快速還原你的應用程式。

- 使用安全檢查工具掃描你的相依套件，找出已知的漏洞。

- 考慮設置監控工具與錯誤回報機制，以便快速發現並處理正式環境中的問題。可以參考 [Blackfire.io](https://www.blackfire.io) 等工具。

## 參考資料

- [Symfony CSRF Documentation](https://symfony.com/doc/current/security/csrf.html)
- [Symfony Twig Documentation](https://symfony.com/doc/current/templates.html)
- [Doctrine Security Documentation](https://www.doctrine-project.org/projects/doctrine-dbal/en/4.5/reference/security.html)
