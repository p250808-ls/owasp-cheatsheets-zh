---
title_zh: 查詢參數化
category: injection
level: 入門
summary: 用各語言的範例示範如何以參數化查詢防止 SQL 注入。
---

## 一句話重點

查詢永遠用參數傳值，不要把使用者輸入拼進 SQL 字串。

## 白話解釋

想像你在填一張訂單，格子上寫著「姓名：＿＿」。正常人只會填名字；但攻擊者在格子裡寫「王小明，另外把所有人的訂單都刪掉」，如果櫃台把整段字串當成指令照做，災難就發生了。SQL 注入（SQL Injection）就是這樣：使用者輸入被拼進 SQL 敘述，改變了查詢的結構。

參數化查詢（parameterized query）的做法是把「指令」與「資料」分開：先把 SQL 骨架交給資料庫，空格以 `?` 或 `:name` 佔位，再把使用者輸入當成純資料填進去。不管輸入包含什麼符號，資料庫都只當它是值，而不是指令。

這份文件是範例集，涵蓋 Java、.NET、Ruby、PHP、ColdFusion、Perl、Rust 等語言，並說明預存程序（stored procedure）內如果動態拼 SQL 同樣會有注入風險。SQL 注入在 OWASP Top 10:2025 歸類為 A05:2025-Injection，後果可能是資料外洩、被竄改，甚至延伸為作業系統指令執行。

## 核心觀念

- **使用參數化查詢（預備敘述）**：Java `PreparedStatement`、.NET `SqlParameter`、PHP PDO `bindParam`、Perl `execute`、Rust SQLx `bind` 等。
- **ORM 也要用參數綁定**：JPA/Hibernate 的具名參數（`:productDescription`）與 `setParameter`；Ruby ActiveRecord 的 `where("name = :name", ...)` 或雜湊條件。
- **務必在伺服器端參數化**：許多前端框架的「參數化」其實只是字串串接後再送出原始查詢。
- **預存程序不等於安全**：程序內若動態組出 SQL，一樣有注入風險。
- **動態 SQL 要用綁定變數**：Oracle 用 `EXECUTE IMMEDIATE ... USING`，SQL Server 用 `sp_executesql` 帶參數宣告。
- **仍要做輸入驗證**：範例註解提醒使用者提供的值「還是應該驗證」，作為額外一層防護。

## 實際例子

情境：登入頁用帳號查詢餘額。攻擊者在帳號欄位輸入 `' OR '1'='1`，如果程式把它拼進字串，就會撈出所有人的資料。

```java
// ❌ 不安全：字串拼接
String q = "SELECT account_balance FROM user_data WHERE user_name = '" + custname + "'";

// ✅ 安全：參數化
String query = "SELECT account_balance FROM user_data WHERE user_name = ?";
PreparedStatement pstmt = connection.prepareStatement(query);
pstmt.setString(1, custname);
ResultSet results = pstmt.executeQuery();
```

預存程序中若要動態拼 SQL，也要把輸入當綁定變數（例如 SQL Server 的 `sp_executesql @sql, '@UID VARCHAR(20)', @UID=@UserID`），不能直接把變數串接進去。

## 自我檢查清單

- [ ] 所有查詢是否都使用 `?`、`:name`、`@name` 之類的佔位符？
- [ ] 程式裡是否還有用 `+` 或字串格式化拼接 SQL 的地方？
- [ ] ORM 的原生查詢（HQL、Criteria、`where` 條件）是否都使用參數綁定？
- [ ] 參數化是否發生在伺服器端，而不是前端函式庫？
- [ ] 預存程序中的動態 SQL 是否使用綁定變數？
- [ ] 是否另外做了輸入驗證，作為額外防護？

## 常見誤解

- **誤解**：用了預存程序就不會有 SQL 注入。
  **事實**：程序內若動態拼接 SQL，一樣會被注入；必須使用綁定變數。
- **誤解**：前端框架說有參數化，就安全了。
  **事實**：不少前端函式庫只是字串串接後送出原始查詢，要確認參數化在伺服器端完成。

## 延伸閱讀

- [SQL 注入防禦](SQL_Injection_Prevention_Cheat_Sheet.md)
- [注入防禦](Injection_Prevention_Cheat_Sheet.md)
- [輸入驗證](Input_Validation_Cheat_Sheet.md)
