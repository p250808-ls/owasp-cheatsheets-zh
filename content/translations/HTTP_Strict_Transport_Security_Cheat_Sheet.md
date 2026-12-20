# HTTP Strict Transport Security Cheat Sheet

## 簡介

HTTP [Strict Transport Security](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security)（又稱 **HSTS**）是一項由網頁應用程式自行選擇啟用的安全強化機制，透過一個特殊的回應標頭來指定。支援的瀏覽器收到此標頭後，就不會再以 HTTP 向指定網域傳送任何通訊，而是改以 HTTPS 傳送所有通訊。它也會讓瀏覽器不再顯示可以讓使用者略過警告繼續進入 HTTPS 網站的提示。

IETF 於 2012 年底發布了此規範，即 [RFC 6797](http://tools.ietf.org/html/rfc6797)（HTTP Strict Transport Security (HSTS)）。

## 威脅

HSTS 可以處理下列威脅：

- 使用者將 `http://example.com` 加入書籤或手動輸入，因而可能遭受中間人（man-in-the-middle）攻擊者攻擊
    - HSTS 會自動把目標網域的 HTTP 請求重新導向到 HTTPS
- 本應完全使用 HTTPS 的網頁應用程式，不小心含有 HTTP 連結或以 HTTP 提供內容
    - HSTS 會自動把目標網域的 HTTP 請求重新導向到 HTTPS
- 中間人攻擊者使用無效憑證攔截受害使用者的流量，並期望使用者接受該不良憑證
    - HSTS 不允許使用者略過無效憑證的警告訊息

## 範例

此範例為發出標頭的主機設定了很長的 max-age（2 年 = 63072000 秒）。若沒有 `includeSubDomains`，[此政策不會延伸到其子網域](https://www.rfc-editor.org/rfc/rfc6797.html#section-6.1.2)；請參閱下方的[子網域 cookie 風險](#problems)：

`Strict-Transport-Security: max-age=63072000`

若目前與未來所有子網域都會使用 HTTPS，此範例就很適用。這是較安全的選項，但會封鎖某些只能以 HTTP 提供的頁面：

`Strict-Transport-Security: max-age=63072000; includeSubDomains`

若目前與未來所有子網域都會使用 HTTPS，此範例就很適用。此範例設定了很短的 max-age，以防初次上線時出錯：

`Strict-Transport-Security: max-age=86400; includeSubDomains`

**建議做法：**

- 如果網站擁有者希望自己的網域被納入由 Chrome 維護（並供 Firefox 與 Safari 使用）的 [HSTS preload 清單](https://hstspreload.org)，請使用下方的標頭。
- 從你的網站送出 `preload` 指令可能造成**永久性的後果**：若日後需要改回 HTTP，使用者將無法存取你的網站及其所有子網域。送出帶有 `preload` 的標頭之前，請先閱讀 [preload 移除](https://hstspreload.org/#removal)的詳細說明。

`Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`

`preload` 旗標表示網站擁有者同意將其網域預先載入。網站擁有者之後仍需自行將網域提交到該清單。

## 問題

網站擁有者可以利用 HSTS 在不使用 cookie 的情況下識別使用者，這可能造成嚴重的隱私外洩。詳情請見[這裡](http://www.leviathansecurity.com/blog/the-double-edged-sword-of-hsts-persistence-and-privacy)。

Cookie 可以從子網域被操縱，因此省略 `includeSubDomains` 選項，會讓許多與 cookie 相關的攻擊有機可乘；若有此選項，HSTS 會要求子網域必須有有效憑證，從而防止這些攻擊。確保所有 cookie 都設定 `secure` 旗標，也能防止其中一部分（但非全部）相同的攻擊。

## 瀏覽器支援

截至 2019 年 9 月，[所有現代瀏覽器](https://caniuse.com/#feat=stricttransportsecurity)都支援 HSTS，唯一值得注意的例外是 Opera Mini。

有關 TLS 設定，請參閱 [Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。

## 參考資料

- [Chromium Projects/HSTS](https://www.chromium.org/hsts/)
- [RFC 6797: HTTP Strict Transport Security](https://www.rfc-editor.org/info/rfc6797/)
