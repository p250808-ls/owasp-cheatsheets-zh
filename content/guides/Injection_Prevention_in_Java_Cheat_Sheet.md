---
title_zh: Java 注入防範（已併入 Java 安全）
category: frameworks
level: 入門
summary: 這份文件已搬家，Java 的注入防範內容併入 Java 安全備忘單。
---

## 一句話重點

這份已搬家，請改讀 Java 安全那一份。

## 白話解釋

OWASP 原本有一份專門講 Java 如何防範注入攻擊的文件，後來把內容整合進「Java Security Cheat Sheet」，原檔只留下一行說明，告訴讀者內容已經移過去。所以這份文件本身沒有實質的防禦技巧。

如果你是 Java 開發者，真正要看的是 Java 安全那一份：它談到序列化（Serialization）的風險，以及 SQL 與 JPA 的注入。重點是，就算用了 JPA 或 Hibernate 這類物件關聯對應（ORM）工具，也不代表自動安全，仍可能發生 JPQL／HQL 注入。

## 核心觀念

- **內容已搬移**：原文只寫「這份資訊已移到 Java 安全備忘單」。
- **該去哪看**：Java 專屬的注入與序列化提醒都在 Java 安全那份。
- **通用觀念**：注入的一般性防禦請看注入防範總覽。

## 實際例子

如果你在搜尋時點到這份舊文件，看到只有一行連結，不要以為文件壞了；直接跟著連結走到 Java 安全備忘單即可。學習順序可以是：先讀注入防範總覽，再讀 Java 安全，最後看查詢參數化中的 JPA／Hibernate 範例。

## 自我檢查清單

- [ ] 已閱讀 Java 安全備忘單中的 SQL 與 JPA 注入段落。
- [ ] Java 專案的資料庫查詢是否使用參數化？
- [ ] 使用 ORM 時，是否仍避免把輸入拼進 JPQL／HQL？
- [ ] 是否未對不可信資料做反序列化？

## 常見誤解

- **誤解**：這份文件有獨立的 Java 注入防範細節。
  **事實**：它只是一個指向 Java 安全備忘單的轉址說明。
- **誤解**：用了 Hibernate／JPA 就不會有注入。
  **事實**：Java 安全文件指出 ORM 不是萬用保護，仍需查詢參數化。

## 延伸閱讀

- [Java 安全](Java_Security_Cheat_Sheet.md)
- [注入攻擊防範總覽](Injection_Prevention_Cheat_Sheet.md)
- [查詢參數化](Query_Parameterization_Cheat_Sheet.md)
