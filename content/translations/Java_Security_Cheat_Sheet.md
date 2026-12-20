# Java 安全 Cheat Sheet

本 Cheat Sheet 重點說明 Java 應用程式的一些特定主題，並引用相關的 Cheat Sheet 以取得更多細節。

另請參閱：

- [JAAS Cheat Sheet](JAAS_Cheat_Sheet.md)
- [Bean Validation Cheat Sheet](Bean_Validation_Cheat_Sheet.md)

## 序列化

Java 序列化（Serialization）可能被用來觸發任意程式碼執行（[Oracle Secure Coding Guidelines for Java SE, section 8](https://www.oracle.com/java/technologies/javase/seccodeguide.html#8)）：

- 不要反序列化不受信任的資料。
- 即使反序列化來自資料庫的受信任資料，也可能構成安全風險。遭入侵的資料庫可能被利用來在你的應用程式中執行任意程式碼。

關於此主題的更多資訊，請參閱 [Deserialization Cheat Sheet](Deserialization_Cheat_Sheet.md)。

## SQL 與 JPA 注入

關於防範 SQL 注入，請參閱下列 Cheat Sheet：

- [SQL Injection Prevention Cheat Sheet](SQL_Injection_Prevention_Cheat_Sheet.md)；
- [Query Parameterization Cheat Sheet](Query_Parameterization_Cheat_Sheet.md)。

使用 JPA/Hibernate 等 ORM 並不能全面防範注入攻擊。JPA/Hibernate 應用程式仍可能受到 [JPQL/HQL 注入攻擊](https://wstg.owasp.org/latest/11-Injection/01.6-ORM_Injection/)。仍然必須使用參數化查詢。關於 JPA/Hibernate 的用法範例，請參閱 [Query Parameterization Cheat Sheet](Query_Parameterization_Cheat_Sheet.md)。

## 參考資料

- [Oracle: Secure Coding Guidelines for Java SE](https://www.oracle.com/java/technologies/javase/seccodeguide.html#8)
- [OWASP WSTG: ORM Injection](https://wstg.owasp.org/latest/11-Injection/01.6-ORM_Injection/)
