---
title_zh: JSON Web Token（JWT）安全
category: authn
level: 進階
summary: JWT 的結構、簽章選擇、常見攻擊（alg 混淆、audience 混淆）與撤銷、加密的注意事項。
---

## 一句話重點

驗 JWT 要鎖定演算法、金鑰來源、iss、aud 與 typ，別只看簽章。

## 白話解釋

JSON Web Token（JWT）像一張「加蓋防偽章的識別證」：上面寫著你是誰、有什麼角色（稱為 claims），發證單位（issuer）蓋上簽章，收件的服務（audience）檢查章是真的就相信內容。它常用在 OpenID Connect 的 ID token、OAuth 2 的 access token 等地方。

問題在於，檢查識別證的人如果不夠嚴謹，就會被騙。例如：證件上自己寫「我不需要簽章」、或讓持證人自己指定用哪把鑰匙驗章、或沒檢查「這張證是發給誰用的」，攻擊者就能偽造管理員身分，或把發給 A 服務的證拿去闖 B 服務。

此外，簽過章的 JWT 只保證「沒被改過」，內容其實任何人都讀得到（只是 base64url 編碼，不是加密）。原文也提醒：用 JWT 做「無狀態登入」雖常見，卻不被推薦，因為要登出或撤銷就得維護黑名單，反而失去無狀態的好處。

## 核心觀念

- **先想要不要用 JWT**：若當作登入 Session，需要撤銷機制；一般 Session 系統可能更合適。
- **簽章結構**：標頭.內容（claims）.簽章，簽章同時保護標頭與內容。
- **公開金鑰簽章 vs MAC**：公開金鑰方式驗證端不需保管祕密，換鑰較容易；MAC 每組（發行者、接收者）要用不同祕密，且祕密不能是密碼、要用安全亂數產生，長度至少等同雜湊輸出（HS256 為 256 位元）。RSA 金鑰至少 2048 位元。
- **演算法**：原文建議淘汰 ES256，傳統簽章在 2030 年後依 NIST 將被棄用；可用 ML-DSA 等後量子演算法，但要確認所有驗證端都支援。
- **拒絕 alg: none**：解析器不可接受未簽章的 JWT。
- **防金鑰型別混淆**：驗證時寫死接受的演算法，不要混用公開金鑰與 MAC 演算法，避免攻擊者把公開金鑰當 MAC 祕密。
- **不信任標頭中的金鑰**：jwk、jku、x5u、x5c 等由攻擊者控制；應使用事先設定好的信任金鑰或發行者公布的 jwks_uri，kid 使用前要驗證。
- **驗證 iss、aud、typ**：iss 要和信任清單完全比對，金鑰要從該發行者的金鑰集取得；aud 要含自己的識別；typ（如 at+jwt）用來區分 token 種類。
- **撤銷與重放**：可用 Token Status List；若用黑名單，鍵值用 jti 加 iss，不要用整個 token 或其雜湊（有延展性繞過風險）；也可用短效期、nonce、DPoP 等。
- **簽章不等於保密**：敏感資料別放進 JWT；需要時用 JWE，並採「先簽章再加密」的巢狀 JWT，不要壓縮內容。

## 實際例子

情境：公司有付款 API 與一般 API，由同一個身分服務發 JWT。攻擊者拿一般 API 的 token 去打付款 API，若付款 API 只驗簽章與到期時間，就會被放行。

```python
# ❌ 不安全：沒指定演算法、沒檢查 aud / iss
decoded = jwt.decode(token, key, algorithms=jwt.algorithms.get_default_algorithms())
```

```python
# ✅ 安全：鎖定演算法並要求 iss、aud
decoded = jwt.decode(
    token, signing_key,
    algorithms=["ES384"],
    issuer="https://auth.example.com/",
    audience="https://api.example.com/v1/payments",
    options={"require": ["exp", "iss", "aud"]},
)
```

## 自我檢查清單

- [ ] 驗證時是否寫死允許的演算法，且拒絕 alg: none？
- [ ] 公開金鑰與 MAC 演算法是否沒有混用？
- [ ] 驗證金鑰是否來自事先信任的設定，而非 token 標頭？
- [ ] 是否檢查 exp、nbf、iss、aud，且缺少時拒絕？
- [ ] 不同用途的 token 是否以 typ、金鑰或 aud 區隔？
- [ ] MAC 祕密是否為安全亂數、足夠長、不重複使用？
- [ ] 敏感資料是否未放入簽章 JWT 的內容？
- [ ] 撤銷機制是否使用 jti 加 iss，而非 token 雜湊？
- [ ] token 效期是否夠短？

## 常見誤解

- **誤解**：JWT 有簽章，所以內容是保密的。
  **事實**：簽章只保證完整性，內容只是編碼，任何拿到的人都能讀。
- **誤解**：簽章驗證通過就可以放行。
  **事實**：還要驗證 iss、aud、效期與 token 類型，否則可被替換攻擊。
- **誤解**：JWT 是最好的登入 Session 方案。
  **事實**：原文指出這種用法不被看好，因為撤銷需要狀態。

## 延伸閱讀

- [Session 管理](Session_Management_Cheat_Sheet.md)
- [OAuth 2](OAuth2_Cheat_Sheet.md)
- [伺服器端請求偽造防範](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)
- [密碼學儲存](Cryptographic_Storage_Cheat_Sheet.md)
- [金鑰管理](Key_Management_Cheat_Sheet.md)
