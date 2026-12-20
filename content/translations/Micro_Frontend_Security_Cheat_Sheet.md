# 微前端安全 Cheat Sheet

## 簡介

微前端（Micro-frontend）會把各自獨立部署的功能組合在一個宿主應用程式（host application，也稱為 shell）中。分開的程式碼儲存庫與部署團隊並不會產生瀏覽器的安全邊界：[同源政策（same-origin policy）](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Same-origin_policy)區分的是來源（origin），而不是同一個頁面內的個別功能。

本 Cheat Sheet 涵蓋組合這些應用程式時所涉及的安全決策：

- 選擇哪些功能可以共用宿主的瀏覽器權限。
- 限制應用程式之間的通訊與資料共用。
- 對每個請求都在伺服器端強制執行授權。
- 控制每次宿主發行版本載入哪些遠端程式碼。

一般的瀏覽器安全控制措施，請參閱 [Web 前端安全 Cheat Sheet](Web_Frontend_Security_Cheat_Sheet.md)。

## 選擇並強制執行執行期邊界

在選擇組合機制之前，先記錄每個微前端的來源、部署負責人，以及所需的資料存取。

| 組合方式 | 安全決策 |
| --- | --- |
| 載入宿主中的遠端 JavaScript（包含 Module Federation） | 信任該遠端程式碼擁有宿主頁面的權限。下載來源（origin）不同並不會讓執行中的程式碼被沙箱隔離。 |
| 宿主頁面中的 Web Components | 將元件視為同一應用程式的一部分。Shadow DOM（文件物件模型，Document Object Model）與範圍化樣式並不會讓其腳本與宿主隔離。 |
| 跨來源 iframe | 當該功能必須與宿主的 DOM 及來源儲存空間分離時使用。限制其能力，並明確控管跨越邊界的訊息。 |
| 在伺服器或邊緣端組裝的 HTML 片段 | 將片段及其腳本視為宿主內容來審查。在交付前組裝並不會建立瀏覽器的隔離邊界。 |

### 隔離不同信任等級的功能

將信任度較低的功能放在專用來源上，以 iframe 提供。套用 [iframe sandbox](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/iframe#sandbox)，只授予該功能所需的能力。除非必要，請保持停用頂層導覽與彈出視窗的權限。

對於位於宿主自身來源的內容，不要同時使用 `allow-scripts` 與 `allow-same-origin`；這個組合可能讓嵌入的應用程式移除自己的沙箱。`allow-same-origin` 只是保留框架原本的來源；並不會讓跨來源框架變成與宿主同源。

沒有 `allow-same-origin` 時，沙箱化的文件會有不透明來源（opaque origin），在訊息中顯示為 `"null"`。不要把 `"null"` 當作傳送者身分來信任。如果敏感的訊息傳遞需要可識別的來源，請使用專用的跨來源框架，並搭配能保留該來源的沙箱政策。

來源分離可限制對宿主 DOM 與儲存空間的直接存取。但它不會授權後端請求，也不會讓刻意傳送給該框架的資料對該框架保密。

### 控制遠端程式碼與部署

對於在宿主頁面中執行的遠端程式碼（remote），把發佈遠端程式碼的權限視同變更宿主執行中應用程式的權限：

- 只從宿主控制的設定載入經核准的 HTTPS 遠端 URL。不要讓查詢參數或其他不受信任的輸入決定要執行哪些程式碼。
- 選擇不可變且經過審查的發行版本，包含進入點腳本及其相依的區塊（chunk）。保留一個已知良好的版本以供回復。
- 將 shell 與各個遠端的部署憑證分開。這可限制對其他部署的直接變更，但無法遏制已被信任在 shell 中執行、且遭入侵的遠端程式碼。請參閱 [CI/CD 安全 Cheat Sheet](CI_CD_Security_Cheat_Sheet.md)。
- 在載入器支援時使用[子資源完整性（Subresource Integrity）](Third_Party_Javascript_Management_Cheat_Sheet.md#subresource-integrity)。請確認動態載入的區塊也被涵蓋；只檢查進入點腳本無法驗證它之後載入的所有內容。完整性檢查只能偵測位元組是否被更動，無法偵測已核准版本中的惡意行為。
- 將宿主的[內容安全政策（Content Security Policy，CSP）](Content_Security_Policy_Cheat_Sheet.md)套用於遠端載入。被允許的腳本來源仍然是受信任的程式碼；CSP 不會讓某個被允許的微前端與另一個被允許的微前端相互隔離。

## 限制跨應用程式通訊

對每一組宿主／框架配對套用一般的[網頁訊息傳遞指引](HTML5_Security_Cheat_Sheet.md#web-messaging)：設定精確的 `targetOrigin`、精確比對 `event.origin`，並驗證訊息資料。此外，遵循 [postMessage 安全指引](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage#security_concerns)：

- 為每一組配對定義小型的訊息合約。只接受接收端功能所需的訊息類型與酬載欄位。
- 除了來源之外，還要檢查 `event.source` 是否為預期框架的 `contentWindow` 或預期的父視窗。多個框架可能共用同一個來源。
- 只傳遞該操作所需的最少資料。避免把憑證或敏感狀態廣播給每個功能。

這些檢查只能識別傳送端的來源與視窗，無法識別目前使用者的權限。要求特權操作的訊息仍然必須經過伺服器端授權。它們也無法防範在預期傳送端內部執行的遭入侵程式碼。

共用的頁面內事件匯流排（event bus）在其參與者之間，沒有由瀏覽器強制執行的身分邊界。不要把事件名稱或應用程式識別碼當作權限的證明。

## 強制執行後端授權並限制共用資料

### 在伺服器上授權每個請求

不論是 shell 還是遠端微前端，都無法在用戶端程式碼中強制執行授權。路由守衛、隱藏的控制項與用戶端角色檢查只影響呈現方式，而且可以被繞過。

對每個後端請求，不論由哪個前端發起，都要針對所請求的操作、資源與租戶（tenant）強制執行權限。不要信任由 shell 或遠端提供的角色、租戶識別碼或權限旗標。適當時使用共用的伺服器端政策，讓各自獨立開發的功能套用一致的檢查。請參閱[授權 Cheat Sheet](Authorization_Cheat_Sheet.md#validate-the-permissions-on-every-request)。

### 不要把敏感狀態放進共用的執行環境

瀏覽器儲存空間是[依來源分隔](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Same-origin_policy#cross-origin_data_storage_access)的。儲存金鑰前綴、分開的狀態儲存區與元件邊界，都無法在同一頁面的腳本之間提供安全隔離。請把暴露在頁面或來源儲存空間中的資料，視為在那裡執行的每個遠端程式碼都能取得。

不要把工作階段識別碼放在 `localStorage` 與 `sessionStorage` 中。使用 backend-for-frontend 時，請把上游存取權杖保留在伺服器上，並依照[工作階段管理 Cheat Sheet](Session_Management_Cheat_Sheet.md#cookies)設定工作階段 cookie。`HttpOnly` cookie 可防止 JavaScript 讀取該 cookie，但宿主中遭入侵的程式碼仍可發出已驗證的請求。對以 cookie 驗證的操作套用[跨站請求偽造防護](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)。

只回傳已驗證使用者有權存取的資料。在登出或租戶變更時清除共用狀態與快取的回應，以避免顯示過時的資料。這項清理無法取代後端的租戶檢查，也無法保護已暴露給遭入侵遠端程式碼的資訊。

## 參考資料

- [MDN: Same-Origin Policy](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Same-origin_policy)
- [MDN: postMessage Security Concerns](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage#security_concerns)
- [MDN: iframe Sandbox](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/iframe#sandbox)
