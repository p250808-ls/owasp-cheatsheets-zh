# Unvalidated Redirects and Forwards Cheat Sheet

## 簡介

當網頁應用程式接受不受信任的輸入，並可能因此將請求重新導向到該輸入中所含的 URL 時，就可能出現未驗證的重新導向（redirect）與轉送（forward）。攻擊者將不受信任的 URL 輸入改成惡意網站後，可能成功發動網路釣魚詐騙並竊取使用者的憑證。

由於被修改過的連結中，伺服器名稱與原網站相同，釣魚攻擊看起來可能更值得信賴。未驗證的重新導向與轉送攻擊，也可以被用來惡意構造一個能通過應用程式存取控制檢查的 URL，進而把攻擊者轉送到他們原本無法存取的特權功能。

## 安全的 URL 重新導向

當我們想要自動將使用者導向另一個頁面（不需要訪客執行點擊超連結之類的動作）時，你可能會實作類似下列的程式碼：

Java

```java
response.sendRedirect("http://www.mysite.com");
```

PHP

```php
<?php
/* Redirect browser */
header("Location: http://www.mysite.com");
/* Exit to prevent the rest of the code from executing */
exit;
?>
```

ASP .NET

```csharp
Response.Redirect("~/folder/Login.aspx")
```

Rails

```ruby
redirect_to login_path
```

Rust actix web

```rust
  Ok(HttpResponse::Found()
        .insert_header((header::LOCATION, "https://mysite.com/"))
        .finish())
```

在上述範例中，URL 是在程式碼中明確宣告的，攻擊者無法操縱。

## 危險的 URL 重新導向

以下範例示範不安全的重新導向與轉送程式碼。

### 危險的 URL 重新導向範例 1

下列 Java 程式碼從名為 `url` 的參數（[GET 或 POST](https://docs.oracle.com/javaee/7/api/javax/servlet/ServletRequest.html#getParameter-java.lang.String-)）取得 URL，並重新導向到該 URL：

```java
response.sendRedirect(request.getParameter("url"));
```

下列 PHP 程式碼從查詢字串（透過名為 `url` 的參數）取得 URL，然後將使用者重新導向到該 URL。此外，這個 `header()` 函式之後的 PHP 程式碼仍會繼續執行，因此如果使用者將瀏覽器設定為忽略重新導向，就可能存取到該頁面其餘的內容。

```php
$redirect_url = $_GET['url'];
header("Location: " . $redirect_url);
```

C\# .NET 的類似有弱點程式碼範例：

```csharp
string url = request.QueryString["url"];
Response.Redirect(url);
```

Rails 中的情況：

```ruby
redirect_to params[:url]
```

Rust actix web

```rust
  Ok(HttpResponse::Found()
        .insert_header((header::LOCATION, query_string.path.as_str()))
        .finish())
```

如果沒有施加任何驗證或額外的方法控制來確認 URL 的可靠性，上述程式碼就容易受到攻擊。這個弱點可能被用在釣魚詐騙中，將使用者重新導向到惡意網站。

如果沒有任何驗證，惡意使用者就可以建立一個超連結，把你的使用者重新導向到未經驗證的惡意網站，例如：

```text
 http://example.com/example.php?url=http://malicious.example.com
```

使用者看到的連結是指向原本受信任的網站（`example.com`），並不會察覺可能發生的重新導向。

### 危險的 URL 重新導向範例 2

[ASP .NET MVC 1 與 2 網站](https://docs.microsoft.com/en-us/aspnet/mvc/overview/security/preventing-open-redirection-attacks)特別容易受到開放式重新導向（open redirection）攻擊。為了避免此弱點，你需要採用 MVC 3。

下方是 ASP.NET MVC 2 應用程式中 LogOn 動作的程式碼。登入成功後，控制器會回傳重新導向到 returnUrl。你可以看到，程式並沒有對 returnUrl 參數進行任何驗證。

`AccountController.cs` 中的 ASP.NET MVC 2 LogOn 動作（前後文請參閱上方提供的 Microsoft Docs 連結）：

```csharp
[HttpPost]
 public ActionResult LogOn(LogOnModel model, string returnUrl)
 {
   if (ModelState.IsValid)
   {
     if (MembershipService.ValidateUser(model.UserName, model.Password))
     {
       FormsService.SignIn(model.UserName, model.RememberMe);
       if (!String.IsNullOrEmpty(returnUrl))
       {
         return Redirect(returnUrl);
       }
       else
       {
         return RedirectToAction("Index", "Home");
       }
     }
     else
     {
       ModelState.AddModelError("", "The user name or password provided is incorrect.");
     }
   }

   // If we got this far, something failed, redisplay form
   return View(model);
 }
```

### 危險的轉送範例

當應用程式允許使用者輸入決定在網站不同部分之間轉送請求時，應用程式必須檢查該使用者是否有權存取該 URL、是否有權執行其提供的功能，以及這是否為恰當的 URL 請求。

如果應用程式沒有執行這些檢查，攻擊者構造的 URL 就可能通過應用程式的存取控制檢查，然後被轉送到通常不被允許的管理功能。

範例：

```text
http://www.example.com/function.jsp?fwd=admin.jsp
```

下列程式碼是一個 Java servlet，它會接收帶有名為 `fwd` 的 URL 參數的 `GET` 請求，並轉送到該 URL 參數所指定的位址。此 servlet 會[從請求中](https://docs.oracle.com/javaee/7/api/javax/servlet/ServletRequest.html#getParameter-java.lang.String-)取得該 URL 參數值，並在回應瀏覽器之前於伺服器端完成轉送處理。

```java
public class ForwardServlet extends HttpServlet
{
  protected void doGet(HttpServletRequest request, HttpServletResponse response)
                    throws ServletException, IOException {
    String query = request.getQueryString();
    if (query.contains("fwd"))
    {
      String fwd = request.getParameter("fwd");
      try
      {
        request.getRequestDispatcher(fwd).forward(request, response);
      }
      catch (ServletException e)
      {
        e.printStackTrace();
      }
    }
  }
}
```

## 防止未驗證的重新導向與轉送

安全地使用重新導向與轉送，可以透過多種方式達成：

- 直接避免使用重新導向與轉送。
- 若要使用，不要讓使用者輸入決定目的地 URL。
- 可行的話，讓使用者提供簡短名稱、ID 或權杖（token），再由伺服器端對應到完整的目標 URL。
    - 這能提供最高程度的保護，防止攻擊者竄改 URL。
    - 要小心這樣做不會引入列舉（enumeration）弱點，也就是使用者逐一嘗試各個 ID 而找出所有可能的重新導向目標
- 如果無法避免使用者輸入，請確保所提供的**值**是有效的、適合該應用程式，且該使用者**有權**使用。
- 對於本站內的返回 URL，請使用會拒絕非本站目的地的框架輔助工具，例如 [ASP.NET Core LocalRedirect 或 IsLocalUrl](https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects?view=aspnetcore-10.0)。
- 如果必須使用外部目的地，請依下文所述，利用解析後的 URL 元件，明確以允許清單（allow-list）限定已核准的目的地。
- 強制所有重新導向都先經過一個頁面，告知使用者即將離開你的網站，並清楚顯示目的地，由使用者點擊連結確認。

### 驗證 URL

請使用與重新導向 API 及瀏覽器 URL 解讀方式相容、且有持續維護的 URL 解析器。將解析後的協定（scheme）、正規化（canonical）主機名稱與實際連接埠，與明確的允許清單比對；若只允許特定端點，則也要限制路徑。拒絕 userinfo 與有歧義的輸入，並且使用驗證過的 URL 進行重新導向，不要在驗證後再轉換它。不要使用原始的前綴或後綴比對：[GitLab 說明了 userinfo 與誤導性的主機名稱如何繞過此類檢查](https://docs.gitlab.com/development/secure_coding_guidelines/ruby/#feature-specific-mitigations)。從已核准目的地的 ID 在伺服器端對應，仍然比接受任意 URL 更好。

## 參考資料

- [CWE Entry 601 on Open Redirects](https://cwe.mitre.org/data/definitions/601.html)
- [Microsoft: Prevent Open Redirect Attacks in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects?view=aspnetcore-10.0)
