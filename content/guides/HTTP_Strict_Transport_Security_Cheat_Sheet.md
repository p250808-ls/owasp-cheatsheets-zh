---
title_zh: HTTP 嚴格傳輸安全（HSTS）
category: crypto
level: 入門
summary: 用一個回應標頭要求瀏覽器永遠只用 HTTPS 連到你的網站。
---

## 一句話重點

設定 HSTS 標頭，讓瀏覽器自動改用 HTTPS 並拒絕壞憑證。

## 白話解釋

就算你的網站已經有 HTTPS，使用者仍可能手動輸入 `http://example.com`，或點到舊的 HTTP 連結。第一次連線若走 HTTP，中間人就有機會攔截，甚至把使用者導到假網站。

HSTS（HTTP Strict Transport Security）像是在瀏覽器裡留下一張便條：「從現在起，連到這個網站一律用 HTTPS，不要再問。」瀏覽器收到這個標頭後，在指定期間內，即使使用者輸入 `http://`，也會自動改成 `https://` 才送出。

它還有另一個好處：遇到憑證不合法時，瀏覽器不再提供「仍要繼續」的點擊選項，避免使用者被騙著略過警告。

## 核心觀念

- **解決什麼問題**：使用者手動輸入或書籤使用 HTTP、應用程式不小心含有 HTTP 連結、中間人以無效憑證攔截。
- **`max-age`**：瀏覽器記住政策的秒數，原文範例用兩年（63072000 秒）。
- **`includeSubDomains`**：把政策擴及所有子網域。若不加，子網域的 Cookie 可被操弄，會讓許多與 Cookie 相關的攻擊有機可乘。
- **先短後長**：初次上線可先用很短的 `max-age`（如 86400）測試，避免設錯而讓使用者無法連線。
- **`preload`**：表示同意加入瀏覽器內建的預載清單，但具有永久性後果，若日後要改回 HTTP 將很困難，加入前要詳讀移除規則。
- **隱私考量**：網站擁有者可能利用 HSTS 在不靠 Cookie 的情況下辨識使用者，造成隱私洩漏。
- **搭配 Cookie 的 `Secure` 旗標**：可以防止部分（但不是全部）相同攻擊。
- **TLS 設定另外處理**：HSTS 並不取代正確的 TLS 設定。

## 實際例子

三種常見的設定，由保守到完整：

```http
# 只對本主機，兩年
Strict-Transport-Security: max-age=63072000

# 所有現在與未來的子網域都支援 HTTPS
Strict-Transport-Security: max-age=63072000; includeSubDomains

# 初次上線測試，先用短時間
Strict-Transport-Security: max-age=86400; includeSubDomains
```

情境：使用者在咖啡廳 Wi-Fi 輸入 `http://example.com`。沒有 HSTS 時，這個第一次請求是明文的，攻擊者可以攔截並導向假網站；有了 HSTS 之後，瀏覽器已經記住規則，會直接改用 HTTPS 發出請求，攻擊者就沒有機會。

## 自我檢查清單

- [ ] 整個網站是否確定都能以 HTTPS 提供服務？
- [ ] 是否先用短的 `max-age` 測試，再逐步拉長？
- [ ] 是否確認所有子網域都支援 HTTPS 後才加 `includeSubDomains`？
- [ ] 是否在加 `preload` 前讀過移除規則並確定不會回頭？
- [ ] 憑證到期與續期是否有監控，避免憑證過期造成使用者無法連線？
- [ ] 所有 Cookie 是否已設 `Secure` 旗標？
- [ ] 是否同時有正確的 TLS 設定？

## 常見誤解

- **誤解**：設了 HSTS，第一次連線就一定安全。
  **事實**：瀏覽器必須先收過標頭（或網站在預載清單）才會生效，所以預載才能補足第一次連線的缺口。
- **誤解**：加上 `preload` 很安全，隨時可以取消。
  **事實**：原文警告它可能有永久性後果，若要改回 HTTP 可能讓使用者無法存取網站及其子網域。
- **誤解**：HSTS 只是技術細節，與隱私無關。
  **事實**：原文提到網站可能用它來識別使用者，造成隱私外洩。

## 延伸閱讀

- [傳輸層安全（TLS）](Transport_Layer_Security_Cheat_Sheet.md)
- [HTTP 安全回應標頭](HTTP_Headers_Cheat_Sheet.md)
- [Django 安全](Django_Security_Cheat_Sheet.md)
- [工作階段管理](Session_Management_Cheat_Sheet.md)
