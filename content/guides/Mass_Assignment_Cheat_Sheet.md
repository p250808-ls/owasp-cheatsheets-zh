---
title_zh: 大量賦值（Mass Assignment）
category: authz
level: 入門
summary: 避免框架把請求參數自動塞進物件，讓攻擊者偷偷改到 isAdmin 這類不該改的欄位。
---

## 一句話重點

只讓使用者能改的欄位進得來，其他欄位一律用白名單擋掉。

## 白話解釋

想像你去銀行填「修改聯絡資料」的表單，上面只有姓名、電話、Email。但櫃台人員有個偷懶的習慣：你在紙上多寫一行「身分：VIP 管理員」，他也照單全收，直接輸入電腦。這就是大量賦值（Mass Assignment）：許多框架為了方便開發，會把 HTTP 請求裡的參數自動對應（綁定）到程式裡的物件欄位，開發者不用一個個手動寫。

問題在於，攻擊者可以在請求中「多加」開發者沒打算開放的參數。只要名稱猜對（例如 isAdmin、role、owner），這些欄位就會被覆寫。攻擊者不需要看到原始碼，欄位名稱常常可以猜，或從其他回應中發現。

後果可能很嚴重：一般使用者把自己升級成管理員、改掉帳號擁有者，甚至像 2012 年的 GitHub 事件：使用者能把自己的公開金鑰上傳到任何組織，進而修改別人的程式庫。

這個漏洞在不同框架有不同名字：Rails 與 NodeJS 叫 Mass Assignment，Spring MVC 與 ASP.NET MVC 叫 Autobinding，PHP 叫 Object injection。

## 核心觀念

- **使用專用的輸入物件（DTO）**：另外建一個只含「使用者可編輯欄位」的資料傳輸物件（DTO），不要把請求直接綁到資料庫或領域物件上。
- **明確白名單（allow-list）**：綁定到有額外欄位的物件時，明列允許的欄位，例如 Spring 的 `setAllowedFields`、Laravel 的 `$fillable`。
- **不要只靠黑名單**：黑名單（如 `setDisallowedFields`、`$guarded`）一旦漏掉新增或被忽略的敏感欄位就破功，原文把它當成既有系統常見做法的示範，不是建議的設計。
- **注意巢狀物件**：要檢查綁定機制會暴露哪些輸入，包含物件裡面的物件；不一定要有空建構子才會中招。
- **框架各有解法**：Rails 用 Strong Parameters，Mongoose 可用 `_.pick` 挑欄位，Spring、Laravel、Django、ASP.NET、Jackson、GSON 等也都有各自機制。
- **不能取代授權**：DTO 與白名單只限制「哪些欄位能寫」，不代表這個人有權限改「這筆資料」，仍要做每次請求的授權檢查。

## 實際例子

某網站註冊表單只有 userid、password、email，但後端的 User 物件還有 `isAdmin` 欄位，控制器直接收整個物件：

```java
// ❌ 不安全：請求裡多帶 isAdmin=true 就會被綁進去
@RequestMapping(value = "/addUser", method = RequestMethod.POST)
public String submit(User user) {
   userService.add(user);
   return "successPage";
}
```

攻擊者送出 `userid=bobbytables&password=...&email=...&isAdmin=true`，就成了管理員。

```java
// ✅ 安全：DTO 裡根本沒有 isAdmin
public class UserRegistrationFormDTO {
 private String userid;
 private String password;
 private String email;
}
```

另一個做法是在 Spring 用 `binder.setAllowedFields("userid", "password", "email")` 列出白名單。

## 自我檢查清單

- [ ] 控制器接收請求時，是否直接綁定到資料庫模型或領域物件？
- [ ] 每個「新增／修改」的 API 是否使用只含可編輯欄位的 DTO 或白名單？
- [ ] 角色、權限、擁有者、餘額、是否驗證過等敏感欄位，是否絕對無法由請求直接設定？
- [ ] 是否避免把黑名單當作唯一防護？
- [ ] 巢狀物件、JSON 欄位是否也經過檢查？
- [ ] 實際測試：在請求加上多餘欄位（如 isAdmin=true），後端是否忽略？
- [ ] 修改資料前，是否仍檢查呼叫者有權限操作該筆資料？

## 常見誤解

- **誤解**：只要前端表單沒有那個欄位，使用者就改不到。
  **事實**：攻擊者可以直接用工具送出任意請求，前端沒顯示不代表後端不會收。
- **誤解**：把 isAdmin 加進黑名單就安全了。
  **事實**：黑名單容易漏掉之後新增的敏感欄位，原文建議以白名單為主。
- **誤解**：用了 DTO 就等於做完授權。
  **事實**：DTO 只限制可寫的欄位，仍要驗證使用者是否有權操作該物件。

## 延伸閱讀

- [授權](Authorization_Cheat_Sheet.md)
- [授權模式](Authorization_Patterns_Cheat_Sheet.md)
- [不安全的直接物件參照（IDOR）](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)
