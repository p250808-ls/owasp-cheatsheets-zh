# 大量賦值（Mass Assignment）Cheat Sheet

## 簡介

### 定義

軟體框架有時允許開發人員自動將 HTTP 請求參數繫結（bind）到程式碼中的變數或物件，讓開發人員更容易使用該框架。但這有時會造成危害。

攻擊者有時可以利用這種做法建立開發人員從未預期的新參數，進而建立或覆寫程式碼中原本不該被動到的變數或物件。

這稱為**大量賦值（Mass Assignment）**弱點。

### 其他名稱

視語言／框架而定，這個弱點有數種[其他名稱](https://cwe.mitre.org/data/definitions/915.html)：

- **Mass Assignment（大量賦值）：** Ruby on Rails、NodeJS。
- **Autobinding（自動繫結）：** Spring MVC、ASP NET MVC。
- **Object injection（物件注入）：** PHP。

### 範例

假設有一個用來編輯使用者帳號資訊的表單：

```html
<form>
     <input name="userid" type="text">
     <input name="password" type="text">
     <input name="email" text="text">
     <input type="submit">
</form>  
```

下面是該表單所繫結的物件：

```java
public class User {
   private String userid;
   private String password;
   private String email;
   private boolean isAdmin;

   //Getters & Setters
}
```

下面是處理該請求的控制器：

```java
@RequestMapping(value = "/addUser", method = RequestMethod.POST)
public String submit(User user) {
   userService.add(user);
   return "successPage";
}
```

下面是一般的請求：

```text
POST /addUser
...
userid=bobbytables&password=hashedpass&email=bobby@tables.com
```

而下面是攻擊手法，我們設定了 `User` 類別實例的 `isAdmin` 屬性值：

```text
POST /addUser
...
userid=bobbytables&password=hashedpass&email=bobby@tables.com&isAdmin=true
```

### 可利用性

當攻擊者可控制的輸入能夠初始化或更新呼叫者無權變更的欄位（例如角色或帳號擁有者）時，大量賦值就可被利用。欄位名稱可以被猜測或探索出來，不需要取得原始碼。[CWE-915](https://cwe.mitre.org/data/definitions/915.html) 以「對可寫入屬性的控制不足」來定義此弱點。

空的建構函式並不是一般性的先決條件。例如，[Spring 同時支援建構函式與 setter 繫結](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-data-binding.html)。請檢視繫結機制會暴露哪些輸入，包括巢狀物件。

### GitHub 案例研究

2012 年，GitHub 因大量賦值而遭駭。有位使用者能把自己的公鑰上傳到任何組織，因而能對其儲存庫進行後續的任何變更。請見 [GitHub 的部落格文章](https://blog.github.com/2012-03-04-public-key-security-vulnerability-and-mitigation/)。

### 解決方案

- 優先使用專用的輸入物件，例如資料傳輸物件（Data Transfer Objects，DTO），只包含呼叫者可以編輯的欄位；請參閱 [Spring 的模型設計指引](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-data-binding.html)。
- 繫結到含有額外屬性的物件時，明確以允許清單（allow-list）限定欄位。
- 不要將封鎖清單（block-list）當成唯一的保護：新增或被忽略的敏感欄位仍然可以被繫結。[CWE-915 建議使用允許清單而非拒絕清單](https://cwe.mitre.org/data/definitions/915.html)。下方的封鎖清單範例是用來說明現有應用程式中會遇到的機制，並非建議的設計。

DTO 與欄位允許清單只限制可寫入的屬性；它們無法取代[針對所請求物件與操作的授權](Authorization_Cheat_Sheet.md#validate-the-permissions-on-every-request)。

## 一般解決方案

架構層面的做法是建立資料傳輸物件，並避免將輸入直接繫結到領域物件。DTO 中只包含使用者應該可以編輯的欄位。

```java
public class UserRegistrationFormDTO {
 private String userid;
 private String password;
 private String email;

 //NOTE: isAdmin field is not present

 //Getters & Setters
}
```

## 各語言與框架的解決方案

### Spring MVC 框架

#### 允許清單

```java
@Controller
public class UserController
{
    @InitBinder
    public void initBinder(WebDataBinder binder, WebRequest request)
    {
        binder.setAllowedFields("userid", "password", "email");
    }
...
}
```

有關專用輸入物件與允許欄位，請參閱 [Spring 的模型設計指引](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-data-binding.html)。

#### 封鎖清單

Spring 將 `disallowedFields` 描述為脆弱的做法，因為欄位可能被遺漏或日後才新增。請優先使用上面的允許清單；此範例只會排除所指名的屬性。

```java
@Controller
public class UserController
{
   @InitBinder
   public void initBinder(WebDataBinder binder, WebRequest request)
   {
      binder.setDisallowedFields("isAdmin");
   }
...
}
```

請參閱 [Spring 資料繫結的限制](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-data-binding.html)。

### NodeJS + Mongoose 函式庫

#### 允許清單

```javascript
var UserSchema = new mongoose.Schema({
    userid: String,
    password: String,
    email : String,
    isAdmin : Boolean,
});

UserSchema.statics = {
    User.userCreateSafeFields: ['userid', 'password', 'email']
};

var User = mongoose.model('User', UserSchema);

_ = require('underscore');
var user = new User(_.pick(req.body, User.userCreateSafeFields));
```

文件請見[這裡](http://underscorejs.org/#pick)。

#### 封鎖清單

```javascript
var massAssign = require('mongoose-mass-assign');

var UserSchema = new mongoose.Schema({
    userid: String,
    password: String,
    email : String,
    isAdmin : { type: Boolean, protect: true, default: false }
});

UserSchema.plugin(massAssign);

var User = mongoose.model('User', UserSchema);

/** Static method, useful for creation **/
var user = User.massAssign(req.body);

/** Instance method, useful for updating**/
var user = new User;
user.massAssign(req.body);

/** Static massUpdate method **/
var input = { userid: 'bhelx', isAdmin: 'true' };
User.update({ '_id': someId }, { $set: User.massUpdate(input) }, console.log);
```

文件請見[這裡](https://www.npmjs.com/package/mongoose-mass-assign)。

### Ruby on Rails 框架

文件請見[這裡](https://guides.rubyonrails.org/v3.2.9/security.html#mass-assignment)。

### Django 框架

文件請見[這裡](https://coffeeonthekeyboard.com/mass-assignment-security-part-10-855/)。

### ASP.NET 框架

文件請見[這裡](https://odetocode.com/Blogs/scott/archive/2012/03/11/complete-guide-to-mass-assignment-in-asp-net-mvc.aspx)。

### PHP Laravel + Eloquent 框架

#### 允許清單

```php
<?php

namespace App;

use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    private $userid;
    private $password;
    private $email;
    private $isAdmin;

    protected $fillable = array('userid','password','email');
}
```

文件請見[這裡](https://laravel.com/docs/5.2/eloquent#mass-assignment)。

#### 封鎖清單

```php
<?php

namespace App;

use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    private $userid;
    private $password;
    private $email;
    private $isAdmin;

    protected $guarded = array('isAdmin');
}
```

文件請見[這裡](https://laravel.com/docs/5.2/eloquent#mass-assignment)。

### Grails 框架

文件請見[這裡](http://spring.io/blog/2012/03/28/secure-data-binding-with-grails/)。

### Play 框架

文件請見[這裡](https://www.playframework.com/documentation/1.4.x/controllers#nobinding)。

### Jackson（JSON 物件對應器）

文件請見[這裡](https://www.baeldung.com/jackson-field-serializable-deserializable-or-not)與[這裡](http://lifelongprogrammer.blogspot.com/2015/09/using-jackson-view-to-protect-mass-assignment.html)。

### GSON（JSON 物件對應器）

文件請見[這裡](https://sites.google.com/site/gson/gson-user-guide#TOC-Excluding-Fields-From-Serialization-and-Deserialization)與[這裡](https://stackoverflow.com/a/27986860)。

### JSON-Lib（JSON 物件對應器）

文件請見[這裡](http://json-lib.sourceforge.net/advanced.html)。

### Flexjson（JSON 物件對應器）

文件請見[這裡](http://flexjson.sourceforge.net/#Serialization)。

## 參考資料

- [Ruby on Rails：Strong Parameters（強參數）](https://guides.rubyonrails.org/action_controller_overview.html#strong-parameters)
- [Spring Framework：DataBinder 安全性考量](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/validation/DataBinder.html)
