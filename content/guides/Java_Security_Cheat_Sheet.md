---
title_zh: Java 安全
category: frameworks
level: 入門
summary: Java 應用要特別留意的反序列化風險與 SQL／JPA 注入。
---

## 一句話重點

別反序列化不可信資料，ORM 也要用參數化查詢。

## 白話解釋

這份文件很短，像是 Java 安全的「目錄」，挑出兩個 Java 特別需要注意的主題，其他細節則指向別的文件。

第一個是序列化（Serialization）。序列化就是把程式裡的物件打包成一串資料，反序列化則是把它還原成物件。就像拆一個別人寄來的包裹：如果裡面藏的是會自動啟動的東西，你一拆就中招。Java 的反序列化可能被利用來執行任意程式碼。原文甚至提醒，連從自己資料庫讀出來的資料也不一定可信，因為資料庫一旦被攻破，攻擊者可以藉此在你的應用程式裡執行程式。

第二個是 SQL 與 JPA 注入。很多人以為用了 JPA 或 Hibernate 這類 ORM 工具就萬無一失，其實不然，仍可能出現 JPQL／HQL 注入，所以查詢參數化依然必要。

## 核心觀念

- **不要反序列化不可信資料**：這是 Oracle 安全編碼指引的建議，可能導致任意程式碼執行。
- **資料庫來源也不全然可信**：被入侵的資料庫可被用來攻擊你的應用程式。
- **ORM 不是護身符**：JPA／Hibernate 仍可能受 JPQL／HQL 注入影響。
- **查詢參數化**：不論原生 SQL 還是 ORM 查詢語言，都要使用參數。
- **相關文件**：JAAS（登入與授權）與 Bean Validation（輸入驗證）另有專文。

## 實際例子

❌ 不安全：把使用者傳來的名稱直接拼進 JPQL。

```java
String q = "SELECT u FROM User u WHERE u.name = '" + name + "'";
em.createQuery(q);
```

✅ 安全：使用具名參數。

```java
em.createQuery("SELECT u FROM User u WHERE u.name = :name")
  .setParameter("name", name);
```

## 自我檢查清單

- [ ] 專案中是否有對外部輸入使用 Java 原生反序列化？
- [ ] 即使來源是資料庫或內部系統，反序列化是否仍有防護？
- [ ] 所有 JPQL／HQL／SQL 是否都使用參數而非字串拼接？
- [ ] 是否閱讀過 Deserialization 與 Query Parameterization 文件？
- [ ] 登入授權是否評估過 JAAS 的使用方式？

## 常見誤解

- **誤解**：自己資料庫裡的資料一定可信。
  **事實**：資料庫若被入侵，惡意資料可在反序列化時觸發程式碼執行。
- **誤解**：用 Hibernate 就不用擔心注入。
  **事實**：只要把輸入拼進查詢字串，ORM 同樣會被注入。

## 延伸閱讀

- [JAAS](JAAS_Cheat_Sheet.md)
- [反序列化](Deserialization_Cheat_Sheet.md)
- [SQL 注入防範](SQL_Injection_Prevention_Cheat_Sheet.md)
- [查詢參數化](Query_Parameterization_Cheat_Sheet.md)
