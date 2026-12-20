---
title_zh: DOM Clobbering 防護
category: web-frontend
level: 進階
summary: 防止攻擊者只注入 HTML 標籤，就覆蓋掉你程式依賴的全域變數。
---

## 一句話重點

別信任 `window` 與 `document` 上的屬性，並淨化使用者提供的 `id` 與 `name`。

## 白話解釋

想像辦公室裡每個人的名牌都貼在門上，而你的助理用「叫名字」來找人。如果有人偷偷在隔壁貼了一張同名的名牌，助理就會找錯人。瀏覽器也有類似行為：只要 HTML 元素有 `id` 或 `name`，瀏覽器就會在 `window` 和 `document` 上建立同名的參照，而且這些參照的優先順序高於你自己定義的變數和內建 API。

DOM Clobbering（DOM 覆蓋）就是利用這點：攻擊者只需要注入純 HTML（不含 script），例如 `<a id=redirectTo href='javascript:alert(1)'>`，就能讓程式裡的 `window.redirectTo` 變成他的連結，最後造成 XSS、開放式重新導向，甚至載入攻擊者的腳本。

這招特別適用於腳本注入已被淨化器擋掉的情境：攻擊者改用不含腳本的標籤，讓原本安全的程式自己變成可執行的攻擊。

## 核心觀念

- **使用 HTML 淨化器**：DOMPurify 預設移除與內建 API 衝突的名稱；要保護自訂變數需開啟 `SANITIZE_NAMED_PROPS: true`（會加上 `user-content-` 前綴）。也可用瀏覽器 Sanitizer API 並移除 `id` 與 `name` 屬性，不支援時不要退回成插入未淨化的 HTML。
- **CSP 只能緩解部分變體**：例如擋掉被覆蓋的腳本來源，但擋不了已存在的程式碼被濫用（如被覆蓋的 `eval()` 參數）。
- **凍結設定物件只是額外控制**：`Object.freeze()` 只適用於應用程式自己的設定物件、且是淺層的；不能凍結 `window` 或 `document`（凍結 window 會丟出錯誤）。
- **驗證所有放進 DOM 的內容**：插入標記前先處理 `id`、`name`。
- **明確宣告變數**：用 `var`、`let`、`const`；但 `var` 會在 `window` 上留下屬性，仍可能被覆蓋。
- **不要用 `window`／`document` 存全域變數**。
- **不要信任內建屬性**：`document` 的屬性即使剛指派過也會被同名元素遮蔽。
- **檢查型別**：使用前用 `instanceof` 確認不是被覆蓋成 `Element`。
- **使用嚴格模式、功能偵測、區域變數、唯一變數名稱與封裝**：減少可被覆蓋的全域名稱。

## 實際例子

**情境一：用全域變數決定導向位置**

```javascript
// ❌ 不安全：window.redirectTo 可被 <a id=redirectTo href=...> 蓋掉
let redirectTo = window.redirectTo || '/profile/';
location.assign(redirectTo);
```

攻擊者只要能在頁面注入 `<a id=redirectTo href='https://phishing.example/'>`，使用者就被導向釣魚網站。

**情境二：用清單與型別檢查**

```javascript
// ✅ 較安全：使用區域常數，並確認型別
const config = Object.freeze({ redirectTo: '/profile/' });
location.assign(config.redirectTo);
```

使用者提供的 HTML 要先淨化：

```js
var clean = DOMPurify.sanitize(dirty, {SANITIZE_NAMED_PROPS: true});
```

## 自我檢查清單

- [ ] 是否有使用者可提供 HTML（留言、富文本）的地方，且都經過淨化？
- [ ] DOMPurify 是否開啟 `SANITIZE_NAMED_PROPS`，或確實移除不需要的 `id`、`name`？
- [ ] 程式是否避免從 `window.xxx`、`document.xxx` 讀取設定或網址？
- [ ] 讀取 `window`、`document` 屬性用於敏感操作前是否做型別檢查？
- [ ] 變數是否都用 `const`／`let` 宣告，並盡量放在區域範圍？
- [ ] 是否使用嚴格模式？
- [ ] 設定物件是否為本地變數且已凍結（作為輔助）？
- [ ] 是否部署 CSP，並知道它無法完全擋住這類攻擊？

## 常見誤解

- **誤解**：已經把 `<script>` 都過濾掉了，就不會有 XSS。
  **事實**：DOM Clobbering 只需非腳本的 HTML 標籤，就能讓原本安全的程式執行攻擊者的值。
- **誤解**：用 `let` 宣告就不會被覆蓋。
  **事實**：`let` 不會在 `window` 上建立屬性，但若程式用 `window.變數名稱` 讀取，仍會被覆蓋。
- **誤解**：把 `window` 凍結就能防止覆蓋。
  **事實**：`window` 不允許防止擴充，凍結會丟出錯誤；原文建議用淨化與區域變數。

## 延伸閱讀

- [跨站腳本防護](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [DOM 型 XSS 防護](DOM_based_XSS_Prevention_Cheat_Sheet.md)
- [內容安全政策](Content_Security_Policy_Cheat_Sheet.md)
- [HTML5 安全](HTML5_Security_Cheat_Sheet.md)
