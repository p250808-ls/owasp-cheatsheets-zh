# 查詢參數化 Cheat Sheet

## 簡介

[SQL Injection](https://owasp.org/www-community/attacks/SQL_Injection)（SQL 注入）是最危險的網頁漏洞之一。依據 [OWASP Top 10:2025](https://owasp.org/Top10/2025/A05_2025-Injection/)，它被歸類於 A05:2025-Injection。

它之所以構成嚴重威脅，是因為 SQL 注入讓惡意攻擊者的程式碼得以改變網頁應用程式 SQL 敘述的結構，進而竊取資料、修改資料，甚至可能促成對底層作業系統的命令注入。

另請參閱 [SQL Injection Prevention Cheat Sheet](SQL_Injection_Prevention_Cheat_Sheet.md)。

## 參數化查詢範例

預防 SQL 注入最好的方式，是使用[*參數化查詢*](SQL_Injection_Prevention_Cheat_Sheet.md)。下表以實際的程式碼範例，示範如何在大多數常見的網頁程式語言中建立參數化查詢。這些程式碼範例的目的，是向網頁開發人員示範：在網頁應用程式內建立資料庫查詢時，如何避免 SQL 注入。

請注意，許多用戶端框架與函式庫提供用戶端的查詢參數化。這些函式庫往往只是以字串串接的方式組出查詢，再把原始查詢送到伺服器。請確保查詢參數化是在伺服器端完成！

### Prepared Statement 範例

#### 使用 Java 內建功能

```java
String custname = request.getParameter("customerName");
String query = "SELECT account_balance FROM user_data WHERE user_name = ? ";  
PreparedStatement pstmt = connection.prepareStatement( query );
pstmt.setString( 1, custname);
ResultSet results = pstmt.executeQuery( );
```

#### 使用 Java 搭配 JPA/Hibernate

```java
// HQL
@Entity // declare as entity;
@NamedQuery(
 name="findByDescription",
 query="FROM Inventory i WHERE i.productDescription = :productDescription"
)
public class Inventory implements Serializable {
 @Id
 private long id;
 private String productDescription;
}

// Use case
// This should REALLY be validated too
String userSuppliedParameter = request.getParameter("Product-Description");
// Perform input validation to detect attacks
List<Inventory> list =
 session.getNamedQuery("findByDescription")
 .setParameter("productDescription", userSuppliedParameter).list();

// Criteria API
// This should REALLY be validated too
String userSuppliedParameter = request.getParameter("Product-Description");
// Perform input validation to detect attacks
Inventory inv = (Inventory) session.createCriteria(Inventory.class).add
(Restrictions.eq("productDescription", userSuppliedParameter)).uniqueResult();
```

#### 使用 .NET 內建功能

```csharp
String query = "SELECT account_balance FROM user_data WHERE user_name = ?";
try {
   OleDbCommand command = new OleDbCommand(query, connection);
   command.Parameters.Add(new OleDbParameter("customerName", CustomerName.Text));
   OleDbDataReader reader = command.ExecuteReader();
   // …
} catch (OleDbException se) {
   // error handling
}
```

#### 使用 ASP .NET 內建功能

```csharp
string sql = "SELECT * FROM Customers WHERE CustomerId = @CustomerId";
SqlCommand command = new SqlCommand(sql);
command.Parameters.Add(new SqlParameter("@CustomerId", System.Data.SqlDbType.Int));
command.Parameters["@CustomerId"].Value = 1;
```

#### 使用 Ruby 搭配 ActiveRecord

```ruby
## Create
Project.create!(:name => 'owasp')
## Read
Project.all(:conditions => "name = ?", name)
Project.all(:conditions => { :name => name })
Project.where("name = :name", :name => name)
## Update
project.update_attributes(:name => 'owasp')
## Delete
Project.delete(:name => 'name')
```

#### 使用 Ruby 內建功能

```ruby
insert_new_user = db.prepare "INSERT INTO users (name, age, gender) VALUES (?, ? ,?)"
insert_new_user.execute 'aizatto', '20', 'male'
```

#### 使用 PHP 搭配 PHP Data Objects

```php
$stmt = $dbh->prepare("INSERT INTO REGISTRY (name, value) VALUES (:name, :value)");
$stmt->bindParam(':name', $name);
$stmt->bindParam(':value', $value);
```

#### 使用 Cold Fusion 內建功能

```coldfusion
<cfquery name = "getFirst" dataSource = "cfsnippets">
    SELECT * FROM #strDatabasePrefix#_courses WHERE intCourseID =
    <cfqueryparam value = #intCourseID# CFSQLType = "CF_SQL_INTEGER">
</cfquery>
```

#### 使用 PERL 搭配 Database Independent Interface

```perl
my $sql = "INSERT INTO foo (bar, baz) VALUES ( ?, ? )";
my $sth = $dbh->prepare( $sql );
$sth->execute( $bar, $baz );
```

#### 使用 Rust 搭配 SQLx
<!-- contributed by GeekMasher -->

```rust
// Input from CLI args but could be anything
let username = std::env::args().last().unwrap();

// Using built-in macros (compile time checks)
let users = sqlx::query_as!(
        User,
        "SELECT * FROM users WHERE name = ?",
        username
    )
    .fetch_all(&pool)
    .await 
    .unwrap();

// Using built-in functions
let users: Vec<User> = sqlx::query_as::<_, User>(
        "SELECT * FROM users WHERE name = ?"
    )
    .bind(&username)
    .fetch_all(&pool)
    .await
    .unwrap();
```

### 預存程序（Stored Procedure）範例

SQL 注入漏洞並非只會出現在你於網頁應用程式中撰寫的 SQL。如果你使用預存程序，並且在其中動態組建 SQL，同樣可能引入 SQL 注入漏洞。

動態 SQL 可以使用繫結變數（bind variables）進行參數化，以確保動態組建的 SQL 是安全的。

以下是在不同資料庫的預存程序中使用繫結變數的一些範例。

#### 使用 PL/SQL 的 Oracle

##### 一般預存程序

沒有建立動態 SQL。傳入預存程序的參數會自然地繫結到它們在查詢中的位置，不需要任何特別處理：

```sql
PROCEDURE SafeGetBalanceQuery(UserID varchar, Dept varchar) AS BEGIN
   SELECT balance FROM accounts_table WHERE user_ID = UserID AND department = Dept;
END;
```

##### 在以 EXECUTE 執行的 SQL 中使用繫結變數的預存程序

繫結變數用來告訴資料庫：這個動態 SQL 的輸入是「資料」，而不可能是程式碼：

```sql
PROCEDURE AnotherSafeGetBalanceQuery(UserID varchar, Dept varchar)
          AS stmt VARCHAR(400); result NUMBER;
BEGIN
   stmt := 'SELECT balance FROM accounts_table WHERE user_ID = :1
            AND department = :2';
   EXECUTE IMMEDIATE stmt INTO result USING UserID, Dept;
   RETURN result;
END;
```

#### 使用 Transact-SQL 的 SQL Server

##### 一般預存程序

沒有建立動態 SQL。傳入預存程序的參數會自然地繫結到它們在查詢中的位置，不需要任何特別處理：

```sql
PROCEDURE SafeGetBalanceQuery(@UserID varchar(20), @Dept varchar(10)) AS BEGIN
   SELECT balance FROM accounts_table WHERE user_ID = @UserID AND department = @Dept
END
```

##### 在以 EXEC 執行的 SQL 中使用繫結變數的預存程序

繫結變數用來告訴資料庫：這個動態 SQL 的輸入是「資料」，而不可能是程式碼：

```sql
PROCEDURE SafeGetBalanceQuery(@UserID varchar(20), @Dept varchar(10)) AS BEGIN
   DECLARE @sql VARCHAR(200)
   SELECT @sql = 'SELECT balance FROM accounts_table WHERE '
                 + 'user_ID = @UID AND department = @DPT'
   EXEC sp_executesql @sql,
                      '@UID VARCHAR(20), @DPT VARCHAR(10)',
                      @UID=@UserID, @DPT=@Dept
END
```

## 參考資料

- [Oracle JDBC: Using Prepared Statements](https://docs.oracle.com/javase/tutorial/jdbc/basics/prepared.html)
- [PHP PDO: Prepared Statements and Stored Procedures](https://www.php.net/pdo.prepared-statements)
