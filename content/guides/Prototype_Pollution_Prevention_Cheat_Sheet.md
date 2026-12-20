---
title_zh: 原型污染防禦
category: injection
level: 中級
summary: 防止攻擊者竄改 JavaScript 物件原型，造成提權甚至遠端執行程式。
---

## 一句話重點

用 Map／Set 或沒有原型的物件，別讓使用者資料污染所有物件共用的原型。

## 白話解釋

JavaScript 的每個物件都像是「依照同一份公司手冊辦事」：自己沒有的屬性，就去翻原型（prototype）這本共用手冊。原型污染（Prototype Pollution）就是攻擊者想辦法在手冊裡偷偷加一條規則，例如「所有人預設都是管理員」，之後程式裡每個物件都會跟著受影響。

攻擊通常藉由使用者可控的鍵名，像 `__proto__` 或 `constructor.prototype`，被程式碼用來合併、複製或設定物件屬性時一起寫進去。原文提到的後果包含未授權存取資料、提權，甚至遠端程式碼執行。

防禦思路是：不要用「會繼承原型」的普通物件來存放使用者提供的鍵值；改用沒有原型的資料結構，或把原型鎖起來。

## 核心觀念

- **用 `new Set()` 或 `new Map()`**：取代用物件字面量存放清單與設定。
- **必須用物件時用 `Object.create(null)`**：建立不繼承 Object 原型的物件。
- **最後手段 `{__proto__: null}`**：必須用字面量時才使用。
- **`Object.freeze()` 凍結內建原型**：阻止新增、刪除屬性，並讓既有資料屬性不可寫；但只是淺層凍結，且可能與會修改內建原型的函式庫衝突，需先測試。
- **不要只靠 `Object.seal()`**：它只防增刪屬性，既有可寫屬性的值仍可被改。
- **Node.js 旗標 `--disable-proto=delete`**：移除 `__proto__`，屬於縱深防禦；攻擊者仍可能透過 `constructor.prototype` 達成，不能當唯一防線。

## 實際例子

情境：設定合併功能把使用者送來的 JSON 逐一複製到 `options` 物件。攻擊者送出 `{"__proto__": {"isAdmin": true}}`，結果之後程式裡任何物件讀 `obj.isAdmin` 都得到 `true`。

```javascript
// ❌ 不安全：普通物件存放使用者提供的鍵
let allowed = {};
allowed[userKey] = true;

// ✅ 安全：用 Map／Set，或沒有原型的物件
let allowedTags = new Set();
allowedTags.add('b');
if (allowedTags.has('b')) { /* ... */ }

let obj = Object.create(null);
```

## 自我檢查清單

- [ ] 程式中是否有用普通物件字面量保存使用者提供的鍵值？
- [ ] 能否改成 `Map` 或 `Set`？
- [ ] 必須用物件的地方，是否用 `Object.create(null)` 建立？
- [ ] 合併／深層複製／設定屬性的函式，是否可能處理 `__proto__` 與 `constructor` 鍵？
- [ ] 凍結內建原型前，是否測試過相依函式庫的相容性？
- [ ] 是否把 `--disable-proto=delete` 視為額外防護，而非唯一手段？

## 常見誤解

- **誤解**：`Object.seal()` 就能防止原型被改。
  **事實**：seal 不阻止既有可寫屬性的值被修改，不能靠它防污染。
- **誤解**：關掉 `__proto__` 就完全安全。
  **事實**：仍可透過 `constructor.prototype` 污染，這只是縱深防禦。

## 延伸閱讀

- [JavaScript 與 TypeScript 安全](JavaScript_and_TypeScript_Security_Cheat_Sheet.md)
- [Node.js 安全](Nodejs_Security_Cheat_Sheet.md)
- [輸入驗證](Input_Validation_Cheat_Sheet.md)
