---
title_zh: .NET 安全
category: frameworks
level: 中級
summary: 針對現代 .NET 與 ASP.NET Core 的驗證、授權、輸入處理與部署安全建議。
---

## 一句話重點

用框架內建的 Identity、antiforgery 與編碼機制，別自己重造輪子。

## 白話解釋

ASP.NET Core 已經替你準備好大部分安全零件，就像一間附有消防設備的大樓。真正出事通常不是因為設備不夠，而是設備被關掉、設錯，或自己另外亂接線。原文主張：登入、密碼重設、工作階段管理不要從零寫，直接用 ASP.NET Core Identity 或受支援的身分提供者。

攻擊者的常見手法包括：猜密碼、利用「帳號是否存在」的回應差異、竊取 Cookie、偽造表單請求（CSRF）、注入 SQL、塞入惡意 HTML（XSS）、或餵惡意序列化資料。後果包括帳號被接管、資料外洩，甚至伺服器被控制。

原文也把舊版 .NET Framework 的內容獨立放到最後，提醒新專案應優先用現代 .NET。

## 核心觀念

- **帳號保護**：啟用 Identity 鎖定（lockout），登入時傳 `lockoutOnFailure: true`；另加登入節流與多因素驗證；回應內容與時間要一致，避免洩漏帳號是否存在。
- **密碼**：使用 `PasswordHasher<TUser>`，不要直接呼叫 `KeyDerivation.Pbkdf2`；依硬體評估迭代次數；以長度為主，關閉強制大小寫數字符號的組合規則，並檢查常見與外洩密碼。
- **驗證 Cookie**：`HttpOnly`、`SecurePolicy = Always`、適當的 `ExpireTimeSpan`；敏感變更要更新 security stamp。
- **授權**：用預設要求登入的 fallback policy，公開端點明確標 `[AllowAnonymous]`；資源層級用 `IAuthorizationService.AuthorizeAsync`。
- **重新導向**：用 `LocalRedirect` 或 `Url.IsLocalUrl`，外部網址用白名單。
- **SQL 與 XSS**：用 EF LINQ 或參數化 API；Razor 預設會編碼，避免 `Html.Raw`。
- **CSRF**：Cookie 驗證時使用 antiforgery，MVC 全域註冊 `AutoValidateAntiforgeryTokenAttribute`。
- **序列化**：不用 `BinaryFormatter`，改用 `System.Text.Json`。
- **部署**：機密不進原始碼；正式環境不用 Development 模式；回傳通用錯誤訊息。

## 實際例子

情境：一個後台頁面只加了 `[Authorize]`，任何登入的使用者只要改網址上的訂單編號，就能看到別人的訂單。`[Authorize]` 只確認「有登入」，不確認「這筆資料是你的」。

```csharp
// ❌ 不安全：只檢查登入
[Authorize]
public IActionResult Order(int id) => View(db.Orders.Find(id));

// ✅ 較安全：載入資源後檢查此使用者能否操作
var order = db.Orders.Find(id);
var result = await authz.AuthorizeAsync(User, order, "CanViewOrder");
if (!result.Succeeded) return Forbid();
return View(order);
```

SQL 方面：

```csharp
// ❌ 不安全
db.Users.FromSqlRaw("SELECT * FROM Users WHERE Name = '" + name + "'");
// ✅ 安全
db.Users.FromSqlInterpolated($"SELECT * FROM Users WHERE Name = {name}");
```

## 自我檢查清單

- [ ] 是否使用 ASP.NET Core Identity，且啟用鎖定與多因素驗證？
- [ ] 驗證 Cookie 是否為 HttpOnly 與 Secure？
- [ ] 是否設定了預設要求登入的 fallback policy？
- [ ] 涉及個別資料的操作是否做了資源層級授權？
- [ ] 有沒有 `FromSqlRaw` 串接使用者輸入？
- [ ] 有沒有不必要的 `Html.Raw`、`IgnoreAntiforgeryToken`？
- [ ] 是否完全不使用 `BinaryFormatter`？
- [ ] 正式環境是否不在 Development 模式，且機密來自安全的儲存？

## 常見誤解

- **誤解**：Cookie 設了 `HttpOnly` 就不怕 XSS。
  **事實**：`HttpOnly` 只能防止腳本讀 Cookie，注入的腳本仍可用你的登入狀態發送請求。
- **誤解**：HTML 編碼之後，放在哪裡都安全。
  **事實**：HTML 編碼不適用於 JavaScript、CSS 或 URL 情境，需依情境編碼。
- **誤解**：User Secrets 可以拿來存正式環境機密。
  **事實**：它只適合開發，並未加密儲存。

## 延伸閱讀

- [身分驗證](Authentication_Cheat_Sheet.md)
- [密碼儲存](Password_Storage_Cheat_Sheet.md)
- [授權](Authorization_Cheat_Sheet.md)
- [跨站請求偽造（CSRF）防護](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [反序列化安全](Deserialization_Cheat_Sheet.md)
