# Web Cache Security Cheat Sheet

## 簡介

HTTP 快取透過重複使用已儲存的回應來提升效能，常見於瀏覽器、反向代理（reverse proxy）、內容傳遞網路（CDN）與應用程式資料儲存區。當快取把某個回應提供給「並非原本產生該回應的那個請求」時，快取就成為一道安全邊界。[HTTP 快取規格](https://www.rfc-editor.org/rfc/rfc9111.html)定義了私有快取與共用快取的行為，而 [MDN HTTP 快取指南](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching)則提供常見指令的實用範例。

本 Cheat Sheet 著重於防止敏感資料暴露、網頁快取投毒（web cache poisoning）、網頁快取欺騙（web cache deception）以及跨租戶資料外洩。適用對象為設定來源應用程式、反向代理、CDN 與應用層快取的開發人員與維運人員。

## 主要風險

[RFC 9111 的安全性考量](https://www.rfc-editor.org/rfc/rfc9111.html#name-security-considerations)指出，快取是具吸引力的攻擊目標，因為一個被儲存的回應可能影響許多使用者。[OWASP 的快取投毒概述](https://owasp.org/www-community/attacks/Cache_Poisoning)也說明了有害的快取回應如何被散布給其他訪客。

- **敏感回應暴露**：共用快取儲存了個人化或需驗證的回應，並將其回傳給另一位使用者。
- **網頁快取投毒**：攻擊者可控制的請求輸入改變了回應，但該輸入未納入快取鍵（cache key）。有害的回應隨後被提供給其他使用者。
- **網頁快取欺騙**：讓動態或個人化的 URL 看起來像靜態資源，導致中介者把敏感內容快取起來。
- **快取鍵混淆**：快取與來源伺服器對於 URL 正規化、查詢參數、標頭或請求路由的看法不一致，導致不相關的請求共用同一個項目。
- **跨租戶外洩**：應用層快取的鍵中遺漏了租戶或授權情境。
- **過時的安全狀態**：在權限、帳號狀態或底層資源改變之後，快取內容仍可被存取。

## 最佳實務

將可快取性與快取鍵的設計視為應用程式授權模型的一部分。[RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html) 規範了回應指令、請求輸入與驗證（validation）如何決定已儲存的回應能否被重複使用。

### 1. 在快取之前先分類回應

為每個路由定義明確的政策。對於需驗證、個人化、特定租戶或其他敏感的回應，預設應防止共用快取。

- 當回應不得被任何符合規範的快取儲存時，使用 `Cache-Control: no-store`。
- 當回應可由使用者的私有快取儲存、但不得由共用快取儲存時，使用 `Cache-Control: private`。
- 請記住 `no-cache` 允許儲存，但要求在重複使用前成功通過驗證。它的意思不是「不要儲存」。
- 不要假設 cookie 會讓回應變成私有。單憑 `Set-Cookie` 標頭並不能防止快取。
- 除非已刻意設計並審查過共享該回應的做法，否則不要將受 `Authorization` 或工作階段 cookie 影響的回應標示為 `public`，也不要給它 `s-maxage`。
- 將路由改為 `no-store` 時，要清除先前已儲存的項目；該指令不會刪除舊的項目。

對於含有敏感資料的回應：

```http
Cache-Control: no-store
```

對於非敏感、只能儲存在私有快取且必須重新驗證的內容：

```http
Cache-Control: private, no-cache
```

### 2. 設計完整的快取鍵

每個可能改變可快取回應的請求輸入，都必須反映在快取鍵中，或在該路由上被拒絕。

- 包含請求方法、協定（scheme）、主機、正規化後的路徑，以及所有相關的查詢參數。
- 對於會選擇表示形式的標頭（例如 `Accept-Encoding` 或 `Accept-Language`），使用 [`Vary`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Vary)。
- 不要把 `Vary: Cookie` 當作一般的授權邊界。對於個人化回應，優先停用共用快取。
- 租戶與使用者識別碼應來自受信任、已驗證的伺服器端情境，而不是直接取自不受信任的標頭或查詢參數。
- 在 CDN、反向代理與來源伺服器套用相同的 URL 正規化與參數處理。
- 拒絕含糊不清的請求，包括互相衝突的主機資訊、意義不一致的重複參數，以及格式錯誤的路徑編碼。關於快取與來源伺服器之間含糊不清的訊息框定，請參閱 [HTTP Request Smuggling Prevention Cheat Sheet](HTTP_Request_Smuggling_Prevention_Cheat_Sheet.md)。

對於應用層快取，請使用結構化且具版本的鍵：

```text
<environment>:<resource-version>:<tenant-id>:<resource-type>:<resource-id>
```

不要把工作階段權杖、API 金鑰或其他密碼放進快取鍵，因為鍵經常出現在日誌與管理介面中。

### 3. 防止網頁快取投毒

[Cloudflare 的快取投毒指引](https://developers.cloudflare.com/cache/cache-security/avoid-web-poisoning/)描述了核心設計規則：不屬於快取鍵的不受信任請求輸入，不得影響可快取的回應。

- 只快取明確打算共用的路由。
- 不要讓未納入快取鍵的標頭，或 `GET` 請求上的本文（body），改變可快取的回應。
- 只有當 `Forwarded` 與 `X-Forwarded-*` 標頭是由受信任的代理加入或取代時，才信任它們。
- 在用主機與協定產生連結、重新導向或與安全相關的標頭之前，先將其標準化。關於一般性的 `Host` 與轉送標頭驗證，請參閱 [Input Validation: Host and Forwarded Headers](Input_Validation_Cheat_Sheet.md#host-and-forwarded-headers)。
- 不要把未經驗證的請求中繼資料反映到被快取的 HTML、JSON、重新導向或回應標頭中。
- 在可行時，以主機名稱或明確的路徑命名空間，將靜態資源與動態應用程式路由分開。
- 若發生投毒，請清除所有受影響的快取層，並在重新啟用快取之前修正快取鍵或來源伺服器的行為。

### 4. 防止網頁快取欺騙

當攻擊者讓共用快取把個人化內容儲存在看似可快取的 URL 之下時，就會發生網頁快取欺騙。[Cache Deception Armor](https://developers.cloudflare.com/cache/cache-security/cache-deception-armor/) 記錄了一種緩解方式：驗證所請求的副檔名與回應的 `Content-Type` 是否一致。

- 快取資格應建立在允許清單中的路由與回應政策上，而不僅僅是副檔名。
- 讓動態路由拒絕非預期的路徑片段與看似靜態的後綴，而不是默默地把它們導向同一個處理常式。
- 確保像 `/account/profile/image.css` 這樣的請求，不會解析到與 `/account/profile` 相同的個人化處理常式。
- 在快取靜態資源之前，確認 URL 副檔名與回應的 `Content-Type` 一致。
- 只有在證明查詢參數不會改變路由、授權或回應內容之後，才可將其從快取鍵中忽略或移除。

### 5. 協調來源伺服器與中介者的政策

安全的來源伺服器政策，可能被 CDN 規則、反向代理的覆寫或框架預設值削弱。[MDN 的快取指南](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching)建議明確控制快取，而不是依賴啟發式的行為。

- 以適當的指令，分別定義瀏覽器與共用快取的存活時間。
- 檢視會覆寫來源伺服器 `Cache-Control` 標頭，或依狀態碼、路徑模式或副檔名快取回應的 CDN 規則。
- 為錯誤頁面、重新導向與驗證回應設定明確的快取政策。
- 在每一層使用一致的 URL 正規化。當 CDN 將其快取鍵正規化時，也要把正規化後的形式傳送給來源伺服器。
- 維護一套經過測試的清除（purge）機制，可針對個別鍵、標籤或範圍狹窄的路由群組。
- 當敏感路由的快取政策缺漏、格式錯誤或互相衝突時，採取失敗即封閉（fail closed）的做法。

### 6. 保護應用層快取

記憶體內、資料庫與分散式快取，即使停用了 HTTP 快取也可能洩漏資料。在回傳快取資料之前，仍必須對每個請求執行授權。相關控制請參閱 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md) 與 [Multi-Tenant Security Cheat Sheet](Multi_Tenant_Security_Cheat_Sheet.md)。

- 以環境與應用程式為鍵加上命名空間，以避免衝突。
- 在鍵中包含租戶身分與每個與授權相關的資源維度。
- 不要讓快取命中繞過物件層級或租戶層級的授權。
- 避免快取最終的授權決策，除非鍵中包含完整的主體（subject）、物件、動作、政策版本，並搭配嚴格限制的存活時間。
- 為鍵的格式加上版本，使結構描述或權限模型的變更不會重複使用不相容的項目。
- 限制對快取內容、設定、統計資料與清除操作的管理存取。

### 7. 測試完整的快取路徑

請透過與正式環境相同的 CDN 與代理路徑進行測試。[Cloudflare 的快取鍵文件](https://developers.cloudflare.com/cache/how-to/cache-keys/)說明了協定、主機、路徑、查詢參數、標頭與 cookie 如何構成快取鍵。

- 以兩個不同的使用者與租戶請求同一個 URL；任何一個回應都不得包含對方的資料。
- 一次只改變一個標頭、查詢參數、cookie 或路徑元件，並驗證預期的快取行為。
- 在需驗證的路由後面附加看似靜態的後綴與非預期的路徑片段，並驗證它們會被拒絕且不被快取。
- 針對已儲存的項目，測試授權變更、登出、內容更新與清除操作。
- 監控需驗證路由上非預期的快取命中、命中率的突然變化、不尋常的轉送標頭，以及重複的清除活動。
- 記錄足夠的快取狀態與路由中繼資料以便調查事件，但絕不記錄密碼或完整的敏感回應本文。

## 該做與不該做

請搭配 [RFC 9111 中的 HTTP 快取要求](https://www.rfc-editor.org/rfc/rfc9111.html)，以及應用程式一般的授權審查，使用這些檢查項目。

**該做：**

- 對每個與安全相關的回應設定明確的 `Cache-Control` 政策。
- 確認每個會改變回應的輸入，都已納入快取鍵或被拒絕。
- 讓快取與來源伺服器的路由規則保持一致。
- 在回傳快取的應用程式資料之前，先對目前的請求進行授權。
- 透過正式環境的快取路徑，以多個身分與租戶進行測試。
- 在事件發生之前，規劃並測試針對性的快取失效機制。

**不該做：**

- 假設驗證、cookie、TLS 或 `Set-Cookie` 會自動防止快取。
- 快取每一個具有看似靜態副檔名的 URL。
- 允許未納入快取鍵的請求中繼資料影響共用的回應。
- 把 `Vary: Cookie` 當作授權設計的替代品。
- 在鍵、日誌或清除用的 URL 中包含憑證或工作階段識別碼。
- 假設清除被投毒的項目就能修復底層的漏洞。

## 參考資料

- [RFC 9111: HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html)
- [MDN: HTTP Caching](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching)
- [Cloudflare: Avoid Web Cache Poisoning](https://developers.cloudflare.com/cache/cache-security/avoid-web-poisoning/)
