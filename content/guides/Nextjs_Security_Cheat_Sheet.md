---
title_zh: Next.js 安全
category: frameworks
level: 進階
summary: 保護 Next.js 的伺服器入口、資料流向瀏覽器、快取與設定檔。
---

## 一句話重點

每個伺服器入口都要自己授權，只把授權過的資料送到瀏覽器。

## 白話解釋

Next.js 同時有伺服器端與瀏覽器端程式碼，還有很多「可以被外界直接呼叫」的入口：Server Action、Route Handler、Pages API Route、Proxy（舊稱 middleware）等。常見的錯覺是：「這個頁面有登入保護，所以頁面上的表單送出的 Server Action 也就安全」。其實 Server Action 本質上是一個可被獨立 POST 的端點，攻擊者可以不開頁面直接呼叫它。

就像大樓只在大門口設警衛，但每間辦公室的後門都沒鎖。框架官方的建議是：把授權放在靠近資料來源的地方，而不是靠路由或畫面。

另外，資料在伺服器與瀏覽器之間流動時，也容易洩漏：伺服器元件回傳的值會被序列化傳到瀏覽器；`getServerSideProps` 的 props 會出現在初始 HTML；`NEXT_PUBLIC_` 開頭的環境變數會被打包進前端 JavaScript。快取更是容易出錯：A 使用者的內容被快取，B 使用者拿到。

## 核心觀念

- **分類每個伺服器入口**：Proxy 只做樂觀的重導與請求過濾，不能是唯一的授權層；Server Action、Route Handler、Server Component 各自驗證輸入並授權；Layout 與 Client Component 的檢查只影響畫面。
- **不要只靠 Proxy／middleware**：matcher 可能漏掉路由。CVE-2025-29927 就曾讓只在 middleware 做授權的自架站被繞過；仍要在 handler 或資料層再授權。
- **Server Action 當成端點**：把參數視為不可信輸入，由伺服器取得身分，不接受參數中的身分聲明；檢查具體物件權限；回傳值只含授權欄位；`serverActions.allowedOrigins` 保持精簡。
- **Draft Mode 是特權狀態**：啟用 Draft Mode 的 handler 必須驗證呼叫者與祕密，並驗證要預覽的內容存在。
- **控制送到瀏覽器的資料**：建立只含授權欄位的 DTO；不要把 ORM 紀錄、session、設定整包傳出；`NEXT_PUBLIC_` 只用於本來就公開的值；`server-only` 與 taint 是縱深防禦，不能取代資料塑形。
- **快取要綁受眾**：先分類公開、租戶、使用者等受眾；快取鍵包含影響結果的已驗證維度（如使用者、租戶、權限版本）；不要把原始 cookie 或 token 當快取鍵；快取失效（revalidate）也是需要授權的操作。
- **設定檔當作安全程式碼**：外部 rewrite 目的地用白名單；`images.remotePatterns` 盡量限定；`dangerouslyAllowLocalIP` 保持關閉；正式環境不要啟用 `productionBrowserSourceMaps`，也不要用 `next dev` 當正式服務。
- **CSP 要配合渲染模式**：基於 nonce 的 CSP 需動態渲染，會停用靜態最佳化與 ISR。

## 實際例子

情境：「刪除文章」的 Server Action 只在已登入的管理頁面呈現按鈕。

```ts
// ❌ 不安全：信任頁面保護與用戶端傳來的 userId
export async function deletePost(postId: string, userId: string) {
  await db.post.delete({ where: { id: postId } });
}

// ✅ 安全：伺服器取得身分，並檢查這筆文章的權限
export async function deletePost(postId: string) {
  const user = await getCurrentUser();           // 伺服器端取得身分
  const post = await db.post.findUnique({ where: { id: postId } });
  if (!user || !post || post.authorId !== user.id) throw new Error("Forbidden");
  await db.post.delete({ where: { id: postId } });
}
```

攻擊者即使不開管理頁面，直接對 Server Action 發 POST，也會被擋下。

## 自我檢查清單

- [ ] 是否列出所有 Server Action、Route Handler、API Route、Draft Mode 入口，並分類受眾？
- [ ] 受保護的操作是否在 handler 或資料層授權，而不只靠 Proxy／middleware？
- [ ] 不開頁面，直接呼叫 action 或 handler，未授權、錯誤擁有者、錯誤租戶是否都失敗？
- [ ] 傳給 Client Component 與 `getServerSideProps` 的資料是否只含授權欄位？
- [ ] `NEXT_PUBLIC_` 變數是否只包含公開值？
- [ ] 快取鍵是否包含使用者／租戶等受眾維度，並用不同身分測過？
- [ ] rewrites、`remotePatterns`、`allowedOrigins` 是否採用白名單？
- [ ] 是否關閉 production source maps，並使用已修補的 Next.js 版本？

## 常見誤解

- **誤解**：頁面有登入保護，頁面裡的 Server Action 就受保護。
  **事實**：Server Action 可被獨立 POST，必須自己做驗證與授權。
- **誤解**：重寫（rewrite）把目的地網址藏起來，就等於存取控制。
  **事實**：rewrite 只是遮蔽網址，目的地仍須有自己的認證授權。
- **誤解**：資料只在伺服器程式碼中處理，就不會洩漏。
  **事實**：回傳值與 props 會被序列化送到瀏覽器。

## 延伸閱讀

- [Node.js 安全](Nodejs_Security_Cheat_Sheet.md)
- [授權](Authorization_Cheat_Sheet.md)
- [跨站請求偽造防禦](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [內容安全政策（CSP）](Content_Security_Policy_Cheat_Sheet.md)
- [伺服器端請求偽造防禦（SSRF）](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)
- [機密管理](Secrets_Management_Cheat_Sheet.md)
