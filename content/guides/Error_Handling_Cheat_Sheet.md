---
title_zh: 錯誤處理
category: ops
level: 入門
summary: 發生錯誤時只回傳通用訊息，把細節記在伺服器，避免洩漏技術資訊給攻擊者。
---

## 一句話重點

對外回通用錯誤訊息，詳細內容只寫進伺服器日誌。

## 白話解釋

想像小偷在踩點。若你家門口的電表箱貼著「型號、安裝日期、備用鑰匙位置」，他就省下大量功夫。程式的錯誤頁面也一樣：如果直接把例外的堆疊追蹤（stack trace）顯示給使用者，攻擊者可以看到你用的框架與版本、檔案路徑，甚至 SQL 錯誤訊息，這些都是下一步攻擊的線索。

原文舉了兩個例子：一個 Struts2 與 Tomcat 的錯誤頁，暴露了軟體版本；另一個 PHP 錯誤訊息洩漏了網站安裝路徑，也提示了可能的注入點。

原文的目標是：設定一個「全域錯誤處理器」。發生非預期的錯誤時，回傳通用的回應，同時把完整細節記在伺服器端，供開發者調查，而不是給使用者看。

## 核心觀念

- **偵察階段很重要**：攻擊通常從蒐集技術資訊（名稱與版本）開始，未處理的錯誤會幫上忙。
- **全域錯誤處理器**：在執行環境層級（如 Java 的 `web.xml`、Spring 的 `@RestControllerAdvice`、ASP.NET Core 的 `UseExceptionHandler`）統一攔截例外。
- **通用回應，詳細記錄**：回應內容如「發生錯誤，請重試」，細節寫入日誌（見日誌備忘單）。
- **使用標準格式**：API 可使用 RFC 7807／RFC 9457 的 Problem Details 格式，不要在其中放入實作細節。
- **區分 4xx 與 5xx**：4xx 用於客戶端的錯誤（未授權、請求過大），5xx 用於伺服器端未預期的錯誤。
- **監控 5xx**：5xx 通常表示程式對某些輸入會失敗，應持續監控。
- **開發與正式環境分開**：開發模式的偵錯頁面只在開發時使用（如 ASP.NET Core 的 `UseDeveloperExceptionPage`）。
- **窮舉失敗情境**：儘量覆蓋所有可能的失敗模式，5xx 不要夾帶任何會暴露實作的內容。

## 實際例子

情境：使用者在網址帶入 `id=null`，後端 `Integer.parseInt` 丟出例外，整個堆疊追蹤被印到瀏覽器。攻擊者因此知道了框架、類別名稱與 Tomcat 版本。

```text
❌ 不安全的回應
HTTP Status 500 - For input string: "null"
java.lang.NumberFormatException ...
Apache Tomcat/7.0.56
```

```json
✅ 安全的回應（HTTP 500）
{"message": "An error occur, please retry"}
```

Spring 範例概念：用 `@ExceptionHandler(Exception.class)` 攔截，先記錄例外，再回傳 `ProblemDetail`，內容只有通用訊息。ASP.NET Core 則在非開發環境使用 `app.UseExceptionHandler("/api/error")`。

## 自我檢查清單

- [ ] 是否設定了全域錯誤處理器，涵蓋所有未預期例外？
- [ ] 正式環境是否關閉偵錯頁面與詳細錯誤？
- [ ] 回應中是否沒有堆疊追蹤、檔案路徑、SQL 訊息、版本資訊？
- [ ] 完整錯誤是否寫入伺服器日誌，且日誌有存取控制？
- [ ] 4xx 與 5xx 的使用是否合理？
- [ ] 是否監控 5xx 的數量？
- [ ] 框架預設的錯誤頁（例如 Tomcat、IIS）是否已被自訂頁面取代？
- [ ] 是否測試過送出錯誤格式的輸入，確認不會洩漏細節？

## 常見誤解

- **誤解**：錯誤訊息越詳細，使用者越能自助排除問題。
  **事實**：對一般使用者，詳細訊息價值有限，卻是攻擊者的情報來源。
- **誤解**：所有錯誤都回 500 就好。
  **事實**：客戶端造成的錯誤應回 4xx，伺服器未預期的錯誤才回 5xx，這也有助於監控。

## 延伸閱讀

- [日誌記錄](Logging_Cheat_Sheet.md)
- [REST 安全](REST_Security_Cheat_Sheet.md)
- [輸入驗證](Input_Validation_Cheat_Sheet.md)
- [.NET 安全](DotNet_Security_Cheat_Sheet.md)
