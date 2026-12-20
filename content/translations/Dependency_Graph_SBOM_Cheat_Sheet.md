# 相依關係圖與 SBOM 最佳實務 Cheat Sheet

## 簡介

軟體物料清單（software bill of materials，SBOM）列出軟體元件的清單；相依關係圖（dependency graph）則記錄這些元件之間的關係。兩者搭配使用，可以在各個發行版本與部署環境中找出有漏洞的元件。[CycloneDX SBOM 指南](https://cyclonedx.org/guides/OWASP_CycloneDX-Authoritative-Guide-to-SBOM-en.pdf)說明了這些能力。

## 擷取元件與關係

使用標準的機器可讀格式，例如 CycloneDX。需擷取：

- 元件名稱、版本、供應商、套件識別碼，以及（若有的話）雜湊值。
- 直接與傳遞性（transitive）的相依關係：直接使用的元件，以及由其他元件帶入的元件。
- 所描述的產品、SBOM 作者、產生時間，以及產生器的身分與版本。

對於不完整或未知的涵蓋範圍，應明確記錄。SBOM 中沒有某個元件，並不代表該元件不存在於軟體中。[CycloneDX 指南](https://cyclonedx.org/guides/OWASP_CycloneDX-Authoritative-Guide-to-SBOM-en.pdf)涵蓋了中繼資料與完整性聲明。

## 為每個發行版本產生

在相依關係解析完成後自動產生 SBOM，然後將清單與最終的套件或容器映像檔進行比對。適用時，應包含隨附的函式庫與作業系統套件；僅依賴資訊清單（manifest）可能會錯誤呈現實際出貨的內容。記錄產生範圍與已知的缺漏。[CycloneDX 產生指引](https://cyclonedx.org/guides/OWASP_CycloneDX-Authoritative-Guide-to-SBOM-en.pdf)建議將建置產物與 SBOM 比對，並修正差異。

在發布或匯入之前，依其格式的綱要（schema）驗證文件，並另外檢查上述中繼資料與關係。通過這些檢查並不代表清單是完整的。

每個發行版本的清單應分開保存。關於管線（pipeline）強化，請參考 [CI/CD Security Cheat Sheet](CI_CD_Security_Cheat_Sheet.md)。

## 綁定並驗證發行證據

透過簽署的證明（attestation）——也就是辨識產物及其 SBOM 的簽署聲明——將 SBOM 綁定到最終產物的密碼學摘要值。分別簽署產物與 SBOM，並不能證明兩者之間的關係。SBOM 證明描述的是清單；建置來源證明（build provenance）則另外記錄產物是如何產生的。

以 [SLSA 的來源證明驗證檢查](https://slsa.dev/spec/v1.2/verifying-artifacts)作為範本，在安裝或部署之前驗證發行證據：驗證簽章、允許的簽署者身分、產物摘要值，以及預期的證明類型。對於建置來源證明，還要檢查預期的建置者身分、來源儲存庫、建置類型與參數。當你的信任政策要求時，應拒絕缺少、無效或非預期的證據。

有效的簽章可以驗證聲明的真實性並保護其完整性，但並不能證明 SBOM 是準確或完整的、軟體是安全的，或受信任的建置者沒有遭到入侵。

即使將清單匯入其他系統，也應將原始 SBOM 與簽署的證據連同各發行版本一併保存。限制寫入權限，並限制敏感中繼資料的分享。[CISA 的 SBOM 使用指引](https://www.cisa.gov/sites/default/files/2024-08/SECURING_THE_SOFTWARE_SUPPLY_CHAIN_RECOMMENDED_PRACTICES_FOR_SOFTWARE_BILL_OF_MATERIALS_CONSUMPTION-508.pdf)涵蓋了驗證與保留原始文件。更廣泛的控制措施請見 [Software Supply Chain Security Cheat Sheet](Software_Supply_Chain_Security_Cheat_Sheet.md)。

## 運用清單進行漏洞應變

將各發行版本的 SBOM 對應到已部署的系統，並在新的安全公告出現時重新評估元件。依可利用性、暴露程度與影響，為直接與傳遞性相依關係排定優先順序；僅憑相依深度無法決定風險。利用相依關係圖找出是哪個上層相依套件帶入了受影響的元件。

漏洞可利用性交換（Vulnerability Exploitability eXchange，VEX）文件會說明某個漏洞是否影響特定產品。在接受「不受影響」的聲明之前，應驗證簽發者、確認文件完整性，並針對確切的產品版本與部署條件評估其理由。[CISA 的使用指引](https://www.cisa.gov/sites/default/files/2024-08/SECURING_THE_SOFTWARE_SUPPLY_CHAIN_RECOMMENDED_PRACTICES_FOR_SOFTWARE_BILL_OF_MATERIALS_CONSUMPTION-508.pdf)建議檢查 VEX 的真實性，並隨時間重新評估風險。

使用 [Vulnerable Dependency Management Cheat Sheet](Vulnerable_Dependency_Management_Cheat_Sheet.md) 來選擇並驗證修補方式。重新建置後，將新的 SBOM 與前一個發行版本比較，並更新部署對應關係。清單更新本身並不能證明漏洞已修復，或緩解措施已生效。

## 參考資料

- [OWASP CycloneDX: Authoritative Guide to SBOM](https://cyclonedx.org/guides/OWASP_CycloneDX-Authoritative-Guide-to-SBOM-en.pdf)
- [CISA: Recommended Practices for Software Bill of Materials Consumption](https://www.cisa.gov/sites/default/files/2024-08/SECURING_THE_SOFTWARE_SUPPLY_CHAIN_RECOMMENDED_PRACTICES_FOR_SOFTWARE_BILL_OF_MATERIALS_CONSUMPTION-508.pdf)
