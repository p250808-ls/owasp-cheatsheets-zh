---
title_zh: Bean Validation（Java 輸入驗證）
category: frameworks
level: 入門
summary: 在 Java 用註解（如 @Pattern、@Size）宣告驗證規則，一次定義、各層共用。
---

## 一句話重點

用 Bean Validation 註解在 Java 模型上宣告規則，並在入口以 @Valid 觸發驗證。

## 白話解釋

所有來自使用者的資料都不能直接相信：年齡欄位可能被填成一長串文字、留言可能超長、評分可能是 999。輸入驗證就是在資料進入系統時先檢查「格式、長度、範圍」對不對。

在 Java 世界，最常用的做法叫 Bean Validation（又稱 Jakarta Validation）。你不用在每個地方寫一堆 if 判斷，而是直接在資料模型的欄位上貼註解，例如 `@Size(min=10, max=500)` 表示長度要在 10 到 500 之間。之後在控制器收到資料時加上 `@Valid`，框架就會自動檢查。

好處是規則只寫一次，在各層（網頁層、服務層等）都能共用，確保一致，也減少重複的工作。檢查沒通過時，Hibernate Validator 會把錯誤放進 `BindingResult`，開發者再決定如何回應，例如回傳 400。原文的範例錯誤處理很簡化，正式系統應有更完整的記錄與錯誤頁面設計。

## 核心觀念

- **規則只定義一次**：約束與驗證器集中寫在模型，各應用層共用，避免重複與不一致。
- **加入依賴與啟用**：加入 Hibernate Validator，並在 Spring 啟用註解驅動；範例用舊的 `javax.validation`，Jakarta Validation 3.0 改用 `jakarta.validation`，版本要相容。
- **約束可放在多處**：欄位、屬性、類別；Bean Validation 1.1 起還可用於參數、回傳值與建構子。
- **在入口加 @Valid**：把模型傳遞給控制器時加上 `@Valid`，並檢查 `BindingResult`。
- **常用內建約束**：`@Pattern`（正規表示式）、`@Digits`（整數與小數位數）、`@Size`（長度或大小）、`@Past`／`@Future`（日期）、`@Min`／`@Max`（數值範圍）。
- **約束可組合**：例如 `@Min(1)` 加 `@Max(5)` 限制評分在 1 到 5。
- **巢狀物件用級聯驗證**：在巢狀欄位加 `@Valid`，一次驗證整個物件圖。
- **不要使用 @SafeHtml**：該約束已被棄用。
- **自訂錯誤訊息**：用 `message` 指定訊息代碼，由 Spring 的 MessageSource 查表。

## 實際例子

情境：文章標題只能包含英文字母、數字與空白。

```java
// ❌ 不安全：完全不驗證，直接接受任何字串
private String articleTitle;

// ✅ 較安全：宣告規則，並在控制器用 @Valid 觸發
@Pattern(regexp = "[a-zA-Z0-9 ]+")
private String articleTitle;
```

控制器中使用 `postArticle(@Valid Article article, BindingResult result, ...)`，若 `result.hasErrors()` 就回傳 400 與錯誤訊息；否則才繼續處理。

情境二：留言長度限制 `@Size(min = 10, max = 500)`，避免過短或過長的輸入進入系統。

## 自我檢查清單

- [ ] 每個接受使用者輸入的模型欄位是否都有約束註解？
- [ ] 控制器接收模型時是否加上 `@Valid` 並檢查 `BindingResult`？
- [ ] 驗證失敗時是否回傳明確的 400 錯誤，而不是繼續處理？
- [ ] 正規表示式是否採「只允許已知良好格式」的白名單寫法？
- [ ] 巢狀物件是否已加上 `@Valid` 做級聯驗證？
- [ ] 是否避免使用已棄用的 `@SafeHtml`？
- [ ] API 與驗證套件的版本（javax 或 jakarta）是否相容？
- [ ] 錯誤處理是否有適當記錄，而不是只在範例層級處理？

## 常見誤解

- **誤解**：貼了註解就一定會被驗證。
  **事實**：必須在入口以 `@Valid` 觸發，並檢查驗證結果，否則註解不會發揮作用。
- **誤解**：`@Future` 可以驗證日期字串。
  **事實**：需使用支援的日期型別（例如 `java.util.Date`），`@Future` 不會驗證日期字串。
- **誤解**：Bean Validation 能解決所有輸入安全問題。
  **事實**：它是輸入驗證的一種方式，仍需搭配輸出編碼、參數化查詢等其他控制。

## 延伸閱讀

- [輸入驗證](Input_Validation_Cheat_Sheet.md)
- [Java 安全](Java_Security_Cheat_Sheet.md)
- [SQL 注入防範](SQL_Injection_Prevention_Cheat_Sheet.md)
