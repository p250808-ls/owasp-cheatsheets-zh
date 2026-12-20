# 不安全的直接物件參照（IDOR）防護 Cheat Sheet

## 簡介

不安全的直接物件參照（Insecure Direct Object Reference，IDOR）是一種弱點：攻擊者只要竄改網頁應用程式 URL 或參數中使用的識別碼，就能存取或修改物件。其成因是缺少存取控制檢查，未驗證使用者是否被允許存取特定資料。

IDOR 由三個要素構成：

1. 一個**物件**，例如帳號、文件、客服單、交易或合作夥伴檔案。
2. 指向該物件的**參照**，形式可能是 ID、UUID、帳號、權杖（token）或 slug。
3. **缺少物件層級的授權檢查**，使得使用者能存取或操作其本不應存取的物件。

## 範例

例如，使用者存取自己的個人檔案時，應用程式可能產生如下的 URL：

```text
https://example.org/users/123
```

URL 中的 123 是對資料庫中使用者紀錄的直接參照，通常就是主鍵。如果攻擊者把這個數字改成 124，就取得另一位使用者的資料，代表該應用程式存在不安全的直接物件參照弱點。這是因為應用程式在顯示資料前，沒有妥善檢查使用者是否有權檢視使用者 124 的資料。

有些情況下，識別碼不在 URL 中，而是在 POST 本文中，如下列範例所示：

```html
<form action="/update_profile" method="post">
  <!-- Other fields for updating name, email, etc. -->
  <input type="hidden" name="user_id" value="12345">
  <button type="submit">Update Profile</button>
</form>
```

在這個範例中，應用程式讓使用者提交表單來更新個人檔案，而使用者 ID 放在隱藏欄位中。如果應用程式沒有在伺服器端進行適當的存取控制，攻擊者就能竄改 "user_id" 欄位，在未經授權的情況下修改其他使用者的檔案。

不過，IDOR 並不僅限於使用者檔案與循序編號的 ID。例如：

```http
GET /documents/annual-report.pdf
```

在這個例子中，檔名就是物件參照。如果攻擊者把檔名改成另一份有效的文件，例如：

```http
GET /documents/financial-statement.pdf
```

並因此取得屬於其他使用者的文件，則該應用程式就存在 IDOR 弱點。物件參照不限於數字識別碼，也可能是檔名、帳號、權杖或其他值。

## 識別碼的複雜度

在某些情況下，使用較複雜的識別碼（例如 GUID）可讓攻擊者幾乎不可能猜出有效值。然而，即使識別碼很複雜，存取控制檢查仍然不可或缺。如果攻擊者取得了未授權物件的 URL，應用程式仍應阻擋其存取嘗試。

## 驗證存取控制

測試 IDOR 弱點時，建立多個具有不同授權範圍的使用者帳號會很有幫助。這能讓開發人員與測試人員確認物件層級的授權檢查是否被一致地落實。

例如：

1. 建立使用者 A 與使用者 B。
2. 為每位使用者建立其擁有的物件（文件、客服單、發票等）。
3. 以使用者 A 的身分登入，並嘗試透過修改請求中的物件參照來存取使用者 B 的物件。
4. 驗證無論物件識別碼是否可預測，應用程式都會拒絕未授權的存取。

所有涉及物件參照的操作都應執行此項驗證，包括讀取、建立、更新、刪除、匯出與管理操作。

## 緩解措施

要緩解 IDOR，請對使用者嘗試存取的每個物件實作存取控制檢查。網頁框架通常提供方便實作的方式。此外，可將複雜識別碼作為縱深防禦措施，但請記住，即使使用了這類識別碼，存取控制依然至關重要。

盡可能避免在 URL 與 POST 本文中暴露識別碼，而應從工作階段（session）資訊判斷目前已驗證的使用者。使用多步驟流程時，請把識別碼放在工作階段中傳遞，以防止遭竄改。

依據主鍵查找物件時，請使用該使用者有權存取的資料集。例如在 Ruby on Rails 中：

```ruby
# vulnerable, searches all projects
@project = Project.find(params[:id])

# secure, searches projects related to the current user
@project = @current_user.projects.find(params[:id])
```

每次發生存取嘗試時，都要驗證使用者的權限。請採用你所用網頁框架建議的方式，以結構化的方式實作。

作為額外的縱深防禦措施，可將可枚舉的數字識別碼換成更複雜的隨機識別碼。做法是在資料庫資料表中新增一個存放隨機字串的欄位，並在 URL 中使用這些字串，而不是數字主鍵。另一個選擇是使用 UUID 或其他較長的隨機值作為主鍵。避免對識別碼加密，因為要安全地做到這點相當困難。

## Java 與 Spring Boot 範例

以下示範性的範例假設請求皆已通過驗證，且政策為只有擁有者能讀取文件。`currentUser()` 代表應用程式中從可信任的驗證脈絡取得使用者的輔助函式。請看一個依識別碼回傳文件的 Spring Boot 端點：

```java
@GetMapping("/documents/{id}")
public Document getDocument(@PathVariable Long id) {
    return documentRepository.findById(id).orElseThrow();
}
```

`{id}` 路徑變數由請求者控制，並直接傳入 `findById()`。沒有任何程式碼驗證回傳的文件是否屬於目前已驗證的使用者，因此任何能猜到或取得有效識別碼的使用者，都能讀取其他使用者的文件。

### 修正程式碼

建議使用僅限於目前使用者所擁有文件的查詢。這與上方 Ruby on Rails 所示的限定範圍查詢做法相同：

```java
@GetMapping("/documents/{id}")
public Document getDocument(@PathVariable Long id) {
    return documentRepository.findByIdAndOwnerId(id, currentUser().getId())
        .orElseThrow();
}
```

或者，在取得物件之後明確驗證擁有權：

```java
@GetMapping("/documents/{id}")
public Document getDocument(@PathVariable Long id) {
    Document document = documentRepository.findById(id).orElseThrow();
    if (!document.getOwnerId().equals(currentUser().getId())) {
        throw new AccessDeniedException("Not allowed");
    }
    return document;
}
```

取得後才檢查的做法，能讓呼叫者分辨出「物件不存在」與「物件存在但無權存取」。如果資源是否存在屬於敏感資訊，請使用限定範圍的查詢，並將兩種情況對應到相同的公開回應，例如 [404（Not Found）回應](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.4)。例如，`GET /user/john@example.com` 不應向無權知道的呼叫者透露該帳號是否存在。

若要改用 Spring Security 的 [@PreAuthorize](https://docs.spring.io/spring-security/reference/servlet/authorization/method-security.html)，請先在 Spring 的 `@Configuration` 類別上加上 `@EnableMethodSecurity` 以啟用方法安全性；Spring Boot 的安全性 starter 預設並不會啟用它。下列範例適用於由 Spring 管理的元件，並假設應用程式提供了檢查擁有權的 `documentAuthorizationService`：

```java
@PreAuthorize("@documentAuthorizationService.isOwner(#id, authentication.name)")
@GetMapping("/documents/{id}")
public Document getDocument(@PathVariable Long id) {
    return documentRepository.findById(id).orElseThrow();
}
```

## 參考資料

- [CWE-639: Authorization Bypass Through User-Controlled Key](https://cwe.mitre.org/data/definitions/639.html)
- [OWASP WSTG: Testing for Insecure Direct Object References](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/05-Authorization_Testing/04-Testing_for_Insecure_Direct_Object_References/)
