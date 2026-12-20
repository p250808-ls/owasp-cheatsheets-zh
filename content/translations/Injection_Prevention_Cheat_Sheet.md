# 注入攻擊防護 Cheat Sheet

## 簡介

本文旨在提供清楚、簡單、可執行的指引，協助你預防應用程式中的注入（injection）缺陷。注入攻擊（例如 [SQL Injection](https://owasp.org/www-community/attacks/SQL_Injection)）非常常見，令人遺憾。

應用程式的可取得性（accessibility）是防護與預防注入缺陷的重要因素。一間公司／企業內，只有少數應用程式是自行開發的，大多數應用程式來自外部。開放原始碼的應用程式至少有機會自行修正問題，但閉源的應用程式則需要用不同的方式處理注入缺陷。

注入缺陷發生在應用程式把不受信任的資料傳送給直譯器（interpreter）時。注入缺陷非常普遍，在舊有程式碼中尤其常見，經常出現在 SQL 查詢、LDAP 查詢、XPath 查詢、作業系統指令、程式引數等地方。注入缺陷在檢視程式碼時很容易發現，但透過測試則較難發現。掃描器與模糊測試工具（fuzzer）可以協助攻擊者找到它們。

依據可取得性的不同，必須採取不同的行動來修復。最好的做法永遠是在原始碼本身修正，甚至重新設計應用程式的某些部分。但如果無法取得原始碼，或修復舊系統根本不符經濟效益，那麼只有虛擬修補（virtual patching）才說得通。

## 應用程式類型

公司內通常可以看到三類應用程式。需要用這 3 種類型來判斷，要採取哪些行動才能預防／修復注入缺陷。

### A1：新應用程式

處於設計階段或早期開發階段的新網頁應用程式。

### A2：上線運作的開放原始碼應用程式

已上線運作、且可以輕易調整的應用程式。模型—檢視—控制器（MVC）型的應用程式，只是架構容易存取的其中一個例子。

### A3：上線運作的閉源應用程式

已上線運作、但無法修改或只能勉強修改的應用程式。

## 注入的形式

請依據你的應用程式所使用的查詢語言或直譯器，參考對應的指引：

| 類型 | 時機 | 參考資料 |
|------|------|-----------|
| SQL 注入 | 組建 SQL 查詢 | [SQL Injection Prevention](SQL_Injection_Prevention_Cheat_Sheet.md) 與 [Query Parameterization](Query_Parameterization_Cheat_Sheet.md) |
| 物件關聯對映器（ORM）查詢注入 | 使用 Hibernate、JPA、LINQ 等工具組建查詢字串 | [SQL Injection Prevention](SQL_Injection_Prevention_Cheat_Sheet.md) 與 [Query Parameterization](Query_Parameterization_Cheat_Sheet.md) |
| NoSQL 注入 | 為 NoSQL 資料庫組建查詢 | [NoSQL Security](NoSQL_Security_Cheat_Sheet.md) |
| 跨站腳本攻擊（XSS） | 把不受信任的資料放進瀏覽器內容 | [Cross Site Scripting Prevention](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)、[DOM based XSS Prevention](DOM_based_XSS_Prevention_Cheat_Sheet.md) 與 [XSS Filter Evasion](XSS_Filter_Evasion_Cheat_Sheet.md) |
| LDAP 注入 | 組建 LDAP 查詢 | [LDAP Injection Prevention](LDAP_Injection_Prevention_Cheat_Sheet.md) |
| XPath 注入 | 組建 XPath 查詢 | [XPath Injection Prevention](XPath_Injection_Prevention_Cheat_Sheet.md) |
| 作業系統指令注入 | 呼叫作業系統指令 | [OS Command Injection Defense](OS_Command_Injection_Defense_Cheat_Sheet.md) |
| 引數注入 | 把不受信任的輸入當作指令引數傳遞 | [Argument Injection](OS_Command_Injection_Defense_Cheat_Sheet.md#argument-injection) |

Java 專屬的指引，請參閱 [Injection Prevention in Java](Injection_Prevention_in_Java_Cheat_Sheet.md)。

### 查詢語言

#### XPath 注入

防禦方式與參數化查詢範例，請參閱 [XPath Injection Prevention Cheat Sheet](XPath_Injection_Prevention_Cheat_Sheet.md)。

### 腳本語言

網頁應用程式使用的所有腳本語言，都有某種形式的 `eval` 呼叫，會在執行階段接收程式碼並執行。如果程式碼是以未經驗證、未經跳脫的使用者輸入組成，就可能發生程式碼注入，讓攻擊者破壞應用程式邏輯，最終取得本機存取權。

每次使用腳本語言時，這個「高階」腳本語言的實際實作，都是用 C 之類的「低階」語言完成的。如果腳本語言在資料處理程式碼中有缺陷，就可能被利用「[Null Byte Injection](http://projects.webappsec.org/w/page/13246949/Null%20Byte%20Injection)」攻擊手法存取記憶體中的其他區域，進而攻擊成功。

### 作業系統指令

防禦方式、引數注入，以及各語言的範例，請參閱 [OS Command Injection Defense Cheat Sheet](OS_Command_Injection_Defense_Cheat_Sheet.md)。

### 網路協定

網頁應用程式經常與網路常駐程式（如 SMTP、IMAP、FTP）通訊，使用者輸入會成為通訊串流的一部分。在這種情況下，可以注入指令序列來濫用已建立的連線階段。

## 注入防護規則

### 規則 \#1（進行適當的輸入驗證）

進行適當的輸入驗證。建議搭配正規化（canonicalization）進行正面表列（allowlist）式的輸入驗證，但它**不是完整的防禦**，因為許多應用程式的輸入本來就需要特殊字元。

### 規則 \#2（使用安全的 API）

首選做法是使用安全的 API，它能完全避免使用直譯器，或提供參數化介面。要小心像預存程序（stored procedure）這類 API：它們雖然是參數化的，但底層仍可能引入注入問題。

### 規則 \#3（依情境跳脫使用者資料）

如果沒有可用的參數化 API，你應該使用該直譯器專屬的跳脫語法，謹慎地跳脫特殊字元。

## 參考資料

- [Oracle JDBC: Using Prepared Statements](https://docs.oracle.com/javase/tutorial/jdbc/basics/prepared.html)
