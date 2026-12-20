---
title_zh: SAML 安全
category: authn
level: 進階
summary: 實作 SAML 單一登入時，如何驗證簽章、斷言內容、憑證與金鑰保護。
---

## 一句話重點

SAML 的每一個簽章與欄位都要驗證，並好好保護 IdP 的簽章金鑰。

## 白話解釋

SAML 是企業常見的單一登入（SSO）標準。你可以把它想成「公司門禁系統」：員工在身分提供者（IdP，像是發證櫃台）驗證身分後，領到一張蓋了章的通行證（斷言 Assertion），再拿給各個服務提供者（SP，像是各部門的門口）。SP 看到章是真的、內容也符合，就放行。

麻煩在於，這張通行證是 XML 格式，檢查步驟極多。只要少驗一個欄位，攻擊者就可能偽造、重放，或把通行證「掉包」。原文舉了 Google SSO 的真實案例：回應中缺少必要欄位，惡意的 SP 就能用來冒充使用者登入其他服務。另一類是 XML 簽章包裝（XML Signature Wrapping）攻擊，攻擊者把真正的簽章保留，卻偷偷換上另一份斷言。

原文也強調，SAML 協定本身很少是攻擊首選，真正被盯上的是簽發與消費斷言的端點，以及簽章金鑰的保管。

## 核心觀念

- **傳輸層與訊息保護**：用 TLS 保護傳輸（至少 1.2，建議 1.3）；訊息要有數位簽章；敏感屬性可用 XMLEnc 加密。
- **驗證協定的必要欄位**：`AuthnRequest` 要有 `ID` 與 SP 識別，回應必須帶回 `InResponseTo`；回應要包含 ID、SP、IdP 與已簽章的斷言。
- **簽章驗證**：先用本機可信任的 schema 做結構驗證，不自動下載第三方 schema；用事先取得並存在本機的 IdP 金鑰驗證，忽略文件內的 `KeyInfo`。
- **防範簽章包裝攻擊**：不要在未驗證前用 `getElementsByTagName` 選取安全相關元素；使用絕對 XPath；確認 `<ds:Reference URI>` 指向的內容，確實就是用於驗證身分的那份斷言。
- **完整驗證處理規則**：依 SAML Core 與 Profiles 逐項驗證 AuthnRequest 與 Response。
- **SP 必驗欄位**：`Destination` 必須與 ACS URL 完全相同；`Audience` 要等於 SP 的 EntityID；`NotBefore`／`NotOnOrAfter`、`Recipient`、`InResponseTo` 都要檢查。
- **額外對策**：回應有效時間短、使用 `OneTimeUse`、必要時對各夥伴使用獨立端點與 IP 過濾；快取 SAML 訊息可能導致被盜用或重放。
- **IdP 發起的 SSO 較不安全**：缺少登入 CSRF 保護；若一定要開，`RelayState` 若是網址，必須用允許清單驗證，並做重放偵測。
- **憑證與金鑰**：簽章憑證建議用途限定（KU 只留 `digitalSignature`、可考慮 EKU `id-kp-documentSigning`）；SHA-1 不可用，SHA-256 起跳；淘汰 P-256；RSA 至少 2048 位元；規劃輪替與緊急聯絡。
- **憑證階層**：自簽憑證搭配安全交換方式最合適，因為公開 CA 的憑證壽命越來越短、輪替負擔高；若信任私有 CA，只能限於 IdP 簽章驗證用途。
- **中繼資料網址**：以 TLS 提供 metadata 是理想做法；避免用電子郵件傳憑證。
- **簽章金鑰保護**：金鑰是攻擊者首要目標，建議用 HSM（硬體安全模組）。
- **輸入驗證與密碼學**：仍需做輸入驗證，並淘汰不安全的 XMLEnc 演算法。

## 實際例子

情境：SP 收到一份簽章正確的 SAML 回應，登入了使用者。攻擊者從自己合法登入中取得一份有效回應，在 XML 中塞入另一個宣稱自己是管理員的斷言，同時保留原本簽章區塊。如果 SP 用 `getElementsByTagName("Assertion")` 取第一個元素，卻用另一個位置的簽章去驗證，就會被騙。

```text
❌ 不安全：用 getElementsByTagName 取斷言，且信任文件內的 KeyInfo 當驗證金鑰
✅ 安全：  只用事先從 IdP 取得並存在本機的金鑰；
          確認簽章 Reference 指向「實際用來認證的那份斷言」；
          檢查 Destination、Audience、InResponseTo、有效時間
```

## 自我檢查清單

- [ ] 所有 SAML 流量是否都走 TLS，且訊息有簽章？
- [ ] 簽章驗證是否使用本機受信任的 IdP 金鑰，忽略文件內的 `KeyInfo`？
- [ ] 是否先做 schema 驗證，且 schema 為本機版本？
- [ ] 是否確認簽章 `Reference` 涵蓋實際用來登入的那份斷言？
- [ ] `Destination`、`Audience`、`Recipient`、`InResponseTo`、有效時間是否都被驗證？
- [ ] 是否拒絕 SHA-1 演算法與已退役的金鑰（含 P-256）？
- [ ] 是否停用或加強 IdP 發起的 SSO，且 `RelayState` 使用允許清單？
- [ ] 回應有效期是否短、是否使用 `OneTimeUse`、是否有重放偵測？
- [ ] 簽章私鑰是否以 HSM 保護，並有輪替與事件通知計畫？
- [ ] 是否使用 metadata URL（TLS）而非用 email 交換憑證？

## 常見誤解

- **誤解**：只要簽章驗證通過，這份 SAML 回應就可信。
  **事實**：簽章正確不代表使用的斷言就是被簽章保護的那一份，還要防包裝攻擊，並驗證 Destination、Audience 等欄位。
- **誤解**：自簽憑證比較不安全，應該改用公開 CA。
  **事實**：原文認為在 SAML 明確信任的模式下，自簽憑證搭配安全的交換方式反而最理想，因為公開 CA 憑證壽命縮短會造成永無止境的輪替。
- **誤解**：憑證撤銷檢查可以取代協調輪替。
  **事實**：許多 SAML 產品不支援撤銷檢查，只撤銷而不協調更換，會造成服務中斷。

## 延伸閱讀

- [XML 安全](XML_Security_Cheat_Sheet.md)
- [XXE 防禦](XML_External_Entity_Prevention_Cheat_Sheet.md)
- [傳輸層安全（TLS）](Transport_Layer_Security_Cheat_Sheet.md)
- [金鑰管理](Key_Management_Cheat_Sheet.md)
- [憑證／公開金鑰釘選](Pinning_Cheat_Sheet.md)
- [後量子密碼學](Post_Quantum_Cryptography_Cheat_Sheet.md)
- [跨站請求偽造防禦（CSRF）](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
