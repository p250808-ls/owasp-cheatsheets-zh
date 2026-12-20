# Cross-site leaks Cheat Sheet

## 簡介

本文說明針對跨站洩漏（cross-site leaks，XS Leaks）弱點的攻擊範例與防禦方式。由於這個弱點是建立在現代網頁瀏覽器的核心機制上，因此也被稱為瀏覽器旁路通道攻擊（side-channel attack）。XS-Leaks 攻擊試圖利用網站之間跨站通訊中，看似微不足道的資訊交換。這些資訊可以推論出先前提出的、有關受害者使用者帳號的問題答案。請看下列範例：

- 使用者目前是否已登入？
- 使用者 ID 是否為 1337？
- 使用者是否為管理員？
- 使用者的聯絡人清單中，是否有某個特定電子郵件地址的人？

根據這類問題，攻擊者可能會依應用程式的情境嘗試推導出答案。多數情況下，答案是二元的（是或否）。這個弱點的影響程度，高度取決於應用程式的風險輪廓。儘管如此，XS Leaks 仍可能對使用者的隱私與匿名性構成實際威脅。

## 攻擊向量

![XS Leaks Attack Vector](../assets/XS_Attack_Vector.png)

- 整個攻擊都發生在受害者的瀏覽器端，就像 XSS 攻擊一樣
- 在某些情況下，受害者必須在攻擊者的網站上停留較長時間，攻擊才會成功。

## 同源政策（Same Origin Policy，SOP）

在說明攻擊之前，最好先了解瀏覽器中最關鍵的安全機制之一：同源政策（Same-origin Policy）。幾個重點如下：

- 如果兩個 URL 的**協定**、**連接埠**與**主機**都相同，則視為**同源（same-origin）**
- 任何來源都可以向另一個來源發送請求，但由於同源政策，它們無法直接讀取回應
- 同源政策可以透過[跨來源資源共用（Cross Origin Resource Sharing，CORS）](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)放寬。

| Origin A              | Origin B                  | 是否同源？                   |
| -------------         | -------------             | -------------                  |
| `https://example.com` | `http://sub.example.com`  | 否，主機不同             |
| `https://example.com` | `https://example.com:443` | 是！Origin A 隱含使用此連接埠 |

雖然 SOP 原則保護我們不會在跨來源通訊中存取資訊，但 XS-Leaks 攻擊可以根據殘留的資料推論出一些資訊。

## SameSite Cookie

Cookie 的 SameSite 屬性會告訴瀏覽器，是否應該在來自其他網站的請求中包含該 cookie。SameSite 屬性可以接受下列值：

- `None` - cookie 會附加在來自其他網站的請求中，但必須透過安全的 HTTPS 通道傳送
- `Lax` - 如果請求方法為 GET，且該請求是對頂層導覽（top-level navigation，亦即導覽會改變瀏覽器網址列中的位址）所發出，cookie 才會附加在來自其他頁面的請求中
- `Strict` - cookie 絕不會從其他網站傳送

值得一提的是，以 Chromium 為基礎的瀏覽器的做法：沒有設定 SameSite 屬性的 cookie 預設會被視為 Lax。

SameSite cookie 是針對**某些**類型的 XS Leaks 與 [CSRF 攻擊](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)的一種強大**縱深防禦**機制，可以大幅縮小攻擊面，但可能無法完全阻斷它們（例如，請參閱[以視窗為基礎的 XS Leak](https://soheilkhodayari.github.io/same-site-wiki/docs/attacks/xs-leaks.html)攻擊，如[框架計數（frame counting）](https://xsleaks.dev/docs/attacks/frame-counting/)與[導覽（navigation）](https://xsleaks.dev/docs/attacks/navigations/)）。

### 我們如何得知兩個網站是 SameSite？

![XS Leaks eTLD explanation](../assets/XS_Leaks_eTLD.png)

對 SameSite cookie 而言，[站點（site）](https://developer.mozilla.org/en-US/docs/Glossary/Site)由協定（scheme）與可註冊網域（eTLD+1）組成，連接埠不屬於站點的一部分。例如：

| 完整 URL                                      | 站點（scheme + eTLD+1）             |
| --------------------------------------------  | ------------------------  |
| `https://example.com:443/data?query=test`     | `https://example.com`     |

為什麼我們談的是 eTLD+1，而不是單純的 TLD+1？這是因為有像 `.github.io` 或 `.eu.org` 這樣的網域。這類部分的粒度不夠細，無法良好地比較。因此建立了「有效」TLD（eTLD）的清單，可以在[這裡](https://publicsuffix.org/list/public_suffix_list.dat)找到。

協定與 eTLD+1 都相同的站點，會被視為 same-site。例如：

| Origin A                  | Origin B                   | 是否 SameSite？                    |
| ------------------------- | -------------------------- | ---------------------        |
| `https://example.com`     | `http://example.com`       | 否，協定不同    |
| `https://evil.net`        | `https://example.com`      | 否，eTLD+1 不同          |
| `https://sub.example.com` | `https://data.example.com` | 是，子網域不影響 |

有關 SameSite 的更多資訊，請參閱這篇很棒的文章 [Understanding "same-site"](https://web.dev/same-site-same-origin/)。

## 利用元素 ID 屬性的攻擊

DOM 中的元素可以有 ID 屬性，且在文件中必須是唯一的。例如：

```html
<button id="pro">Pro account</button>
```

如果我們在 URL 後面附加雜湊（hash），例如 `https://example.com#pro`，瀏覽器會自動聚焦（focus）在具有該 ID 的元素上。此外，JavaScript 的[聚焦事件（focus event）](https://developer.mozilla.org/en-US/docs/Web/API/Element/focus_event)也會被觸發。攻擊者可以嘗試在自己控制的頁面上，用特定來源把該應用程式嵌入 iframe：

![XS-Leaks-ID](../assets/XS_Leaks_ID.png)

然後在主文件中加入[失焦事件（blur event）](https://developer.mozilla.org/en-US/docs/Web/API/Element/blur_event)（與聚焦相反）的監聽器。當受害者造訪攻擊者的網站時，失焦事件就會被觸發。攻擊者便能推斷受害者擁有 pro 帳號。

### 防禦

#### 框架防護

如果你不需要讓其他來源把你的應用程式嵌入框架，可以考慮使用以下兩種機制之一：

- **Content Security Policy `frame-ancestors`** 指令。[閱讀更多語法說明](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors)。
- **X-Frame-Options** - 主要在你想支援舊版瀏覽器時使用。

設定框架防護可以有效阻止在攻擊者控制的來源上把你的應用程式嵌入框架，並可防範其他攻擊，例如[點擊劫持（Clickjacking）](https://cheatsheetseries.owasp.org/cheatsheets/Clickjacking_Defense_Cheat_Sheet.html)。

#### Fetch metadata（Sec-Fetch-Dest）

Sec-Fetch-Dest 標頭提供有關請求最終目標的資訊。此標頭由瀏覽器自動帶入，是 Fetch Metadata 標準中的標頭之一。

利用 Sec-Fetch-Dest，你可以建立有效的自有資源隔離政策，例如：

```javascript
app.get('/', (req, res) => {
    if (req.get('Sec-Fetch-Dest') === 'iframe') {
        return res.sendStatus(403);
    }
    res.send({
        message: 'Hello!'
    });
});
```

![XS Leaks Sec-Fetch-Dest](../assets/XS_Leaks_Sec_Fetch_Dest.png)

如果你想使用 Fetch Metadata 標準中的標頭，請確認你的使用者的瀏覽器支援該標準（可以在[這裡](https://caniuse.com/?search=sec-fetch)查詢）。另外，也請考慮在請求中未包含 Sec-Fetch-* 標頭時，於程式碼中使用適當的後備（fallback）處理。

## 基於錯誤事件的攻擊

一般而言，允許嵌入來自其他來源的資源。例如，你可以在頁面上嵌入來自其他來源的圖片，甚至指令碼。不被允許的是，由於 SOP 政策而讀取跨來源資源。

當瀏覽器發送資源請求時，伺服器會處理請求並決定回應，例如（200 OK 或 404 NOT FOUND）。瀏覽器收到 HTTP 回應後，會依此觸發適當的 JavaScript 事件（onload 或 onerror）。

如此一來，我們可以嘗試載入資源，並根據回應狀態，推斷在已登入受害者的情境下這些資源是否存在。讓我們看看下列情況：

- `GET /api/user/1234` - 200 OK - 目前登入的使用者是 1234，因為我們成功載入了資源（[onload](https://developer.mozilla.org/en-US/docs/Web/API/GlobalEventHandlers/onload) 事件被觸發）
- `GET /api/user/1235` - 401 Unauthorized - 1235 不是目前登入使用者的 ID（會觸發 [onerror](https://developer.mozilla.org/en-US/docs/Web/API/GlobalEventHandlers/onerror) 事件）

根據上述範例，攻擊者可以在其控制的來源上使用 JavaScript，以簡單的迴圈列舉所有值來猜出受害者的 ID。

```javascript
function checkId(id) {
    const script = document.createElement('script');
    script.src = `https://example.com/api/users/${id}`;
    script.onload = () => {
        console.log(`Logged user id: ${id}`);
    };
    document.body.appendChild(script);
}

// Generate array [0, 1, ..., 40]
const ids = Array(41)
    .fill()
    .map((_, i) => i + 0);

for (const id of ids) {
    checkId(id);
}
```

請注意，這裡的攻擊者並不在乎是否能讀取回應主體（即使因為瀏覽器中有如[跨來源資源封鎖（Cross-Origin Resource Blocking）](https://www.chromium.org/Home/chromium-security/corb-for-developers)等穩固的隔離機制而無法讀取）。它只需要 `onload` 事件觸發時所收到的成功資訊。

### 防禦

#### 子資源（SubResource）保護

在某些情況下，可以實作特殊的唯一權杖機制來保護我們的敏感端點。

```
/api/users/1234?token=be930b8cfb5011eb9a030242ac130003
```

- 權杖應該夠長且唯一
- 後端必須正確驗證請求中傳入的權杖

雖然這相當有效，但此方案在正確實作上會產生相當大的額外負擔。

#### Fetch metadata（Sec-Fetch-Site）

此標頭指明請求是從哪裡發出的，可以接受下列值：

- `cross-site`
- `same-origin`
- `same-site`
- `none` - 使用者直接到達該頁面

與 Sec-Fetch-Dest 一樣，此標頭由瀏覽器自動附加到每個請求，也是 Fetch Metadata 標準的一部分。使用範例：

```javascript
app.get('/api/users/:id', authorization, (req, res) => {
    if (req.get('Sec-Fetch-Site') === 'cross-site') {
        return res.sendStatus(403);
    }

    // ... more code

    return res.send({ id: 1234, name: 'John', role: 'admin' });
});
```

#### Cross-Origin-Resource-Policy（CORP）

如果伺服器回傳帶有適當值的此標頭，瀏覽器就不會在另一個應用程式中載入我們網站或來源的資源（即使是靜態圖片）。可能的值：

- `same-site`
- `same-origin`
- `cross-origin`

有關 CORP 的更多資訊，請見[這裡](https://resourcepolicy.fyi/)。

## 針對 postMessage 通訊的攻擊

有時在受控的情況下，我們希望能夠不受 SOP 限制，在不同來源之間交換資訊。這時可以使用 postMessage 機制。請看下面的範例：

```javascript
// Origin: http://example.com
const site = new URLSearchParams(window.location.search).get('site'); // https://evil.com
const popup = window.open(site);
popup.postMessage('secret message!', '*');

// Origin: https://evil.com
window.addEventListener('message', e => {
    alert(e.data) // secret message! - leak
});
```

### 防禦

#### 指定嚴格的 targetOrigin

為了避免像上面這種攻擊者設法取得視窗參照而接收訊息的情況，請務必在 postMessage 中指定精確的 `targetOrigin`。若在 `targetOrigin` 傳入萬用字元 `*`，任何來源都會收到該訊息。

```javascript
// Origin: http://example.com
const site = new URLSearchParams(window.location.search).get('site'); // https://evil.com
const popup = window.open(site);
popup.postMessage('secret message!', 'https://sub.example.com');

// Origin: https://evil.com
window.addEventListener('message', e => {
    alert(e.data) // no data!
});
```

## 框架計數攻擊

視窗中已載入框架（frame）數量的資訊，可能成為洩漏的來源。以一個把搜尋結果載入到框架中的應用程式為例，如果結果為空，該框架就不會出現。

![XS-Leaks-Frame-Counting](../assets/XS_Leaks_Frame_Counting.png)

攻擊者可以透過計算 `window.frames` 物件中的框架數量，取得視窗中已載入框架數量的資訊。

因此，攻擊者最後可以取得電子郵件清單，並以簡單的迴圈依序開啟後續視窗並計算框架數量。如果開啟的視窗中框架數量等於 1，就表示該電子郵件存在於受害者所使用之應用程式的用戶資料庫中。

### 防禦

#### Cross-Origin-Opener-Policy（COOP）

設定此標頭可防止跨來源文件在同一個瀏覽情境群組（browsing context group）中開啟。此方案可確保文件 A 開啟另一份文件時，無法存取其 `window` 物件。可能的值：

- `unsafe-none`
- `same-origin-allow-popups`
- `same-origin`

如果伺服器回傳的 COOP 標頭值為（例如）`same-origin`，攻擊就會失敗：

```javascript
const win = window.open('https://example.com/admin/customers?search=john%40example.com');
console.log(win.frames.length) // Cannot read property 'length' of null
```

## 利用瀏覽器快取的攻擊

瀏覽器快取有助於大幅縮短重新造訪頁面時的載入時間。然而，它也可能帶來資訊洩漏的風險。如果攻擊者能夠在載入時間之後偵測出某個資源是否從快取載入，就可以據此得出一些結論。

原理很簡單：從快取記憶體載入的資源，載入速度會遠比從伺服器載入快得多。

![XS Leaks Cache Attack](../assets/XS_Leaks_Cache_Attack.png)

攻擊者可以在其網站上嵌入一個只有具管理員角色的使用者才能存取的資源，然後使用 JavaScript 讀取特定資源的載入時間，並根據這項資訊推斷該資源是否在快取中。

此範例會選取時間軸中已記錄的第一個符合的[資源計時項目（resource timing entry）](https://developer.mozilla.org/en-US/docs/Web/API/Performance/getEntriesByType#return_value)。請依量測情境設定 `THRESHOLD`；僅憑耗時很短，並不能證明命中快取。

```javascript
    // Illustrative timing threshold for this measurement context
    // const THRESHOLD = ...

    const adminImagePerfEntry = window.performance
        .getEntriesByType('resource')
        .find((entry) => entry.name.endsWith('admin.svg'));

    if (adminImagePerfEntry && adminImagePerfEntry.duration < THRESHOLD) {
        console.log('Possible cache hit (timing heuristic)');
    }
```

### 防禦

#### 圖片使用不可預測的權杖

當使用者希望資源仍然被快取，但攻擊者卻無法得知這件事時，這項技術就很適用。

```
/avatars/admin.svg?token=be930b8cfb5011eb9a030242ac130003
```

- 權杖應在每位使用者的情境中都是唯一的
- 如果攻擊者猜不到此權杖，就無法偵測資源是否從快取載入

#### 使用 Cache-Control 標頭

如果你能接受因每次使用者造訪網站都必須重新從伺服器載入資源而造成的效能下降，就可以停用快取機制。若要對你想保護的資源停用快取，請設定回應標頭 `Cache-Control: no-store`。

## 快速建議

- 如果你的應用程式使用 cookie，請務必設定適當的 [SameSite 屬性](#samesite-cookies)。
- 想想你是否真的要允許應用程式被嵌入框架中。若不需要，請考慮使用[框架防護](#framing-protection)一節所述的機制。
- 為了強化你的應用程式與其他來源之間的隔離，請使用帶有適當值的 [Cross Origin Resource Policy](#cross-origin-resource-policy-corp) 與 [Cross Origin Opener Policy](#cross-origin-opener-policy-coop) 標頭。
- 使用 Fetch Metadata 中可用的標頭，建立你自己的資源隔離政策。

## 參考資料

- [MDN: Cross-Site Leaks](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/XS-Leaks)
- [W3C: Fetch Metadata Request Headers](https://www.w3.org/TR/fetch-metadata/)
