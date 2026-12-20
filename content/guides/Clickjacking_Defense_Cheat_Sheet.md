---
title_zh: 點擊劫持防禦
category: web-frontend
level: 入門
summary: 防止你的網頁被別人用透明 iframe 蓋住，騙使用者點到不該點的按鈕。
---

## 一句話重點

用 HTTP 標頭禁止別人把你的網頁嵌進 iframe，是最可靠的防線。

## 白話解釋

想像有人在提款機的按鈕上貼了一層透明貼紙，上面印著「領取免費禮物」。你以為在點禮物，實際按下的是下面的「確認轉帳」。點擊劫持（Clickjacking，又稱 UI 重疊欺騙）就是這種手法：攻擊者把你的網站放進一個透明的 iframe，疊在他設計的誘餌頁面上，誘導使用者在不知情下點擊你網站上的按鈕。

如果使用者剛好已登入你的網站，這一次點擊就可能完成刪帳號、授權、轉帳等操作。原文也提到較新的 DoubleClickjacking：利用雙擊的瞬間，讓使用者在另一個視窗點到敏感按鈕，因為目標是頂層視窗，單靠禁止嵌入的標頭擋不住。

防禦的核心是讓瀏覽器拒絕把你的頁面放在別人的框架中，並搭配其他縱深防禦措施。

## 核心觀念

- **用 CSP `frame-ancestors`**：`Content-Security-Policy: frame-ancestors 'none';` 禁止任何網站嵌入，除非確實需要才改成 `'self'` 或列出特定來源。
- **舊瀏覽器補上 `X-Frame-Options`**：值用 `DENY` 或 `SAMEORIGIN`；它已被 CSP 取代，且同一回應有 `frame-ancestors` 時，依標準會忽略它。
- **不要用 `ALLOW-FROM`**：它已過時，瀏覽器不支援時等於沒有防護（fail open）。
- **一定要用 HTTP 回應標頭**：寫在 `<meta>` 標籤裡的 X-Frame-Options 或 CSP `frame-ancestors` 不會生效。
- **注意代理伺服器**：代理可能剝除標頭，造成保護消失。
- **SameSite Cookie 是輔助**：`Lax` 或 `Strict` 可避免跨站 iframe 請求帶上登入 Cookie，但同站的兄弟子網域仍可能嵌入，且對不需登入的攻擊無效，不能單獨依賴。
- **防 DoubleClickjacking**：高風險操作要有伺服器端的交易授權，使用者需審視動作內容；前端互動限制只是輔助。
- **frame-buster 腳本只是舊瀏覽器的備案**：原文給了一個先隱藏 body、確認不在框架中才顯示的寫法；簡單的 `if (top!=self) ...` 寫法可被雙層框架、`onBeforeUnload`、204 無內容攻擊、`sandbox` 等繞過，不要使用。
- **`window.confirm()` 只是補充**：必須可被嵌入時，可用確認視窗提醒，但瀏覽器可能抑制對話框，只有回傳 `true` 才執行動作。

## 實際例子

**情境：銀行網站的轉帳確認頁**

```text
❌ 不安全：頁面沒有任何防嵌入標頭
   攻擊者用透明 iframe 疊在「抽獎」按鈕上方

✅ 安全：回應標頭
   Content-Security-Policy: frame-ancestors 'none';
   X-Frame-Options: DENY
```

**情境：必須讓合作夥伴嵌入**

```text
Content-Security-Policy: frame-ancestors 'self' https://partner.example.com;
```

只列出確實需要的 HTTPS 來源。注意萬用字元 `https://*.example.com` 只匹配子網域，不包含 `example.com` 本身。

## 自我檢查清單

- [ ] 所有回傳 HTML 的回應是否都有 `Content-Security-Policy: frame-ancestors`？
- [ ] 預設是否為 `'none'`，只有確實需要才放寬？
- [ ] 是否另外送出 `X-Frame-Options`（`DENY` 或 `SAMEORIGIN`）以支援舊瀏覽器？
- [ ] 是否確認標頭是 HTTP 回應標頭，而不是放在 meta 標籤？
- [ ] 經過反向代理或 CDN 後，標頭是否仍然存在？
- [ ] 登入 Cookie 是否設定 `SameSite=Lax` 或 `Strict`？
- [ ] 同意、付款、帳號安全設定等高風險操作是否有伺服器端確認授權？
- [ ] 是否避免使用 `ALLOW-FROM` 與簡單的 frame-busting 腳本？

## 常見誤解

- **誤解**：在頁面加一段 JavaScript 檢查 `top != self` 就夠了。
  **事實**：這種腳本有多種公開的繞過方式（雙層框架、`onBeforeUnload`、`sandbox` 等），標頭才是可靠的方法。
- **誤解**：在 `<meta>` 設定 X-Frame-Options 也可以。
  **事實**：不會生效，必須是 HTTP 回應標頭。
- **誤解**：只要設了 SameSite Cookie 就不會被點擊劫持。
  **事實**：它只是縱深防禦的一環，對不需登入的攻擊無效，也無法限制誰能嵌入頁面。

## 延伸閱讀

- [內容安全政策](Content_Security_Policy_Cheat_Sheet.md)
- [HTTP 標頭](HTTP_Headers_Cheat_Sheet.md)
- [跨站請求偽造防護](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [交易授權](Transaction_Authorization_Cheat_Sheet.md)
