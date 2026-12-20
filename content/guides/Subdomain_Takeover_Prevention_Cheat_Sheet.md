---
title_zh: 子網域接管防禦
category: ops
level: 中級
summary: 避免 DNS 紀錄指向已刪除的雲端資源，被攻擊者搶先註冊並接管你的子網域。
---

## 一句話重點

先改 DNS，再刪資源；DNS 紀錄不該比它指向的服務活得更久。

## 白話解釋

想像你的店面門口貼了一張「分店地址」的指示牌，指向某棟大樓的 3 樓。後來分店關了、租約到期，你卻沒撕掉指示牌。壞人租下那間空房，客人照指示牌走過去，看到的是壞人佈置的店面。

子網域接管（Subdomain Takeover）就是這樣：DNS 紀錄（通常是 CNAME）還指著已被刪除的雲端資源，攻擊者去同一個服務註冊同名資源，就能在你的子網域上放任何內容。

原文強調這主要是「營運流程」問題：團隊建立服務時會加 DNS，卻很少在下架時清理。後果不只是網頁被改：可竊取設在父網域的 Cookie、繞過信任萬用子網域的 CSP、在受信任網域上做釣魚、接管把該子網域列入白名單的 OAuth/SSO、取得該子網域的合法 TLS 憑證，以及（若有 MX 紀錄）收到寄往該子網域的信，進而重設密碼。

## 核心觀念

- **先 DNS 後資源**：正確順序是：先轉址或顯示維護頁面，再更新或移除 DNS，等待 DNS 傳播（至少一個 TTL），最後才刪除雲端資源。順序反了就會留下接管空窗。
- **高風險紀錄類型**：CNAME 最常見；指向已釋放 IP 的 A 紀錄；委派給第三方 DNS 的 NS 紀錄尤其危險；指向已停用郵件服務的 MX 紀錄。
- **維護 DNS 清冊**：記錄每筆紀錄指向什麼資源、誰負責、屬於哪個專案、何時建立與預計何時下架，並在每次基礎設施變更時更新。用 Terraform 等基礎設施即程式碼也有幫助。
- **自動偵測懸空紀錄**：每日或每週掃描，納入 CI/CD 的下架流程；可用 dnsReaper、nuclei、can-i-take-over-xyz 等工具；也可比對服務特徵，例如 S3 的 `NoSuchBucket`、GitHub Pages 的「There isn't a GitHub Pages site here.」。
- **有網域驗證就用**：如 Azure 的 TXT 驗證、GitHub Pages 網域驗證；沒有驗證機制時，及時移除 DNS 是唯一可靠的保護。
- **限制萬用字元 DNS**：避免 `*.example.com`；若必須，範圍縮小並搭配主機名稱白名單與憑證透明度（Certificate Transparency）監控。
- **縮小爆炸範圍**：Cookie 不要設在父網域，改用 `__Host-` 前綴；CSP、CORS、OAuth 轉址都用明確清單與完全比對，不用 `*.example.com`。
- **建立下架檢查表與事件應變**：發現被接管，要立刻移除 DNS、撤銷期間發出的憑證、評估影響並通知、找出流程缺口，並掃描所有其他區域。

## 實際例子

情境：`blog.example.com` 以 CNAME 指向 `example-blog.herokuapp.com`。

- ❌ 團隊先刪掉 Heroku 應用，卻忘了 DNS。攻擊者建立同名 Heroku 應用，就控制了 `blog.example.com`。
- ✅ 下架時先把 DNS 指向維護頁面或轉址，移除 DNS 並等待傳播，確認不再解析到舊資源，最後才刪應用；並以掃描工具確認該子網域不可被認領。

## 自我檢查清單

- [ ] 有一份 DNS 紀錄與資源擁有者的清冊
- [ ] 下架流程是「先 DNS、等 TTL、後刪資源」
- [ ] 定期自動掃描懸空的 CNAME、A、NS、MX 紀錄
- [ ] 能使用網域驗證的雲端服務都已啟用並保留驗證 TXT 紀錄
- [ ] 沒有不必要的萬用字元 DNS 紀錄
- [ ] Cookie 不設在父網域，CSP／CORS／OAuth 不使用萬用子網域
- [ ] 有監控憑證透明度日誌，留意不明憑證
- [ ] 下架檢查表包含移除 OAuth 轉址、CSP、CORS 中的舊子網域

## 常見誤解

- **誤解**：刪掉雲端資源就算清乾淨了。
  **事實**：DNS 紀錄會繼續存在，反而製造接管機會。
- **誤解**：子網域被接管，最多就是網頁被改。
  **事實**：還可能竊取父網域 Cookie、繞過 CSP、接管 OAuth、取得憑證與收信。
- **誤解**：某些雲端商刪除後暫時不能重新註冊，所以安全。
  **事實**：原文提醒像 GCS 的暫時保留不是文件化的安全保證，不能依賴。

## 延伸閱讀

- [Cookie 竊取緩解](Cookie_Theft_Mitigation_Cheat_Sheet.md)
- [內容安全政策（CSP）](Content_Security_Policy_Cheat_Sheet.md)
- [CORS 安全](CORS_Security_Cheat_Sheet.md)
- [OAuth 2.0](OAuth2_Cheat_Sheet.md)
- [基礎設施即程式碼安全](Infrastructure_as_Code_Security_Cheat_Sheet.md)
