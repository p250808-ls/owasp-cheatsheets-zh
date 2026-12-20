# SQL 注入防範 Cheat Sheet

## 簡介

當不受信任的資料（通常是字串）成為查詢 SQL 語法的一部分，進而改變 SQL 請求的邏輯時，就會發生 SQL 注入（SQL injection）攻擊。

惡意資料可能來自各種來源，例如：

- HTTP 請求（例如來自惡意使用者）；
- LDAP 目錄；
- 收到的電子郵件；
- 第三方 REST API 服務；
- 資料庫本身。

**影響：** 依據資料庫功能與權限的不同，成功的 SQL 注入攻擊可以從資料庫讀取資料、修改資料庫資料（新增／更新／刪除）、對資料庫執行管理操作（例如關閉資料庫管理系統 DBMS）、取回 DBMS 檔案系統中某個既有檔案的內容或將檔案寫入檔案系統，在某些情況下，甚至能執行作業系統命令。

**解決方式：** 將 SQL 結構與其資料值分開定義，再透過資料庫 API 繫結這些值：

- 動態資料值使用參數化查詢（parameterized queries）；
- 動態的資料表名稱、欄位名稱、排序順序（`ASC`、`DESC`）等，使用由應用程式持有的固定選項。

無論資料來自 HTTP 請求、其他服務，或是先前儲存的資料，這些控制措施都適用。

另一類相關的弱點會影響物件關聯對應（ORM）框架，例如 JPA/Hibernate，它們有自己的查詢語言（JPQL/HQL）。使用這些框架的應用程式可能會受到這些查詢語言的注入攻擊：

- JPQL 注入（JPA）；
- HQL 注入（Hibernate）。

其他類型的注入，請參閱 [Injection Prevention Cheat Sheet](Injection_Prevention_Cheat_Sheet.md)。

## 注入範例

### 基本 SQL 注入

下方是 Java 中一個簡單的 SQL 注入缺陷。「customerName」參數被直接串接來建立查詢，攻擊者可以在該查詢中輸入 SQL 程式碼，而應用程式會取用攻擊者的程式碼並在資料庫上執行。

```java
// UNSAFE!
String query = "SELECT account_balance FROM user_data WHERE user_name = '"
    + request.getParameter("customerName") + "'";
Statement statement = connection.createStatement();
ResultSet results = statement.executeQuery(query);
```

如下所述，建議的安全實作會使用參數化查詢，以 `?` 作為值的佔位符：

```java
String query = "SELECT account_balance FROM user_data WHERE user_name = ?";
PreparedStatement statement = connection.prepareStatement(query);
statement.setString(1, customerName);
ResultSet results = statement.executeQuery();
```

像 `tom' or '1'='1` 這樣的輸入，會被當成要比對的字面使用者名稱，而不是附加到查詢上的條件。參數繫結可防止這個值改變 SQL 語法；但它不會決定呼叫者是否可以存取相符的帳戶。

### 預存程序呼叫中的 SQL 注入

SQL 注入同樣可能發生在程序呼叫中：

```java
// UNSAFE
CallableStatement statement = connection.prepareCall("{call sp_updateAccountBalance('" + customerName + "' , " + amount + ")}");
statement.execute();
```

如下所示，建議的實作使用參數化查詢：

```java
CallableStatement statement = connection.prepareCall("{call sp_updateAccountBalance(?,?)}");
statement.setString(1, customerName);
statement.setBigDecimal(2, amount);
statement.execute();
```

雖然這能防止呼叫程序時發生注入，但程序本身仍可能有 SQL 注入弱點，詳見[預存程序與函式內的 SQL 注入](#sql-injection-inside-stored-procedures-and-functions)。

### ORM 查詢語言中的 SQL 注入

某些 ORM 框架（例如 [Hibernate](https://hibernate.org/)）使用專屬的查詢語言，例如 Hibernate Query Language（HQL），也可能遭遇相同的注入問題（[HQL Injection](https://cwe.mitre.org/data/definitions/564.html)）：

```java
// UNSAFE: HQL injection!
Query unsafeHQLQuery = session.createQuery("from Inventory where productID='"+userSuppliedParameter+"'");
```

這裡同樣建議使用參數化查詢作為解決方案：

```java
// Here is a safe version of the same query using named parameters
Query safeHQLQuery = session.createQuery("from Inventory where productID=:productid");
safeHQLQuery.setParameter("productid", userSuppliedParameter);
```

### 預存程序與函式內的 SQL 注入

**繫結程序引數保護的是呼叫本身，而不是在程序內部建構的動態 SQL。**

請使用帶參數的靜態 SQL，或在內部的動態查詢中另外繫結資料值，而不要將它們串接到 SQL 文字中。[Microsoft 的安全動態 SQL 指引](https://learn.microsoft.com/en-us/sql/connect/ado-net/sql/writing-secure-dynamic-sql?view=sql-server-ver17)要求審查會建構 SQL 的程序，並將其命令參數化。

例如，[PostgreSQL 記載了以 `EXECUTE ... USING` 繫結值](https://www.postgresql.org/docs/current/plpgsql-statements.html#PLPGSQL-STATEMENTS-EXECUTING-DYN)，以及以 `format('%I', ...)` 對識別字加上引號。請從由應用程式持有的固定對應表中選取識別字。識別字加引號可保護 SQL 語法，但無法限制應用程式可以查詢哪些資料表。

## 主要防禦措施

建議的做法為：

- 在 SQL 請求中加入動態資料時，使用**參數化查詢**；
- 對於無法參數化的結構性部分（資料表名稱、欄位名稱、排序方向），將使用者的選擇對應到由應用程式持有的固定值所組成的**嚴格允許清單（allow-list）**。

依賴手動跳脫動態輸入很容易出錯，強烈不建議。

### 參數化查詢

將 SQL 結構與其資料值分開定義，並透過資料庫 API 繫結這些值，如[基本 SQL 注入](#basic-sql-injection)範例所示。如果在準備（prepare）查詢之前就將不受信任的值串接進去，這項保護就會失效。

關於多種語言（包括 Java、.NET、Ruby、PHP、Cold Fusion、Perl 與 Rust）的參數化查詢更多範例，請參閱 [Query Parameterization Cheat Sheet](Query_Parameterization_Cheat_Sheet.md)。其他範例可在 [Bobby Tables](https://bobby-tables.com/) 找到。

### 允許清單輸入驗證

參數標記代表的是資料值，而不是資料表名稱、欄位名稱，或 `ASC` 與 `DESC` 等 SQL 關鍵字；請參閱 [PDO 參數標記的限制](https://www.php.net/manual/en/pdo.prepare.php)。請盡可能在程式碼中固定這些結構性選項。當使用者需要在其中做選擇時，請將其選擇對應到該查詢允許使用、由應用程式持有的一小組值，並拒絕其他任何內容。在這個範例中，`tableName` 只能是兩個固定值之一，因此可以附加到查詢中：

```java
String tableName;
switch(PARAM) {
  case "room":
    tableName = "roomTable";
    break;
  case "floor":
    tableName = "floorTable";
    break;
  default:
    throw new InputValidationException("unexpected table name");
}
```

請以相同方式處理所要求的排序方向，將其對應到字面的 `ASC` 或 `DESC`，而不是直接附加所提供的文字。

### 手動跳脫（強烈不建議）

**請勿手動跳脫不受信任的值來建構 SQL 查詢。請改用參數化查詢。**

手動將值跳脫後放入 SQL 字串很容易出錯，而且是嘗試做原本由資料庫驅動程式透過參數繫結處理的事情。它可能因多種原因而失敗，並允許 SQL 注入：

- SQL 跳脫規則並不總是簡單明瞭；
- 不同的 SQL 方言有不同的規則；
- 某些資料庫的設定可能影響跳脫行為（例如 MySQL 的 [NO_BACKSLASH_ESCAPES](https://dev.mysql.com/doc/refman/9.7/en/sql-mode.html#sqlmode_no_backslash_escapes)）。

請以參數繫結取代以跳脫為基礎的查詢建構。

## 強化措施

我們也建議採用以下所有額外的防禦措施，以提供縱深防禦，在 SQL 注入攻擊成功時限制損害。

### 最小權限

為了將成功的 SQL 注入攻擊可能造成的損害降到最低，您應該將環境中每個資料庫帳戶被授予的權限降到最低。請從零開始，判斷您的應用程式帳戶需要哪些存取權限，而不是試圖找出需要拿掉哪些權限。

請確認只需要讀取權限的帳戶，只被授予其所需資料表的讀取權限。請勿將 DBA 或管理員類型的存取權限指派給您的應用程式帳戶。我們了解這樣做很容易，而且這麼做一切都「能運作」，但這非常危險。

#### 將應用程式與作業系統權限降到最低

SQL 注入並不是對您資料庫資料的唯一威脅。攻擊者可以直接將參數值從所呈現的合法值，改成對他們未獲授權、但應用程式本身可能有權存取的值。因此，將授予應用程式的權限降到最低，即使攻擊者並未在其攻擊中使用 SQL 注入，也能降低此類未授權存取嘗試的可能性。

此外，您也應該將 DBMS 所執行的作業系統帳戶之權限降到最低。不要以 root 或 system 身分執行您的 DBMS！大多數 DBMS 開箱即用時都以非常強大的系統帳戶執行。例如，MySQL 在 Windows 上預設以 system 身分執行！請將 DBMS 的作業系統帳戶改成更合適、權限受限的帳戶。

#### 開發時最小權限的細節

如果帳戶只需要存取資料表的一部分，請考慮建立一個檢視表（view）來限制對該部分資料的存取，並讓帳戶存取該檢視表，而不是底層資料表。很少、甚至完全不要授予資料庫帳戶建立或刪除的權限。

如果您採用到處使用預存程序、且不允許應用程式帳戶直接執行自己的查詢的政策，那麼請將這些帳戶限制為只能執行其所需的預存程序。不要直接授予它們對資料庫中資料表的任何權限。

#### 多個資料庫的最小管理權限

Web 應用程式的設計者應避免在 Web 應用程式中使用相同的擁有者／管理員帳戶連線資料庫。不同的 Web 應用程式應使用不同的資料庫使用者。

一般而言，每個需要存取資料庫的獨立 Web 應用程式，都應有一個指定的資料庫使用者帳戶供應用程式連線資料庫使用。如此一來，應用程式設計者便能有良好的存取控制粒度，盡可能降低權限。每個資料庫使用者就只會有其所需資料的查詢（select）權限，並在需要時才有寫入權限。

舉例來說，登入頁面需要資料表中使用者名稱與密碼欄位的讀取權限，但不需要任何形式的寫入權限（不能新增、更新或刪除）。然而，註冊頁面則肯定需要對該資料表的新增權限；只有當這些 Web 應用程式使用不同的資料庫使用者連線資料庫時，才能落實這項限制。

#### 以 SQL 檢視表強化最小權限

您可以使用 SQL 檢視表，透過將讀取權限限制在資料表的特定欄位或多個資料表的聯結，進一步提高存取的粒度。這可能還有其他好處。

例如，產品目錄可以使用一個檢視表，只公開產品名稱與零售價，而省略供應商成本。只授予應用程式的資料庫帳戶對該檢視表的 `SELECT` 權限，而不授予對底層資料表，或其他會暴露被省略欄位的物件的存取權。請確認您的資料庫的檢視表權限規則；例如，[PostgreSQL 通常使用檢視表擁有者的權限來檢查對底層資料表的存取](https://www.postgresql.org/docs/current/sql-createview.html)。

這能限制透過遭入侵的應用程式帳戶所暴露的資料。針對檢視表的查詢仍需要參數化，以防止 SQL 注入。

### 輸入驗證

輸入驗證是對參數繫結的補充，而不是取代。即使資料值通過了型別、長度或格式檢查，仍要繼續繫結所有資料值。驗證某個值並不會讓它安全地串接到 SQL 中，而且對某種 SQL 方言安全的驗證方式，對另一種可能並不安全。請參閱 [Input Validation Cheat Sheet](Input_Validation_Cheat_Sheet.md)。

## 測試與偵測

審查應用程式程式碼與預存程序中的查詢建構方式。檢查不受信任的值是被繫結而非串接到 SQL 中，並檢查動態識別字與排序方向是來自查詢的固定對應。準備（prepare）外層呼叫，並不能證明程序內部的 SQL 是安全的。

請使用 [OWASP Web Security Testing Guide 的 SQL 注入測試](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/07-Input_Validation_Testing/05-Testing_for_SQL_Injection/)進行手動與自動化測試，包括盲注（blind）與帶外（out-of-band）技術。

## 參考資料

- [Oracle JDBC: Using Prepared Statements](https://docs.oracle.com/javase/tutorial/jdbc/basics/prepared.html)
- [PostgreSQL: Executing Dynamic Commands](https://www.postgresql.org/docs/current/plpgsql-statements.html#PLPGSQL-STATEMENTS-EXECUTING-DYN)
- [PHP PDO: Parameter-Marker Limitations](https://www.php.net/manual/en/pdo.prepare.php)
