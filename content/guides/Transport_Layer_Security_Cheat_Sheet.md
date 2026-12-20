---
title_zh: 傳輸層安全（TLS）
category: crypto
level: 中級
summary: 伺服器端如何設定 TLS 的協定、加密套件、憑證與應用層設定，讓 HTTPS 真正安全。
---

## 一句話重點

只用 TLS 1.3（必要時 1.2）、強加密、好管理的憑證，並全站啟用 HTTPS。

## 白話解釋

TLS 就像網路上的防彈運鈔車：它讓資料在傳輸途中不能被偷看（機密性）、不能被竄改或重放（完整性），也讓瀏覽器確認自己連到的是真的伺服器（驗證）。HTTPS 就是 HTTP 加上 TLS。

「SSL」是舊名稱；SSL 2 與 3 有嚴重的密碼學弱點，不能再用。TLS 1.0、1.1 也已由 RFC 8996 正式棄用。現在大家口中的「SSL」通常指的是 TLS。

這份文件分三塊：伺服器設定（協定、加密套件、金鑰交換群組）、憑證（金鑰強度、網域名稱、萬用字元憑證、CA、壽命）、應用層做法（全站 TLS、Secure Cookie、禁止快取敏感資料、HSTS、mTLS）。

## 核心觀念

- **協定**：預設 TLS 1.3，可為了相容性支援 TLS 1.2；TLS 1.0 與 1.1 必須停用。必須支援過時用戶端時，應隔離在不含敏感資料的獨立端點，並啟用 `TLS_FALLBACK_SCSV`，不要降低主要端點的標準。
- **加密套件**：TLS 1.3 用 AEAD 套件（AES-GCM 或 ChaCha20-Poly1305）；TLS 1.2 優先選 ECDHE 加 AEAD，避免 CBC。至少要停用 Null、匿名、EXPORT，以及沒有前向保密的 RSA 金鑰傳輸與靜態 DH 套件。可用 Mozilla 的設定產生器。
- **金鑰交換群組**：原文建議優先提供 `X25519MLKEM768`（混合後量子），可允許 `secp384r1` 作為傳統備援；需要後量子機密性時，只允許混合群組並驗證傳統用戶端會失敗。
- **停用壓縮**：避免 CRIME 攻擊；TLS 1.3 本身已不支援。
- **TLS 1.3 早期資料（0-RTT）**：沒有重放保護，除非需要降延遲，否則維持停用；確保安全方法（如 GET）沒有副作用，不安全的請求回 `425 Too Early`，並仍需應用層的冪等控制。
- **密碼函式庫與測試**：函式庫保持更新（如 Heartbleed 的教訓）；用 SSL Labs、testssl.sh 等工具測試設定。
- **憑證**：用 ECDSA P-384 或至少 2048 位元的 RSA；SHA-256 雜湊；網域名稱放在 SAN；不放 IP 與內部名稱；萬用字元憑證只在真的需要時使用，不跨不同信任等級系統共用；用 CAA 紀錄限制可簽發的 CA。
- **憑證壽命會縮短**：原文列出 CA/Browser Forum 的時程（2026-03-15 起 200 天、2027-03-15 起 100 天、2029-03-15 起 47 天），所以要用 ACME 自動化簽發與更新、到期告警，且服務能自動載入新憑證。
- **DV、OV、EV 在安全上實質相同**：瀏覽器已不再特別顯示 EV。
- **應用層**：全站使用 TLS，不混用 HTTP 內容；Cookie 加 `Secure` 與 `__Secure-` 前綴；敏感回應加 `Cache-Control: no-store`；啟用 HSTS。
- **mTLS 與憑證釘選**：mTLS 同時驗證用戶端，適合高價值 API 與內部使用；公開網站的 HPKP 已被棄用，釘選主要用於行動 App 與伺服器間通訊。

## 實際例子

情境：公司網站需要設定 Nginx 的 TLS。

```text
# ❌ 不安全：仍啟用舊協定與弱套件
ssl_protocols SSLv3 TLSv1 TLSv1.1 TLSv1.2;
ssl_ciphers   ALL;

# ✅ 較安全（概念示意）：只開 TLS 1.2/1.3 與強套件，並由 Mozilla 產生器取得完整設定
ssl_protocols TLSv1.2 TLSv1.3;
```

之後用 SSL Labs 或 testssl.sh 測試，確認舊協定已無法連線，並設定憑證自動續期與到期告警。

## 自我檢查清單

- [ ] 已停用 SSL 2/3 與 TLS 1.0/1.1，預設 TLS 1.3
- [ ] 已停用 Null、匿名、EXPORT、RSA 金鑰傳輸與靜態 DH 套件
- [ ] 已停用 TLS 壓縮，除非必要否則停用 0-RTT
- [ ] 憑證金鑰夠強（ECDSA P-384 或 RSA 2048 以上），私鑰有權限保護
- [ ] 憑證網域名稱正確，萬用字元憑證有評估過
- [ ] 設有 CAA 紀錄，且憑證簽發與更新已自動化並有到期告警
- [ ] 全站 HTTPS、沒有混合內容、Cookie 設定 `Secure`
- [ ] 敏感回應設定 `Cache-Control: no-store`，並啟用 HSTS
- [ ] 密碼函式庫已更新並用掃描工具測試過設定

## 常見誤解

- **誤解**：只有登入頁需要 HTTPS。
  **事實**：全站都該使用 TLS，否則其他頁面可能洩漏 Session 或被注入惡意程式。
- **誤解**：EV 憑證比較安全。
  **事實**：瀏覽器與 TLS 堆疊不區分 DV、OV、EV，實質安全性相同。
- **誤解**：有 TLS 就不用管瀏覽器快取。
  **事實**：TLS 只保護傳輸途中，資料到了用戶端仍可能被快取，需加 `no-store`。

## 延伸閱讀

- [HSTS](HTTP_Strict_Transport_Security_Cheat_Sheet.md)
- [憑證與公鑰釘選](Pinning_Cheat_Sheet.md)
- [金鑰管理](Key_Management_Cheat_Sheet.md)
- [後量子密碼學](Post_Quantum_Cryptography_Cheat_Sheet.md)
- [工作階段管理](Session_Management_Cheat_Sheet.md)
