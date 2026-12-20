---
title_zh: LDAP 注入防範
category: injection
level: 中級
summary: 防止使用者輸入竄改 LDAP 查詢，重點在正確跳脫、最小權限與拒絕空密碼綁定。
---

## 一句話重點

組 LDAP 查詢時，要用正確的跳脫函式處理每個外部輸入。

## 白話解釋

LDAP（輕量目錄存取協定）常用來查公司的員工目錄、做登入驗證，可以想成一本電子通訊錄。LDAP 注入就像在通訊錄查詢單上，偷偷多寫了一個條件，讓系統回傳你本來看不到的資料，甚至通過登入。原理和 SQL 注入類似：程式把使用者輸入直接拼進查詢語句，輸入中的特殊符號就改變了查詢的意思。

原文指出這類攻擊很常見，原因有二：LDAP 缺少像 SQL 那樣普及的參數化查詢介面，而且 LDAP 被廣泛用來驗證使用者身分。後果包括讓未授權的查詢通過，以及竄改目錄樹裡的內容。

LDAP 有兩種需要跳脫的情境：辨別名稱（DN，用來唯一指到某筆資料，像是 cn=Richard Feynman, ou=Physics, dc=Caltech, dc=edu）以及搜尋過濾器（filter，用來依條件查人）。兩者的跳脫規則不同，不能混用。

## 核心觀念

- **主要防禦一：用正確的函式跳脫所有變數**：DN 與搜尋過濾器規則分別定義於 RFC 4514 與 RFC 4515，不要自己寫跳脫程式，使用函式庫（例如 OWASP ESAPI 的 encodeForLDAP、encodeForDN，.NET 的 Encoder.LdapFilterEncode）。
- **DN 要跳脫的字元**：\ # + < > , ; " = 以及前後的空白。
- **搜尋過濾器要跳脫的字元**：* ( ) \ 與 NUL。
- **主要防禦二：使用自動跳脫的框架**：.NET 可用 LINQ to LDAP；Java 也可以用參數化過濾器（{0} 這種佔位符）。
- **輔助防禦：最小權限**：給 LDAP 綁定帳號的權限降到最低，限縮被注入後的損害。
- **輔助防禦：允許清單輸入驗證**：先拒絕不合法的輸入，但這只是補強；若欄位需要特殊字元，要先正規化再驗證。
- **拒絕空密碼**：使用者名稱不為空、密碼為空時，可能形成未驗證的綁定（匿名授權），結果成功並不代表身分正確。
- **已驗證綁定不等於免疫**：就算應用程式用有效憑證綁定，使用者輸入仍可改變過濾器，仍要跳脫。

## 實際例子

情境：登入時以 uid 查詢使用者。攻擊者輸入 `*)(uid=*))(|(uid=*` 這類帶括號與星號的字串，可讓過濾器的邏輯被改寫。

```java
// ❌ 不安全：輸入直接串進過濾器
String filter = "(&(uid=" + userInput + ")(objectClass=person))";
ctx.search("ou=users,dc=example,dc=com", filter, controls);
```

```java
// ✅ 安全：參數化過濾器，輸入會被當作值處理
String filter = "(&(uid={0})(objectClass=person))";
ctx.search("ou=users,dc=example,dc=com", filter, new Object[]{ userInput }, controls);
```

## 自我檢查清單

- [ ] 所有放進 LDAP 查詢的外部輸入是否都經過跳脫或參數化？
- [ ] 是否分辨過濾器與 DN 的情境，並使用對應的跳脫方式？
- [ ] 是否使用函式庫，而非自製跳脫程式？
- [ ] LDAP 綁定帳號是否採最小權限？
- [ ] 使用者名稱與密碼登入時，是否拒絕空密碼？
- [ ] 是否另外做允許清單輸入驗證？
- [ ] 程式碼審查與掃描工具（如 ZAP）是否納入 LDAP 注入檢查？

## 常見誤解

- **誤解**：LDAP 綁定有驗證就不會被注入。
  **事實**：驗證綁定不會阻止使用者輸入改變過濾器，仍然需要跳脫。
- **誤解**：DN 和過濾器用同一種跳脫就可以。
  **事實**：兩者規則不同（RFC 4514 與 RFC 4515），要依使用情境選擇。
- **誤解**：輸入驗證通過就不必跳脫。
  **事實**：原文把允許清單驗證列為輔助防禦，主要防禦仍是跳脫或自動防護的框架。

## 延伸閱讀

- [注入攻擊防範總覽](Injection_Prevention_Cheat_Sheet.md)
- [輸入驗證](Input_Validation_Cheat_Sheet.md)
- [XPath 注入防範](XPath_Injection_Prevention_Cheat_Sheet.md)
- [SQL 注入防範](SQL_Injection_Prevention_Cheat_Sheet.md)
