# Cookie 竊取緩解 Cheat Sheet

## 簡介

隨著雙因素驗證（2FA）與 Passkey 的普及，登入流程變得更加穩固，即使攻擊者只竊取到密碼，也已難以進行冒充攻擊。

然而，如果攻擊者改為竊取有效的工作階段 cookie（session cookie），就有可能在該工作階段的存活期間內劫持使用者的工作階段。換句話說，在 cookie 到期之前，竊取工作階段 cookie 的影響與竊取驗證憑證相同。無論你的驗證流程多麼穩固，都不足以作為防範 Cookie 竊取的對策。

Cookie 竊取可能透過惡意程式、網路釣魚或應用程式漏洞發生。請套用 [Session Management Cheat Sheet](Session_Management_Cheat_Sheet.md) 中的預防性控制措施，並監控遭竊 cookie 的濫用情形。偵測是對這些控制措施的補強，而非取代。

## Cookie 竊取緩解

使用者登入時會取得工作階段 cookie。如果這些 cookie 被攻擊者竊取，並從攻擊者的裝置劫持工作階段，工作階段連線中所使用的某些環境資訊就會改變。

例如，如果攻擊者從另一個國家使用遭竊的 cookie，你可以藉由偵測 IP 位址的重大變化來發現。

像這樣，有多種途徑可用來偵測使用者環境已經改變。

- 從不同地區存取（IP 位址）
- 從不同裝置存取（User-Agent）
- 從不同語言設定存取（Accept-Language）
- 在不同的時段存取（Date）

如果在建立工作階段時儲存這些資訊，並在每個請求中進行比對，就能偵測使用者環境是否改變。

當然，僅憑簡單的比對很難做出判斷。例如，使用者換了連線的 Wi-Fi 網路，IP 位址就會改變；使用者更新瀏覽器，User-Agent 就會改變。因此不僅需要比對數值，還要檢查這些值的意義是否沒有重大改變。

### 偽陰性／偽陽性

假設在某個國家被授予存取權的工作階段 cookie，從另一個國家被使用。這可能是攻擊，也可能只是使用者出國旅行。

換句話說，不能只因為 IP 地理位置改變，就斷定那是攻擊。這表示此偵測方法存在**偽陽性（False Positives）**（看起來像攻擊，但其實不是）。

同時，即使 IP 地理位置沒有改變，攻擊者也有可能從同一個國家內發動攻擊。這表示此偵測方法存在**偽陰性（False Negatives）**（看起來不是攻擊，但其實是）。

### Cookie 竊取偵測

如需實作案例研究，請參閱 [Slack 的遭竊 cookie 偵測設計](https://slack.engineering/catching-compromised-cookies/)。

在建立工作階段時將工作階段資訊儲存在伺服器端，就能在這些資訊發生重大變化時偵測到工作階段劫持。

以下是應該儲存的核心資訊。

- IP Address
- User-Agent
- Accept-Language
- Date

此外，下列會隨裝置與作業系統而不同的標頭，也適合作為監控目標。

- Accept
- Accept-Encoding

下列 [`Sec-CH-*` Client Hint 標頭](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Client_hints#hint_types)提供有關瀏覽器、裝置或使用者偏好的資訊。這些與描述請求情境的 [`Sec-Fetch-*` Fetch Metadata 標頭](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Sec-Fetch-Site)不同。Client Hints 可能因瀏覽器支援度、伺服器要求與用戶端權限而被省略，因此應將其視為選用的訊號。

- sec-ch-prefers-color-scheme
- sec-ch-ua
- sec-ch-ua-arch
- sec-ch-ua-bitness
- sec-ch-ua-form-factors
- sec-ch-ua-full-version
- sec-ch-ua-full-version-list
- sec-ch-ua-mobile
- sec-ch-ua-model
- sec-ch-ua-platform
- sec-ch-ua-platform-version
- sec-ch-ua-wow64

以下示意性的 Express 範例假設有伺服器端的工作階段儲存區，以及會填入 `req.clientIP` 與 `req.session` 的受信任中介軟體（middleware）。請使用 [Express 的 `req.get()`](https://expressjs.com/en/5x/api/request/#reqget) 讀取請求標頭，並在建立工作階段時使用伺服器的時間戳記：

```js
const session = SessionStorage.create()
session.save({
  ip: req.clientIP,
  user_agent: req.get("User-Agent"),
  date: Date.now(),
  accept_language: req.get("Accept-Language"),
  // ...
})
```

如果在每次收到請求時比對這些資訊，發現有大幅變化，就可能表示工作階段已被劫持。

### 工作階段驗證

如果工作階段有可能已被劫持，最可靠的驗證方式是重新驗證身分。如果暫時使該使用者的工作階段失效，要求他們再次驗證，然後給他們新的工作階段 cookie，攻擊者就再也無法利用遭竊的 cookie 做任何事。

然而，如前所述，監控工作階段有可能產生偽陽性，所以若太頻繁要求重新驗證，會讓使用者的體驗不佳。

CAPTCHA 可能有助於限制自動化濫用，但它無法證明請求者掌控綁定於該帳號的驗證器，而這才是[驗證](https://pages.nist.gov/800-63-4/sp800-63b/introduction/)的基礎。不要把通過 CAPTCHA 當作對疑似遭竊工作階段的驗證。在恢復仰賴該工作階段信任的存取權之前，請使用[以帳號綁定之驗證器進行重新驗證](Authentication_Cheat_Sheet.md#re-authentication-after-risk-events)。

在此範例中，當某個訊號需要重新驗證時，比對輔助函式會回傳 `false`。它們必須考量缺少標頭的情況與合法的變更。[Express 中介軟體必須結束回應或呼叫 `next()`](https://expressjs.com/en/guide/using-middleware/)。下面的錯誤回應會阻擋這個請求；應用程式還必須限制或使可疑的工作階段失效，並在恢復存取權之前完成以帳號綁定之驗證器進行的重新驗證。此範例並未實作工作階段儲存、授權或 CSRF 防護。

```js
function cookieTheftDetectionMiddleware(req, res, next) {
  const currentIP = req.clientIP
  const expectedIP = req.session.ip
  if (checkGeoIPRange(currentIP, expectedIP) === false) {
    return res.status(403).send("Reauthentication required")
  }
  const currentUA = req.get("User-Agent")
  const expectedUA = req.session.user_agent
  if (checkUserAgent(currentUA, expectedUA) === false) {
    return res.status(403).send("Reauthentication required")
  }

  next()
}

app.post("/users/delete", cookieTheftDetectionMiddleware, (req, res) => {
 // ...
})
```

通常，這類函式會以中介軟體的形式提供，或是由安裝在網頁伺服器前方的 WAF（Web Application Firewall，網頁應用程式防火牆）提供。

如果這種比對對效能有顯著影響，可以進行調校，為每個路徑設定優先順序，只對檢視或修改重要資訊的端點進行密集檢查。

## 裝置綁定工作階段憑證

一般的工作階段 cookie 屬於持有者憑證（bearer credential）：任何持有有效 cookie 的人，在其到期或伺服器使其失效之前都可以使用。

裝置綁定工作階段憑證（Device Bound Session Credentials，DBSC）會在更新短效 cookie 時，使用裝置綁定的簽章金鑰來證明持有權，如 [DBSC 更新設計](https://github.com/w3c/webappsec-dbsc/blob/main/README.md#browser-initiated-refreshes)所述。一般的應用程式請求仍然把這些 cookie 當作持有者憑證使用；DBSC 並不會把每個請求都綁定到該金鑰。

攻擊者可以在遭竊 cookie 的剩餘存活期間內重放（replay）它。保護金鑰可以限制攻擊者從另一個裝置更新工作階段的能力；但這並不會讓遭竊的 cookie 立即失效。

當攻擊者仍保有對遭入侵之瀏覽器或裝置的存取權時，DBSC 也無法防止濫用。這類攻擊者可能取得新的 cookie，或透過遭入侵的環境使用受保護的金鑰。在選擇工作階段存活期與事件應變控制措施時，請考量這些[已記載的威脅模型限制](https://github.com/w3c/webappsec-dbsc/blob/main/README.md#non-goals)。

## 參考資料

- [NIST SP 800-63B-4: Authentication and Authenticator Management](https://pages.nist.gov/800-63-4/sp800-63b.html)
- [Device Bound Session Credentials explainer](https://github.com/w3c/webappsec-dbsc/blob/main/README.md)
