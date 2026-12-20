---
title_zh: React 安全
category: frameworks
level: 中級
summary: React 預設會跳脫文字，但原始 HTML、URL、伺服器端渲染邊界仍需自己把關。
---

## 一句話重點

React 幫你跳脫文字，但原始 HTML、網址與伺服器／瀏覽器邊界仍要自己把關。

## 白話解釋

React 就像一位幫你寫信的秘書：只要你用 JSX 把文字放進畫面，它會自動把可疑符號轉成無害文字，所以大多數 XSS 一開始就被擋掉。但有些地方它是「照你說的做」：用 `dangerouslySetInnerHTML` 塞原始 HTML、把使用者給的網址放進 `href`，或用 ref 直接改 `innerHTML`，這些就繞過了保護。

另一個容易忽略的重點，是 React 元件內的狀態與 props 並不是機密保管箱。同一頁面上的腳本可以讀到它們，所以真正的敏感資料不該送到瀏覽器。在伺服器端渲染（SSR）與 React Server Components（RSC）中，從伺服器傳到用戶端元件的 props 都會被序列化送出，等於交到使用者手上，因此必須先在伺服器端篩選資料與授權。

原文也提醒：前端的路由守衛、隱藏按鈕只是介面控制，真正的授權一定要在伺服器端做。

## 核心觀念

- **`dangerouslySetInnerHTML` 必須先消毒**：能用 JSX 當文字就用文字；必須用時用 DOMPurify 消毒，並可啟用 `SANITIZE_NAMED_PROPS: true` 對付 DOM Clobbering。
- **驗證網址**：導覽用的 `href` 只允許 `https:`、`http:`（需要時才加 `mailto:`、`tel:`），不得有 `javascript:`、`data:`；渲染正規化後的 `url.href`。載入或送出資源的屬性（`script src`、`iframe src`、`form action` 等）要用來源（origin）允許清單。
- **不要直接操作 DOM**：透過 ref 寫 `innerHTML` 與 `dangerouslySetInnerHTML` 一樣危險；不需要 HTML 時用文字或 `textContent`。
- **避免用 spread 傳入不受信任物件**：用明確解構，只讓需要的 props 通過；真的動態才用「每個元件各自的允許清單」。
- **避免 `eval()` 與 `new Function()`**。
- **別把 state／props 當機密邊界**：只傳元件必要的欄位；不要把 token 放在網址；不要把秘密放進 `VITE_` 開頭的環境變數（會被打包進用戶端）。
- **驗證 Token 放 HttpOnly Cookie**：React 用戶端無法設定它，需伺服器端設定；但 HttpOnly 仍擋不住注入腳本發出已驗證的請求，要搭配 CSRF 防護。
- **授權一定在伺服器端**：不可信任用戶端提供的角色。
- **SSR／RSC 邊界**：在伺服器端資料存取層先篩選與授權；跨邊界時明確塑形資料；使用者輸入用在伺服器端 fetch 時要防 SSRF；SSR 的 HTML 在伺服器端消毒；序列化狀態到 `<script>` 時要轉義（如 serialize-javascript）；Server Functions 內部要自行驗證與授權。
- **加上 CSP**：降低上述多項威脅的傷害。

## 實際例子

情境：個人頁面讓使用者填「個人網站」連結，程式直接 `<a href={user.website}>`。攻擊者填入 `javascript:...`，其他人點擊就中招。

```jsx
// ❌ 不安全：未驗證的導覽目標
<a href={untrustedUrl}>{label}</a>

// ✅ 較安全：只允許指定協定，並渲染正規化後的網址
const ALLOWED_SCHEMES = ["https:", "http:"];
function safeHref(u, base = document.baseURI) {
  try {
    const url = new URL(u, base);
    return ALLOWED_SCHEMES.includes(url.protocol) ? url.href : null;
  } catch { return null; }
}
```

另一個 SSR 例子：Server Component 把整筆使用者資料 `<ClientProfile user={user} />` 傳給用戶端元件，結果包含不該外流的欄位；應改成只傳 `name` 與 `avatarUrl`。

## 自我檢查清單

- [ ] 專案中是否用了 `dangerouslySetInnerHTML`？是否都先以 DOMPurify 消毒？
- [ ] 所有使用者提供的網址是否經過協定允許清單，且不含 `javascript:`／`data:`？
- [ ] 是否有用 ref 直接寫 `innerHTML`／`insertAdjacentHTML`？
- [ ] 是否有 `{...props}` 展開不受信任的物件到 DOM 元素？
- [ ] 前端打包產物中是否沒有祕密（檢查 `VITE_` 變數、公開資源）？
- [ ] Token 是否沒有放在網址或可被腳本讀取的位置？
- [ ] 每個受保護 API 與 Server Function 是否在伺服器端授權並驗證參數？
- [ ] 傳給 Client Component 的 props 是否只包含必要欄位？
- [ ] SSR 輸出 JSON 狀態時是否做了 HTML 轉義？
- [ ] 是否設定了 CSP？

## 常見誤解

- **誤解**：React 預設跳脫，所以不可能有 XSS。
  **事實**：`dangerouslySetInnerHTML`、危險網址協定、直接操作 DOM、prop 注入都可能造成 XSS。
- **誤解**：前端路由守衛或隱藏按鈕就是權限控管。
  **事實**：它們只控制畫面，不能授權 API 請求；授權要在伺服器端做。
- **誤解**：HttpOnly Cookie 可以完全防止 XSS 的傷害。
  **事實**：它阻止腳本讀取 Cookie，但注入的腳本仍可用該登入狀態發出請求。

## 延伸閱讀

- [跨站腳本防禦（XSS）](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [DOM 型 XSS 防禦](DOM_based_XSS_Prevention_Cheat_Sheet.md)
- [DOM Clobbering 防禦](DOM_Clobbering_Prevention_Cheat_Sheet.md)
- [Next.js 安全](Nextjs_Security_Cheat_Sheet.md)
- [內容安全政策（CSP）](Content_Security_Policy_Cheat_Sheet.md)
- [伺服器端請求偽造（SSRF）防禦](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)
