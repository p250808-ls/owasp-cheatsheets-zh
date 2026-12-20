# 點擊劫持防禦 Cheat Sheet

## 簡介

本 Cheat Sheet 旨在為開發者提供如何防禦[點擊劫持（Clickjacking）](https://owasp.org/www-community/attacks/Clickjacking)（又稱 UI 覆蓋攻擊，UI redress attack）的指引。

有三種主要機制可用來防禦這類攻擊：

- 使用 [X-Frame-Options](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Frame-Options) 或 [Content Security Policy（frame-ancestors）](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Security-Policy/frame-ancestors) HTTP 標頭，防止瀏覽器在框架（frame）中載入該頁面。
- 使用 [SameSite](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie#samesitesamesite-value) cookie 屬性，防止工作階段 cookie 被包含在跨站 iframe 請求中。
- 在頁面中實作 JavaScript 程式碼，試圖防止它被載入到框架中（稱為「frame-buster」，破框程式）。

這些機制處理的是基於框架的點擊劫持。[DoubleClickjacking](#defending-against-doubleclickjacking) 使用的是獨立視窗，對敏感操作需要額外的防護措施。

請注意，這些機制彼此獨立，只要可能，應該實作其中不只一種，以提供縱深防禦。

## 使用 Content Security Policy（CSP）frame-ancestors 指令進行防禦

`frame-ancestors` 指令可用在 Content-Security-Policy HTTP 回應標頭中，用來表明瀏覽器是否應被允許在 `<frame>` 或 `<iframe>` 中渲染某個頁面。網站可以藉此確保其內容不會被嵌入其他網站，進而避免點擊劫持攻擊。

`frame-ancestors` 讓網站能以一般的 Content Security Policy 語意授權多個網域。

### Content-Security-Policy: frame-ancestors 範例

CSP frame-ancestors 的常見用法：

- `Content-Security-Policy: frame-ancestors 'none';`
    - 這會防止任何網域將該內容放入框架。除非已確認有特定的框架需求，否則建議使用此設定。
- `Content-Security-Policy: frame-ancestors 'self';`
    - 這只允許目前的網站將該內容放入框架。
- `Content-Security-Policy: frame-ancestors 'self' https://*.somesite.com https://myfriend.site.com;`
    - 對於 HTTPS 頁面，這允許它自己的來源（origin）、`somesite.com` 的 HTTPS 子網域，以及 `https://myfriend.site.com` 將它放入框架。這兩個 HTTPS 主機運算式使用預設連接埠（443）。[萬用字元比對的是子網域](https://www.w3.org/TR/CSP3/#match-hosts)，不包含單獨的 `somesite.com` 主機；如有需要，請明確加入該主機。

請注意，`self` 與 `none` 兩側必須加上單引號，但其他來源運算式則不可加上單引號。

更多細節與更複雜的範例，請參閱下列文件：

- <https://w3c.github.io/webappsec-csp/#directive-frame-ancestors>
- <https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Security-Policy/frame-ancestors>

### 限制

**X-Frame-Options 優先：** [CSP 規格中「與 X-Frame-Options 的關係」一節](https://w3c.github.io/webappsec-csp/#frame-ancestors-and-frame-options)寫道：「*如果某個資源是搭配包含名為 frame-ancestors 的指令、且其處置方式（disposition）為 "enforce" 的政策所傳遞，則 X-Frame-Options 標頭必須（MUST）被忽略*」，但較舊的瀏覽器版本（例如 Chrome 40 與 Firefox 35）忽略了這項要求，而是遵循 X-Frame-Options 標頭。

### 瀏覽器支援

下列[瀏覽器](https://caniuse.com/?search=frame-ancestors)支援 CSP frame-ancestors。

參考資料：

- [Mozilla Developer Network](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Security-Policy/frame-ancestors#browser_compatibility)

## 使用 X-Frame-Options 回應標頭進行防禦

`X-Frame-Options` HTTP 回應標頭可用來表明瀏覽器是否應被允許在 `<frame>` 或 `<iframe>` 中渲染某個頁面。網站可以藉此確保其內容不會被嵌入其他網站，進而避免點擊劫持攻擊。請對所有包含 HTML 內容的回應設定 X-Frame-Options 標頭。可能的值為 "DENY"、"SAMEORIGIN" 或 "ALLOW-FROM uri"

### X-Frame-Options 標頭類型

X-Frame-Options 標頭有三種可能的值：

- **DENY**，防止任何網域將該內容放入框架。除非已確認有特定的框架需求，否則建議使用 "DENY" 設定。
- **SAMEORIGIN**，只允許目前的網站將該內容放入框架。
- **ALLOW-FROM uri**，允許指定的 'uri' 將此頁面放入框架。（例如 `ALLOW-FROM http://www.example.com`）。
    - 這是一個已過時的指令，在現代瀏覽器中已不再有效。
    - 請查看下方的限制，因為若瀏覽器不支援，它會失敗後放行（fail open）。
    - 其他瀏覽器改為支援新的 [CSP frame-ancestors 指令](https://w3c.github.io/webappsec-csp/#directive-frame-ancestors)。少數瀏覽器兩者都支援。

### 瀏覽器支援

下列[瀏覽器](https://caniuse.com/#search=X-Frame-Options)支援 X-Frame-Options 標頭。

參考資料：

- [Mozilla Developer Network](https://developer.mozilla.org/en-US/docs/web/http/headers/x-frame-options#browser_compatibility)
- [IETF Draft](https://datatracker.ietf.org/doc/draft-ietf-websec-x-frame-options/)
- [X-Frame-Options Compatibility Test](https://erlend.oftedal.no/blog/tools/xframeoptions/) - 請在此查看 X-Frame-Options 標頭的最新瀏覽器支援資訊

### 實作

要實作這項保護，你需要對任何想要防止被以破框方式進行點擊劫持的頁面，加入 `X-Frame-Options` HTTP 回應標頭。做法之一是手動對每個頁面加入該 HTTP 回應標頭。另一種可能較簡單的做法，是實作一個過濾器，自動對每個頁面加入該標頭，或是在 Web 應用程式防火牆（WAF）或 Web／應用程式伺服器層級加入。

### 常見的防禦錯誤

嘗試套用 X-Frame-Options 指令的 meta 標籤是「無效的」。例如，`<meta http-equiv="X-Frame-Options" content="deny">` 不會生效。你必須如上所述，將 X-FRAME-OPTIONS 指令套用為 HTTP 回應標頭。同樣的規則也適用於 Content Security Policy（CSP）的 `frame-ancestors` 指令，它必須設定為 HTTP 回應標頭，而不是放在 `<meta>` 標籤中。

### 限制

- **逐頁指定政策**：必須對每個頁面指定政策，這會使部署變得複雜。若能提供在整個網站層級強制執行的能力（例如在登入時），可能會簡化採用。
- **多網域網站的問題**：目前的實作不允許網站管理員提供一份允許將頁面放入框架的網域清單。雖然列出允許的網域可能有危險，但在某些情況下，網站管理員可能別無選擇，必須使用不只一個主機名稱。
- **ALLOW-FROM 的瀏覽器支援**：ALLOW-FROM 選項已過時，在現代瀏覽器中不再有效。請小心不要依賴 ALLOW-FROM。如果你套用了它而瀏覽器不支援，你就會「沒有任何」點擊劫持防禦。
- **不支援多個選項**：沒有辦法讓目前的網站與第三方網站同時將同一個回應放入框架。瀏覽器只會採用一個 X-Frame-Options 標頭，而且該標頭上只採用一個值。
- **對於巢狀框架，`SAMEORIGIN` 要求[每一個祖先](https://html.spec.whatwg.org/multipage/speculative-loading.html#the-x-frame-options-header)都與子框架共用同一個來源。** 在圖中，父框架與子框架共用同一個來源。瀏覽器仍會封鎖子框架，因為位於 `https://friendlysite.invalid` 的頂層頁面具有不同的來源。現代瀏覽器會忽略 `ALLOW-FROM`。如果你信任兩個來源都可以將子框架放入框架，請在子框架的回應中送出 `Content-Security-Policy: frame-ancestors 'self' https://friendlysite.invalid`。瀏覽器會[依此清單檢查每一個祖先](https://w3c.github.io/webappsec-csp/#frame-ancestors-navigation-response)。

![NestedFrames](../assets/Clickjacking_Defense_Cheat_Sheet_NestedFrames.png)

- **X-Frame-Options 已被棄用** 雖然主要瀏覽器都支援 X-Frame-Options 標頭，但它已被 CSP Level 2 規格中的 frame-ancestors 指令所取代而淘汰。
- **代理伺服器（Proxy）** 網頁代理伺服器以會新增與移除標頭而惡名昭彰。如果網頁代理伺服器移除了 X-Frame-Options 標頭，網站就會失去其框架保護。

## 使用 SameSite Cookie 進行防禦

標記為 `SameSite=Strict` 或 `SameSite=Lax` 的 cookie，不會隨[跨站 iframe 請求](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie#samesitesamesite-value)送出。這可以防止依賴這些 cookie 進行驗證的點擊劫持。關於其其他安全用途，請參閱 [CSRF 關於 SameSite 的指引](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md#samesite-cookie-attribute)。

SameSite 並不會阻擋框架嵌入，也不會對同站（same-site）請求扣住 cookie。由攻擊者控制、使用相同協定（scheme）的同層級子網域，可以[在屬於同站的同時仍然是不同的來源](https://developer.mozilla.org/en-US/docs/Glossary/Site)。即使已設定 SameSite cookie，仍請使用 [CSP `frame-ancestors`](#defending-with-content-security-policy-csp-frame-ancestors-directive) 來限制哪些來源可以將該頁面放入框架。

### 限制

如果點擊劫持攻擊不需要使用者處於已驗證狀態，這個屬性就無法提供任何保護。

此外，雖然 `SameSite` 屬性受到[大多數現代瀏覽器](https://caniuse.com/#feat=same-site-cookie-attribute)支援，但仍有一些使用者（截至 2020 年 11 月約 6%）所使用的瀏覽器不支援它。

使用此屬性應被視為縱深防禦做法的一部分，不應把它當作防範點擊劫持的唯一保護措施。

## 防禦 DoubleClickjacking

[DoubleClickjacking](https://evil.blog/2024/12/doubleclickjacking-what.html) 會誘騙使用者在雙擊（double-click）期間，啟動另一個視窗中的敏感控制項。目標頁面是頂層視窗，因此像 `X-Frame-Options` 與 CSP `frame-ancestors` 這類框架限制無法防止這種攻擊。

[`SameSite` 控制 cookie 是否隨跨站請求一起送出](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)。`Lax` 允許 cookie 隨使用安全 HTTP 方法的頂層導覽一起送出，而 `Strict` 則在最初的跨站請求中扣住它們。這兩種政策都無法驗證使用者是否有意進行最終產生的動作。

對於你的應用程式所控制的頁面，例如同意畫面、付款確認以及帳號安全設定：

- 對於高風險動作，要求使用者檢視該動作的詳細資料，並完成[交易授權](Transaction_Authorization_Cheat_Sheet.md)。請在伺服器端強制執行授權；單靠一個額外的確認按鈕，並不足以完整防禦 UI 覆蓋。
- 如 [Paulos Yibelo 的揭露](https://evil.blog/2024/12/doubleclickjacking-what.html)所述，把「在有先前互動之前先停用敏感控制項」視為一項建議的輔助緩解措施。單憑滑鼠移動或按下按鍵，並不足以證明使用者理解或同意該動作。
- 如果你採用此緩解措施，請讓控制項從一開始就以停用狀態渲染，並測試使用者能否透過滑鼠、鍵盤、觸控與輔助科技來啟用並觸發它們。[Click 事件支援所有這些輸入方式](https://developer.mozilla.org/en-US/docs/Web/API/Element/click_event)；不要要求每位使用者都必須移動滑鼠或按下按鍵。
- 針對基於框架的攻擊，請保留上述的框架防禦。用戶端的互動檢查是對這些防禦的補充，並不能取代交易授權。

## 目前最佳的舊版瀏覽器破框指令碼

防禦點擊劫持的方法之一，是在每個不應被放入框架的頁面中，加入「破框」（frame-breaker）指令碼。以下做法即使在不支援 X-Frame-Options 標頭的舊版瀏覽器中，也能防止網頁被放入框架。

在文件的 HEAD 元素中，加入以下內容：

首先，為 style 元素本身套用一個 ID：

```html
<style id="antiClickjack">
    body{display:none !important;}
</style>
```

然後，緊接著在指令碼中依其 ID 刪除該 style：

```html
<script type="text/javascript">
    if (self === top) {
        var antiClickjack = document.getElementById("antiClickjack");
        antiClickjack.parentNode.removeChild(antiClickjack);
    } else {
        top.location = self.location;
    }
</script>
```

如此一來，所有內容都可以放在文件的 HEAD 中，你的 API 中也只需要一個方法／標籤庫（taglib）。

## window.confirm() 保護

使用 X-Frame-Options 或破框指令碼是比較能失敗即安全的點擊劫持防護方式。然而，在內容必須能被放入框架的情境下，可以使用 `window.confirm()`，透過告知使用者即將執行的動作，來協助緩解點擊劫持。

請把 `window.confirm()` 視為輔助性的確認，而不是保證使用者一定會看到對話框或來源標示。瀏覽器可以[抑制簡易對話框](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#cannot-show-simple-dialogs)，例如在沒有 `allow-modals` 的沙箱框架中；此時 `confirm()` 會回傳 `false`。只有在結果為 `true` 之後才執行該動作，如下所示：

```html
<script type="text/javascript">
    var action_confirm = window.confirm("Are you sure you want to delete your youtube account?")
    if (action_confirm) {
        //... Perform action
    } else {
        //... The user does not want to perform the requested action.`
    }
</script>
```

## 不安全且無效的指令碼 請勿使用

請看以下這段程式碼，它**不建議**用於防禦點擊劫持：

```html
<script>if (top!=self) top.location.href=self.location.href</script>
```

這個簡單的破框指令碼，試圖透過強制父視窗載入目前框架的 URL，來防止頁面被納入框架或 iframe。遺憾的是，已有多種擊敗這類指令碼的方法被公開。我們在此概述一些。

### 雙重框架（Double Framing）

有些破框技術會藉由對 `parent.location` 賦值來導向正確的頁面。如果受害者頁面只被單一頁面放入框架，這種做法運作良好。然而，如果攻擊者把受害者放在一個框架內、再把該框架放入另一個框架（雙重框架），那麼由於**子孫框架導覽政策（descendant frame navigation policy）**，在所有主流瀏覽器中，存取 `parent.location` 都會成為安全性違規。這個安全性違規會使反制的導覽動作失效。

**受害者的破框程式碼：**

```javascript
if(top.location != self.location) {
    parent.location = self.location;
}
```

**攻擊者的頂層框架：**

```html
<iframe src="attacker2.html">
```

**攻擊者的子框架：**

```html
<iframe src="http://www.victim.com">
```

### onBeforeUnload 事件

使用者可以手動取消由被框架頁面所送出的任何導覽請求。為了利用這一點，框架頁面會註冊一個 `onBeforeUnload` 處理函式，每當框架頁面因導覽而即將被卸載時，就會呼叫它。該處理函式會回傳一個字串，成為顯示給使用者的提示訊息的一部分。

假設攻擊者想要把 PayPal 放入框架。他註冊了一個卸載處理函式，回傳字串「Do you want to exit PayPal?」。當這個字串顯示給使用者時，使用者很可能會取消導覽，從而擊敗 PayPal 的破框嘗試。

攻擊者使用以下程式碼，在頂層頁面註冊卸載事件來發動這個攻擊：

```html
<script>
    window.onbeforeunload = function(){
        return "Asking the user nicely";
    }
</script>

<iframe src="http://www.paypal.com">
```

PayPal 的破框程式碼會產生一個 `BeforeUnload` 事件，啟動我們的函式，並提示使用者取消該導覽事件。

### 無內容清空（No-Content Flushing）

前一種攻擊需要使用者互動，但同樣的攻擊也可以在不提示使用者的情況下完成。現代瀏覽器讓攻擊者能夠在 `onBeforeUnload` 事件處理函式中，藉由對一個回應「*204 - No Content*」的網站反覆送出導覽請求，自動取消傳入的導覽請求。

導覽至一個 No Content 網站實際上等於什麼都沒做（NOP），但會清空請求管線，從而取消原本的導覽請求。以下是做到這一點的範例程式碼：

```javascript
var preventbust = 0
window.onbeforeunload = function() { killbust++ }
setInterval( function() {
    if(killbust > 0){
    killbust = 2;
    window.top.location = 'http://nocontent204.com'
    }
}, 1);
```

```html
<iframe src="http://www.victim.com">
```

### 受限制區域（Restricted zones）

大多數破框做法依賴被框架頁面中的 JavaScript 來偵測是否被框架，並讓自己跳出框架。如果在子框架的情境中停用了 JavaScript，破框程式碼就不會執行。遺憾的是，有幾種方法可以在子框架中限制 JavaScript：

**在 Chrome 中：**

```html
<iframe src="http://www.victim.com" sandbox></iframe>
```

**Firefox：**

在父頁面中啟用 [designMode](https://developer.mozilla.org/en-US/docs/Web/API/Document/designMode)。雖然現代瀏覽器仍支援 designMode，但在目前的瀏覽器版本中，它作為點擊劫持攻擊途徑的有效性可能有所不同。

```javascript
document.designMode = "on";
```

## 參考資料

- [MDN: Content-Security-Policy frame-ancestors Directive](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Security-Policy/frame-ancestors)
- [MDN: X-Frame-Options](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Frame-Options)
