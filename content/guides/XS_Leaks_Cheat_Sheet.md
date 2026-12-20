---
title_zh: 跨站洩漏（XS Leaks）
category: web-frontend
level: 進階
summary: 說明攻擊者如何利用瀏覽器的旁路細節推測使用者資訊，以及對應的隔離防禦。
---

## 一句話重點

即使讀不到回應內容，攻擊者也能從瀏覽器的「副作用」推測使用者資料，要靠隔離機制防禦。

## 白話解釋

瀏覽器有「同源政策（SOP）」，原則上不允許 A 網站讀取 B 網站的回應內容。但攻擊者不一定要讀內容，也能推測資訊，就像你雖然不能偷看別人家，卻可以從門縫透出的燈光、是否有人應門、等多久才有反應，猜出裡面有沒有人。這種利用瀏覽器細微行為推測資訊的攻擊，叫做跨站洩漏（XS Leaks），也稱為瀏覽器旁路攻擊。

攻擊者想問的通常是「是／否」問題：使用者有沒有登入？使用者 ID 是不是 1337？是不是管理員？通訊錄裡有沒有某個電子郵件？整個攻擊發生在受害者的瀏覽器端，跟 XSS 類似；有些情況下，受害者需要在攻擊者網站停留較久。影響程度取決於你的應用風險，但對使用者隱私與匿名性可能是真實威脅。

這份文件列出幾類典型的洩漏方式，並對應給出防禦機制，例如框架保護、Fetch Metadata、跨來源資源與開啟者政策（CORP、COOP）、SameSite Cookie。

## 核心觀念

- **同源與同站要分清楚**：同源看協定、主機與連接埠；SameSite 的「站」看協定加上可註冊網域（eTLD+1），不含連接埠，子網域不影響。
- **SameSite Cookie 是縱深防禦**：`Strict` 從不跨站送出，`Lax` 只在頂層導覽的 GET 送出，`None` 需搭配 HTTPS；它能減少部分 XS Leaks 與 CSRF，但不能完全切斷，例如框架計數與導覽類攻擊。
- **元素 ID 洩漏**：用網址 `#id` 讓 iframe 內元素取得焦點，並從外層監聽 blur 事件，推測使用者是否有該元素（如 Pro 帳號）。防禦用 `frame-ancestors` 或 `X-Frame-Options` 禁止被嵌入，並可用 `Sec-Fetch-Dest` 拒絕 iframe 目的的請求。
- **錯誤事件洩漏**：攻擊者嵌入另一站的資源（如腳本），依 `onload` 或 `onerror` 判斷回應是成功還是 401／404，進而猜出登入者 ID。防禦可用不可預測的權杖、`Sec-Fetch-Site` 拒絕跨站請求，或設定 `Cross-Origin-Resource-Policy`。
- **postMessage 洩漏**：指定訊息目標來源時用萬用字元 `*`，任何取得視窗參考的來源都能收到；務必指定確切的 `targetOrigin`。
- **框架計數**：透過 `window.frames.length` 推測頁面載入了幾個框架（例如搜尋有無結果）；用 `Cross-Origin-Opener-Policy` 設為 `same-origin` 可阻止存取視窗物件。
- **瀏覽器快取洩漏**：從資源載入時間判斷是否來自快取，推測使用者是否看過某個管理員專屬資源；防禦可用每位使用者獨有的不可預測權杖，或對受保護資源設定 `Cache-Control: no-store`。
- **Fetch Metadata 標頭**：`Sec-Fetch-Dest`、`Sec-Fetch-Site` 由瀏覽器自動附加，可建立自己的資源隔離政策；要確認瀏覽器支援，並準備沒有該標頭時的後備做法。

## 實際例子

**情境：用錯誤事件猜出登入者 ID**

攻擊者網站在使用者瀏覽器中載入 `https://example.com/api/users/<編號>`，如果觸發 `onload` 就代表該編號是目前登入者，其他回 401 的觸發 `onerror`。攻擊者不需要讀回應內容，用迴圈把編號跑過一遍就能猜出 ID。

- ❌ 不安全：API 對任何來源的請求都照常回應 200 或 401。
- ✅ 安全：拒絕來自其他站的請求。

```javascript
app.get('/api/users/:id', authorization, (req, res) => {
    if (req.get('Sec-Fetch-Site') === 'cross-site') {
        return res.sendStatus(403);
    }
    // ... 正常處理
});
```

此外也可加上 `Cross-Origin-Resource-Policy`，讓其他站無法載入你的資源。

## 自我檢查清單

- [ ] 所有使用 Cookie 的應用程式都明確設定了 SameSite 屬性。
- [ ] 不需要被嵌入的頁面已設定 `frame-ancestors`（或 `X-Frame-Options`）。
- [ ] 敏感端點使用 Fetch Metadata（如 `Sec-Fetch-Site`）拒絕不預期的跨站請求，並有後備方案。
- [ ] 已設定 `Cross-Origin-Resource-Policy` 與 `Cross-Origin-Opener-Policy`，值符合需求。
- [ ] 所有 `postMessage` 呼叫都指定確切的 `targetOrigin`，沒有使用 `*`。
- [ ] 受保護資源若不能被快取推測，已用不可預測權杖或 `no-store`。
- [ ] 評估過「是／否」型的資訊（登入狀態、角色、聯絡人）是否可能被旁路推測。

## 常見誤解

- **誤解**：有同源政策，別的網站就什麼都推測不出來。
  **事實**：同源政策只阻止讀取回應內容，但事件、載入時間、框架數量等副作用仍可能洩漏資訊。
- **誤解**：設了 SameSite 就能完全防止 XS Leaks。
  **事實**：它是縱深防禦，能縮小攻擊面，但框架計數與導覽等視窗型攻擊可能仍然有效。
- **誤解**：Fetch Metadata 標頭每個瀏覽器都有。
  **事實**：需先確認使用者的瀏覽器是否支援，並為缺少標頭的情況準備後備做法。

## 延伸閱讀

- [點擊劫持防禦](Clickjacking_Defense_Cheat_Sheet.md)
- [跨站請求偽造（CSRF）防禦](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [HTML5 安全](HTML5_Security_Cheat_Sheet.md)
