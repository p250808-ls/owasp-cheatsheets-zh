---
title_zh: JavaScript 與 TypeScript 安全
category: frameworks
level: 中級
summary: JavaScript／TypeScript 常見陷阱：eval、ReDoS、原型污染、DOM 注入與型別的假安全感。
---

## 一句話重點

別用字串組程式碼，型別不等於驗證，不可信資料要在執行期檢查。

## 白話解釋

JavaScript 非常彈性：能在執行時把字串當程式碼跑、物件可以隨時被改動、型別也不嚴格。這像一間沒有隔間的大辦公室，方便，但也讓一個錯誤輸入更容易闖到不該去的地方。原文涵蓋所有執行 JS／TS 的環境：瀏覽器、混合式 App、Node.js 等。

TypeScript 看起來更安全，但型別在程式執行時會被抹掉，所以面對惡意或格式錯誤的外部資料，它什麼都擋不住。很多人因此產生「已經有型別就安全」的錯覺。

攻擊者則可能利用 eval 執行任意程式碼、用特製字串讓正規表示式卡死伺服器（ReDoS）、塞入 __proto__ 這類鍵值污染原型，或把惡意字串塞進 innerHTML 造成 XSS。

## 核心觀念

- **不要把字串當程式碼**：避免 eval、new Function、with，以及帶字串參數的 setTimeout／setInterval；解析資料用 JSON.parse。可用 lint 規則（no-eval 等）與 CSP（不允許 unsafe-eval）強制。
- **防 ReDoS**：避免巢狀量詞如 (a+)+，先限制輸入長度，不符合就拒絕；優先用成熟的驗證函式庫。
- **嚴格模式是衛生習慣**：它把靜默錯誤變成例外，但不能解決注入、XSS 或原型污染。
- **防原型污染**：不要把不可信輸入丟進遞迴合併或依路徑設值的函式，拒絕 __proto__、constructor、prototype；字典用 Map 或 Object.create(null)。
- **DOM 輸出安全**：用 textContent 與 createElement，不用 innerHTML；必須渲染 HTML 時用允許清單的消毒器並啟用 Trusted Types。
- **框架的繞過入口要小心**：React 的 dangerouslySetInnerHTML、Vue 的 v-html、Angular 的 bypassSecurityTrustHtml 都不可接收不可信輸入。
- **postMessage 要驗證來源**：接收端檢查 event.origin（允許清單）與資料格式；傳送端指定確切的 targetOrigin，敏感資料不可用 "*"。
- **TypeScript 注意事項**：any 是每個檢查的漏洞，優先用 unknown；as 與 ! 不要用在不可信資料；在信任邊界用執行期 schema 驗證。
- **工具與相依**：用 typescript-eslint、鎖定版本（lockfile）、第三方腳本加 SRI。

## 實際例子

❌ 不安全：把使用者輸入插進 innerHTML。

```javascript
el.innerHTML = "歡迎，" + userName;
```

✅ 安全：用 textContent，內容只會被當純文字。

```javascript
el.textContent = "歡迎，" + userName;
```

另一個例子：TypeScript 宣告 `interface User { id: number }`，但 API 實際回傳 `{"id": "abc"}`，編譯器不會報錯。應在接收回應時用 schema 驗證器檢查，再信任其型別。

## 自我檢查清單

- [ ] 專案中是否沒有 eval、new Function、字串版 setTimeout？
- [ ] lint 是否啟用 no-eval、no-implied-eval、no-new-func？
- [ ] 正規表示式是否避免巢狀量詞，並限制輸入長度？
- [ ] 合併物件或設定路徑時，是否拒絕 __proto__ 等鍵？
- [ ] 是否避免 innerHTML，必要時有消毒與 Trusted Types？
- [ ] postMessage 的接收端是否檢查 origin 與資料格式？
- [ ] tsconfig 是否開啟 strict，並避免對外部資料使用 any、as？
- [ ] 外部資料是否在信任邊界用執行期 schema 驗證？

## 常見誤解

- **誤解**：用了 TypeScript 就不用驗證輸入。
  **事實**：型別在執行期被抹除，對惡意呼叫者沒有任何約束。
- **誤解**：開了 strict mode 就安全。
  **事實**：它只能把部分錯誤顯性化，無法修補注入、XSS 或原型污染。
- **誤解**：CSP 能保護 Node.js 後端不被 eval 攻擊。
  **事實**：CSP 是瀏覽器端控制，伺服器端仍要靠 lint 規則等方式。

## 延伸閱讀

- [Node.js 安全](Nodejs_Security_Cheat_Sheet.md)
- [跨站腳本防範（XSS）](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [DOM 型 XSS 防範](DOM_based_XSS_Prevention_Cheat_Sheet.md)
- [原型污染防範](Prototype_Pollution_Prevention_Cheat_Sheet.md)
- [第三方 JavaScript 管理](Third_Party_Javascript_Management_Cheat_Sheet.md)
