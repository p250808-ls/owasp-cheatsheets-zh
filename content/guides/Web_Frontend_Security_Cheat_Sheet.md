---
title_zh: 網頁前端安全
category: web-frontend
level: 入門
summary: 從 AJAX 與前端 JavaScript 出發，教你安全地更新畫面、處理資料與分工前後端。
---

## 一句話重點

前端程式碼由使用者控制，所有資料都先當不可信，安全決定交給伺服器。

## 白話解釋

把網站想成一間餐廳：前端是客人看得到、摸得到的包廂，後端是廚房。客人在包廂裡可以隨意改菜單、換盤子，所以真正的檢查（比如付款有沒有成功、有沒有權限）不能只靠包廂裡的服務生，必須在廚房完成。這份文件原本叫 AJAX 安全備忘單，講的就是這種前後端分工下的基本觀念。

文件一開始就要求先建立一個心態：所有資料除非經過驗證與安全處理，否則都視為不可信。範圍包括使用者輸入、API 回應、第三方整合、內部服務、快取、瀏覽器儲存（localStorage、sessionStorage）以及隱藏欄位。

最常見的坑是把不可信的資料直接塞進頁面，造成跨站腳本攻擊（XSS）；攻擊者的腳本一旦在使用者瀏覽器執行，就能偷 Cookie、竄改頁面、代替使用者發出請求，甚至記錄鍵盤輸入。

## 核心觀念

- **小心 `innerHTML`**：它會把字串當成 HTML 解析，碰到不可信資料就可能執行腳本。只有固定寫死的 HTML，或已用 DOMPurify 等函式庫消毒的內容才可考慮。
- **純文字用 `textContent`**：它把標籤當成普通文字顯示；只有需要依 CSS 顯示結果排版時才用 `innerText`。但它們不能保護 HTML 屬性、事件處理器或網址等情境。
- **善用框架**：React、Vue、Angular、Svelte 的文字綁定會自動處理，但 `dangerouslySetInnerHTML` 這類原始 HTML 介面仍要確保內容已被消毒。
- **不要用 `eval()` 與 `new Function()`**：這會打開遠端程式碼執行與 XSS 的大門，需要用到通常代表設計有問題。
- **輸出前先編碼**：資料要放進 HTML、腳本、CSS、XML、JSON 之前，依該情境正確編碼。
- **不要靠用戶端邏輯做安全或商業規則**：使用者可以用外掛設中斷點、跳過程式碼、改數值，重要規則要在伺服器重做；有疑慮時就在伺服器決定。
- **不要把機密傳給前端**：傳到用戶端的東西使用者都看得到也改得到。
- **加密要依威脅模型**：傳輸用 TLS；瀏覽器內加密無法保護被惡意腳本影響的明文與金鑰，使用經過審查的協定，不要自己設計。
- **後端面向**：服務可以被使用者直接呼叫，輸入一律驗證；用框架或可靠函式庫序列化 JSON／XML，不要手工拼接；用 JSON 或 XML Schema 驗證輸入；加上 CSRF 防護，並讓 JSON 最外層是物件而非陣列，以防舊瀏覽器的 JSON 劫持。

## 實際例子

**情境：留言板顯示 API 回傳的留言**

攻擊者發表一則留言，內容是 `<img src=abc onerror=alert('xss!')>`。網頁抓到留言後用 `innerHTML` 顯示，圖片載入失敗就觸發腳本，所有看到這則留言的人都中招。

```javascript
// ❌ 不安全：把不可信資料當 HTML
document.getElementById('content').innerHTML = data;

// ✅ 安全：當成純文字顯示
document.getElementById('content').textContent = data;
```

若確實要顯示使用者提供的 HTML（如富文字編輯器），先用 DOMPurify 消毒再使用：

```javascript
document.getElementById('content').innerHTML = DOMPurify.sanitize(userInput);
```

## 自我檢查清單

- [ ] 專案中沒有把不可信資料交給 `innerHTML` 或原始 HTML 介面。
- [ ] 需要顯示 HTML 時，已使用 DOMPurify 之類的函式庫消毒。
- [ ] 沒有使用 `eval()` 或 `new Function()`。
- [ ] 所有重要的安全檢查與商業規則都在伺服器端重做。
- [ ] 機密（金鑰、權杖、內部資料）不會傳到前端。
- [ ] 伺服器端對每個 API 的輸入都獨立驗證，不信任只有前端會呼叫。
- [ ] JSON／XML 由框架或函式庫產生，不是手工拼字串。
- [ ] 狀態變更的請求都有 CSRF 防護。

## 常見誤解

- **誤解**：前端已經驗證過輸入，後端可以省略。
  **事實**：使用者可以繞過前端直接呼叫服務，後端必須自己驗證。
- **誤解**：只要用了 `textContent`，就完全不會有 XSS。
  **事實**：它只對插入純文字安全，放進 HTML 屬性、事件處理器或網址時仍有風險。
- **誤解**：瀏覽器端加密可以保護所有資料。
  **事實**：瀏覽器端加密無法保護明文與金鑰不被惡意腳本取得，要考慮 XSS 與金鑰管理。

## 延伸閱讀

- [跨站腳本攻擊（XSS）防禦](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [跨站請求偽造（CSRF）防禦](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [SQL 注入防禦](SQL_Injection_Prevention_Cheat_Sheet.md)
- [DOM Clobbering 防禦](DOM_Clobbering_Prevention_Cheat_Sheet.md)
- [微前端安全](Micro_Frontend_Security_Cheat_Sheet.md)
