# Bean Validation Cheat Sheet

## 簡介

本文旨在提供清晰、簡單、可執行的指引，說明如何在你的應用程式中運用 Java Bean Validation 的安全功能。

Bean Validation（又稱 [Jakarta Validation](https://beanvalidation.org/)）是 Java 中最常見的[輸入驗證](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)方式之一。它是一套與應用層無關的驗證規格，讓開發人員能在領域模型（domain model）上定義一組驗證限制條件，然後在應用程式的各個層級中執行這些限制條件的驗證。

這種做法的一個優點是，驗證限制條件及其對應的驗證器只需撰寫一次，因此能減少重複工作並確保一致性：

### 典型的驗證

![Typical](../assets/Bean_Validation_Cheat_Sheet_Typical.png)

### Bean Validation

![JSR](../assets/Bean_Validation_Cheat_Sheet_JSR.png)

## 設定

下列示範性範例使用舊版的 `javax.validation` API（包括其[內建限制條件套件](https://docs.hibernate.org/beanvalidation/spec/1.1/api/javax/validation/constraints/package-summary.html)）搭配 Hibernate Validator。[Jakarta Validation 3.0](https://jakarta.ee/specifications/bean-validation/3.0/jakarta-bean-validation-spec-3.0.html) 使用 `jakarta.validation`；請使用與你的應用程式相容的 API 與實作版本。

將 Hibernate Validator 加入你的 **pom.xml**：

```xml
<dependency>
   <groupId>org.hibernate</groupId>
   <artifactId>hibernate-validator</artifactId>
   <version>USE_LATEST_VERSION</version>
</dependency>
```

在 Spring 的 **context.xml** 中啟用 bean validation 支援：

```xml
<beans:beans ...
   ...
   <mvc:annotation-driven />
   ...
</beans:beans>
```

更多資訊請參閱[設定指南](https://hibernate.org/validator/documentation/getting-started/)

## 基本概念

要開始使用 Bean Validation，你必須在模型中加入驗證限制條件（`@Pattern`、`@Digits`、`@Min`、`@Max`、`@Size`、`@Past`、`@Future`、`@CreditCardNumber`、`@Email`、`@URL` 等），然後在應用程式各層之間傳遞模型時使用 `@Valid` 註解。

限制條件可以套用在數個位置：

- 欄位（Fields）
- 屬性（Properties）
- 類別（Classes）

Bean Validation 1.1 另外還可套用在：

- 參數（Parameters）
- 回傳值（Return values）
- 建構子（Constructors）

為求簡單，以下所有範例都以欄位限制條件為例，且所有驗證皆由控制器（controller）觸發。完整的範例清單請參閱 Bean Validation 文件。

在錯誤處理方面，Hibernate Validator 會回傳一個 `BindingResult` 物件，其中包含 `List<ObjectError>`。以下範例採用簡化的錯誤處理，而可用於正式環境的應用程式則會有更完善的設計，處理日誌記錄與錯誤頁面導向。

## 預先定義的限制條件

### @Pattern

**註解**：

`@Pattern(regexp=,flags=)`

**資料型別**：

`CharSequence`

**用途**：

檢查被註解的字串是否符合正規表示式 regex，並考慮所給的 flag 比對旗標。其他實用的正規表示式請參閱 [OWASP Validation Regex Repository](https://owasp.org/www-community/OWASP_Validation_Regex_Repository)。

**參考**：

[文件](https://docs.jboss.org/hibernate/validator/5.2/reference/en-US/html/ch02.html#section-builtin-constraints)

**模型**：

```java
import javax.validation.constraints.Pattern;

public class Article  {
 //Constraint: One or more ASCII letters, digits, or spaces
 @Pattern(regexp = "[a-zA-Z0-9 ]+")
 private String articleTitle;
 public String getArticleTitle()  {
  return  articleTitle;
 }
 public void setArticleTitle(String  articleTitle)  {
   this.articleTitle  =  articleTitle;
  }

  ...

}
```

**控制器**：

```java
import javax.validation.Valid;
import com.company.app.model.Article;

@Controller
public class ArticleController  {

 ...

 @RequestMapping(value = "/postArticle",  method = RequestMethod.POST)
 public @ResponseBody String postArticle(@Valid  Article  article,  BindingResult  result,
 HttpServletResponse  response) {
  if (result.hasErrors()) {
   String errorMessage  =  "";
   response.setStatus(HttpServletResponse.SC_BAD_REQUEST);
   List<ObjectError> errors = result.getAllErrors();
   for(ObjectError  e :  errors) {
    errorMessage += "ERROR: " +  e.getDefaultMessage();
   }
   return  errorMessage;
  } else {
   return  "Validation Successful";
  }
 }
}
```

### @Digits

**註解**：

`@Digits(integer=,fraction=)`

**資料型別**：

`BigDecimal`、`BigInteger`、`CharSequence`、`byte`、`short`、`int`、`long` 及各基本型別對應的包裝類別；HV 另外支援：任何 Number 的子型別

**用途**：

檢查被註解的值是否為一個數字，其整數位數最多為 integer 位、小數位數最多為 fraction 位

**參考**：

[文件](https://docs.jboss.org/hibernate/validator/5.2/reference/en-US/html/ch02.html#section-builtin-constraints)

**模型**：

```java
import javax.validation.constraints.Digits;

public class Customer {
  //Constraint: Age can only be 3 digits long or less
  @Digits(integer = 3, fraction = 0)
  private int age;

  public int getAge()  {
    return age;
  }

  public void setAge(int age)  {
      this.age = age;
    }

    ...
}
```

**控制器**：

```java
import javax.validation.Valid;
import com.company.app.model.Customer;

@Controller
public class CustomerController  {

 ...

 @RequestMapping(value = "/registerCustomer",  method = RequestMethod.POST)
 public @ResponseBody String registerCustomer(@Valid Customer customer, BindingResult result,
 HttpServletResponse  response) {

  if (result.hasErrors()) {
   String errorMessage = "";
   response.setStatus(HttpServletResponse.SC_BAD_REQUEST);
   List<ObjectError> errors = result.getAllErrors();

   for( ObjectError  e :  errors) {
    errorMessage += "ERROR: "  +  e.getDefaultMessage();
   }
   return  errorMessage;
  } else {
   return  "Validation Successful";
  }
 }
}
```

### @Size

**註解**：

`@Size(min=,` `max=)`

**資料型別**：

`CharSequence`、`Collection`、`Map` 與 `Arrays`

**用途**：

檢查被註解元素的大小是否介於 min 與 max 之間（含邊界）

**參考**：

[文件](https://docs.jboss.org/hibernate/validator/5.2/reference/en-US/html/ch02.html#section-builtin-constraints)

**模型**：

```java
import javax.validation.constraints.Size;

public class Message {

   //Constraint: Message must contain 10 to 500 characters, inclusive
   @Size(min = 10, max = 500)
   private String message;

   public String getMessage() {
      return message;
   }

   public void setMessage(String message) {
      this.message = message;
   }

...
}
```

**控制器**：

```java
import javax.validation.Valid;
import com.company.app.model.Message;

@Controller
public class MessageController {

...

@RequestMapping(value="/sendMessage", method=RequestMethod.POST)
public @ResponseBody String sendMessage(@Valid Message message, BindingResult result,
HttpServletResponse response){

   if(result.hasErrors()){
      String errorMessage = "";
      response.setStatus(HttpServletResponse.SC_BAD_REQUEST);
      List<ObjectError> errors = result.getAllErrors();
      for( ObjectError e : errors){
         errorMessage+= "ERROR: " + e.getDefaultMessage();
      }
      return errorMessage;
   }
   else{
      return "Validation Successful";
   }
}
}
```

### @Past / @Future

**註解**：

`@Past,` `@Future`

**資料型別**：

`java.util.Date`、`java.util.Calendar`、`java.time.chrono.ChronoZonedDateTime`、`java.time.Instant`、`java.time.OffsetDateTime`

**用途**：

檢查被註解的日期是否在過去／未來。請使用受支援的日期型別，例如 `java.util.Date`；[`@Future` 不會驗證日期字串](https://docs.hibernate.org/beanvalidation/spec/1.1/api/javax/validation/constraints/Future.html)。

**參考**：

[文件](https://docs.jboss.org/hibernate/validator/5.2/reference/en-US/html/ch02.html#section-builtin-constraints)

**模型**：

```java
import java.util.Date;
import javax.validation.constraints.Past;
import javax.validation.constraints.Future;

public class DoctorVisit {

   //Constraint: Birthdate must be in the past
   @Past
   private Date birthDate;

   public Date getBirthDate() {
      return birthDate;
   }

   public void setBirthDate(Date birthDate) {
      this.birthDate = birthDate;
   }

   //Constraint: Schedule visit date must be in the future
   @Future
   private Date scheduledVisitDate;

   public Date getScheduledVisitDate() {
      return scheduledVisitDate;
   }

   public void setScheduledVisitDate(Date scheduledVisitDate) {
      this.scheduledVisitDate = scheduledVisitDate;
   }

...
}
```

**控制器**：

```java
import javax.validation.Valid;
import com.company.app.model.DoctorVisit;

@Controller
public class DoctorVisitController {

   ...

   @RequestMapping(value="/scheduleVisit", method=RequestMethod.POST)
   public @ResponseBody String scheduleVisit(@Valid DoctorVisit doctorvisit, BindingResult result,
   HttpServletResponse response){

      if(result.hasErrors()){
         String errorMessage = "";
         response.setStatus(HttpServletResponse.SC_BAD_REQUEST);
         List<ObjectError> errors = result.getAllErrors();
         for( ObjectError e : errors){
            errorMessage+= "ERROR: " + e.getDefaultMessage();
         }
         return errorMessage;
      }
      else{
         return "Validation Successful";
      }
   }
}
```

### 組合限制條件

驗證註解可以用任何適當的方式組合。例如，要指定有效的 reviewRating 值介於 1 到 5 之間，可以這樣寫驗證：

**註解**：

`@Min(value=),` `@Max(value=)`

**資料型別**：

`BigDecimal`、`BigInteger`、`byte`、`short`、`int`、`long` 及各基本型別對應的包裝類別；HV 另外支援：任何 `CharSequence` 的子型別（會評估該字元序列所代表的數值）、任何 Number 的子型別

**用途**：

檢查被註解的值是否大於／小於或等於指定的最小值

**參考：**

[文件](https://docs.jboss.org/hibernate/validator/9.0/reference/en-US/html_single/#section-builtin-constraints)

**模型**：

```java
import javax.validation.constraints.Min;
import javax.validation.constraints.Max;

public class Review {

 //Constraint: Review rating must be between 1 and 5
 @Min(1)
 @Max(5)
 private int reviewRating;

 public int getReviewRating() {
   return reviewRating;
 }

 public void setReviewRating(int reviewRating) {
   this.reviewRating = reviewRating;
}
 ...
}
```

**控制器**：

```java
import javax.validation.Valid;
import com.company.app.model.ReviewRating;

@Controller
public class ReviewController {

   ...

   @RequestMapping(value="/postReview", method=RequestMethod.POST)
   public @ResponseBody String postReview(@Valid Review review, BindingResult result,
   HttpServletResponse response){

      if(result.hasErrors()){
         String errorMessage = "";
         response.setStatus(HttpServletResponse.SC_BAD_REQUEST);
         List<ObjectError> errors = result.getAllErrors();
         for( ObjectError e : errors){
            errorMessage+= "ERROR: " + e.getDefaultMessage();
         }
         return errorMessage;
      }
       else{
         return "Validation Successful";
      }
   }
}
```

### 串聯限制條件

驗證單一 bean 是個好的開始，但 bean 通常是巢狀的，或構成一整張 bean 關係圖。若要一次驗證整張關係圖，請使用 [@Valid](https://docs.jboss.org/hibernate/validator/9.0/reference/en-US/html_single/#_cascaded_validation) 套用串聯驗證

### 額外的限制條件

除了提供完整的 JSR303 限制條件之外，Hibernate Validator 也為了方便而定義了一些額外的限制條件：

- `@CreditCardNumber`
- `@EAN`
- `@Email`
- `@Length`
- `@Range`
- `@ScriptAssert`
- `@URL`

完整清單請參閱這份[清單](https://docs.jboss.org/hibernate/validator/9.0/reference/en-US/html_single/#validator-defineconstraints-hv-constraints)。

請注意，`@SafeHtml` 這個先前有效的限制條件，依據 [Hibernate Validator 6.1.0.Final 與 6.0.18.Final 發行部落格文章](https://in.relation.to/2019/11/20/hibernate-validator-610-6018-released/)已被棄用。請勿使用 `@SafeHtml` 限制條件。

## 自訂限制條件

Bean Validation 最強大的功能之一，就是能定義你自己的限制條件，做到超越內建限制條件所提供的簡單驗證。

建立自訂限制條件超出本指南的範圍。請參閱這份[文件](https://docs.jboss.org/hibernate/validator/)。

## 錯誤訊息

可以在驗證註解中指定訊息 ID，以自訂錯誤訊息：

```java
@Pattern(regexp = "[a-zA-Z0-9 ]+", message="article.title.error")
private String articleTitle;
```

Spring MVC 接著會在已定義的 MessageSource 中查找 ID 為 *article.title.error* 的訊息。更多資訊請參閱這份[文件](https://www.silverbaytech.com/2013/04/16/custom-messages-in-spring-validation/)。

## 參考資料

- [Jakarta Bean Validation 3.0 Specification](https://jakarta.ee/specifications/bean-validation/3.0/jakarta-bean-validation-spec-3.0.html)
- [Hibernate Validator 9.0: Interpolating Constraint Error Messages](https://docs.hibernate.org/validator/9.0/reference/en-US/html_single/#chapter-message-interpolation)
