---
title_zh: 不安全的直接物件參照（IDOR）防範
category: authz
level: 入門
summary: 改個網址上的編號就能看到別人資料的漏洞，以及如何補上物件層級的權限檢查。
---

## 一句話重點

每次存取物件都要檢查「這個人有權限碰這筆資料嗎」。

## 白話解釋

想像一間飯店，房卡上印著房號，而櫃台只看房號就讓你進房，不確認你是不是住客。你把 123 號改成 124 號，就能走進別人的房間。這就是不安全的直接物件參照（Insecure Direct Object Reference，IDOR）。

原文把 IDOR 拆成三個要素：一個物件（帳號、文件、訂單、交易）、一個指向它的參照（ID、UUID、檔名、權杖），以及缺少的物件層級授權檢查。網址 /users/123 改成 /users/124 就看到別人的資料是最典型的情況，但參照也可能藏在表單的隱藏欄位，或是檔名，例如把 annual-report.pdf 換成 financial-statement.pdf。

後果就是使用者能讀取、修改別人的資料，嚴重時還能刪除或匯出。

## 核心觀念

- **根因是缺授權檢查**：不是 ID 長得好不好猜的問題。
- **每次都檢查**：每次存取嘗試都要驗證權限，並用框架推薦的方式在結構上落實。
- **查詢範圍限縮**：用「目前使用者能存取的資料集」去找，而不是全表查。
- **從 Session 取得身分**：盡量不要在網址或表單中暴露識別碼，改由登入狀態判斷使用者。
- **複雜 ID 只是加分**：UUID 或隨機字串能提高猜測難度，但就算 ID 難猜，仍必須做存取檢查；原文建議避免用加密來隱藏 ID，因為很難做得安全。
- **防止洩漏存在與否**：若資源是否存在本身敏感，找不到與無權限應回傳同樣的 404。
- **用多個帳號測試**：建立使用者 A、B，用 A 去存取 B 的物件，涵蓋讀取、新增、更新、刪除、匯出與管理動作。

## 實際例子

Rails 的範例：

```ruby
# ❌ 不安全：搜尋所有專案
@project = Project.find(params[:id])

# ✅ 安全：只在目前使用者的專案中找
@project = @current_user.projects.find(params[:id])
```

Spring Boot 的範例：

```java
// ❌ 不安全：任何人給個 id 就回傳
return documentRepository.findById(id).orElseThrow();

// ✅ 安全：限定擁有者
return documentRepository.findByIdAndOwnerId(id, currentUser().getId())
    .orElseThrow();
```

## 自我檢查清單

- [ ] 每個以 ID、檔名或權杖取得資料的 API，是否都有物件層級授權？
- [ ] 查詢是否限定在目前使用者可存取的資料範圍？
- [ ] 隱藏欄位或請求主體中的 user_id 是否不被直接信任？
- [ ] 是否用兩個帳號互相測試過讀取、更新、刪除與匯出？
- [ ] 無權限與不存在是否回傳相同回應（需要時）？
- [ ] 使用 UUID 時是否仍保留授權檢查？
- [ ] 是否避免用加密來「保護」識別碼？

## 常見誤解

- **誤解**：用 UUID 當 ID 就不會有 IDOR。
  **事實**：原文說明就算 ID 複雜，只要攻擊者取得網址，授權檢查仍是必要的，UUID 只是縱深防禦。
- **誤解**：只有網址上的數字 ID 才有問題。
  **事實**：POST 表單欄位、檔名、帳號、權杖都可能是物件參照。

## 延伸閱讀

- [輸入驗證](Input_Validation_Cheat_Sheet.md)
- [授權](Authorization_Cheat_Sheet.md)
- [大量賦值](Mass_Assignment_Cheat_Sheet.md)
