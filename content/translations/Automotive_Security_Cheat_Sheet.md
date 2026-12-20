# 汽車安全 Cheat Sheet

## 簡介

本 Cheat Sheet 協助開發者保護車輛的電子控制單元（ECU）、連網服務與配套 App。請先建立[威脅模型](Threat_Modeling_Cheat_Sheet.md)：盤點對外連線、診斷存取、敏感資料，以及通往安全關鍵功能的路徑。安全機制失效時的安全行為，應與車輛的安全工程師事先約定；自動關閉行駛中的車輛可能帶來危險。[美國國家公路交通安全管理局（NHTSA）指引](https://www.nhtsa.gov/sites/nhtsa.gov/files/2022-09/cybersecurity-best-practices-safety-modern-vehicles-2022-tag.pdf)提供了更完整的開發框架。

## 保護通訊與輸入

- **區隔信任區域。** 將資訊娛樂系統、無線連線與診斷介面，與安全關鍵控制隔離。閘道只允許必要的訊息流通過。分段可以限縮入侵的影響範圍，但無法驗證同一區段內的訊息。
- **驗證車輛訊息。** 傳統的控制器區域網路（CAN）不會驗證傳送者。請使用平台支援的保護機制，例如 [AUTOSAR 安全車載通訊（SecOC）](https://www.autosar.org/fileadmin/standards/R25-11/CP/AUTOSAR_CP_SWS_SecureOnboardCommunication.pdf)，並搭配新鮮度檢查以拒絕重放。SecOC 驗證的是已設定的訊息資料；它不會加密流量，也無法防止匯流排被灌爆。遭入侵的傳送者仍能產生通過驗證的訊息。
- **保護對外連線。** 車輛對後端與 App 的連線，請使用有憑證驗證的[傳輸層安全性（TLS）](Transport_Layer_Security_Cheat_Sheet.md)。要對每輛車個別驗證；僅有加密連線並不代表該指令已獲授權。
- **先驗證再行動。** 即使是已通過驗證的輸入，也要檢查訊息長度、型別、範圍，以及該動作在目前車輛狀態下是否被允許。請參閱[輸入驗證](Input_Validation_Cheat_Sheet.md)。驗證身分並不能證明感測器讀數在物理上是正確的。

## 驗證軟體與更新

- **執行前先驗證。** 使用具備受保護信任根的安全開機（secure boot）來驗證開機鏈，並包含復原韌體。[美國國家標準與技術研究院（NIST）指引第 4.3–4.4 節](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-193.pdf)涵蓋驗證與復原。安全開機無法防止受信任但有漏洞的軟體在執行期被利用。對新的 ECU，請選擇支援[後量子簽章](Post_Quantum_Cryptography_Cheat_Sheet.md)（例如 ML-DSA、SLH-DSA 或具狀態的 LMS/XMSS）的不可變開機驗證器與更新驗證器。若已部署的 ECU 依賴不可變的 P-256 開機金鑰，請規劃硬體汰換。
- **在 ECU 上驗證更新。** 對於無線（OTA）更新與維修廠更新，要驗證已簽章的中繼資料、映像檔雜湊、目標硬體、新鮮度與回滾策略。請遵循 [Uptane 的更新驗證要求](https://uptane.org/docs/2.1.0/standard/uptane-standard#543-installing-images-on-primary-or-secondary-ecus)；僅靠傳輸加密無法確立更新的真實性。
- **規劃安全復原。** 僅在約定的安全車輛條件下啟用更新。安裝中斷時，使用已驗證的軟體復原，且不得繞過回滾保護。簽章無法證明軟體沒有漏洞，因此也要保護[軟體供應鏈](Software_Supply_Chain_Security_Cheat_Sheet.md)。

## 限制存取與保護資料

- **對每個操作進行授權。** 在後端服務與車輛指令處理程式中，針對特定車輛與特定動作強制執行[授權](Authorization_Cheat_Sheet.md)。區分車主、車隊與維修服務的權限。所有權或租借存取結束時，撤銷先前使用者的存取權。
- **保護服務介面。** 停用量產版本中不必要的除錯存取；對必要的診斷功能進行驗證與限制，同時保留經授權的維修能力。實體接觸並不等於授權。請參閱 [NHTSA 第 7–8.4 節](https://www.nhtsa.gov/sites/nhtsa.gov/files/2022-09/cybersecurity-best-practices-safety-modern-vehicles-2022-tag.pdf#page=16)。
- **保護金鑰與儲存的資料。** 避免使用全車隊共用的存取機密。在可行時使用硬體支援的金鑰保護，並建立更新與撤銷程序。減少保留的位置與個人資料；[加密敏感儲存資料](Cryptographic_Storage_Cheat_Sheet.md)，且金鑰要與資料分開保護。加密可限制離線擷取，但獲授權解密資料的軟體仍可能洩漏資料。

## 測試與維護安全

請遵循 [NHTSA 的生命週期實務，第 4.2 節](https://www.nhtsa.gov/sites/nhtsa.gov/files/2022-09/cybersecurity-best-practices-safety-modern-vehicles-2022-tag.pdf#page=8)：

- 追蹤元件版本與已部署車輛的對應關係，使漏洞能得到有針對性的修復。與供應商約定修補程式的負責方與支援期限。
- 在隔離的測試台或模擬器上，測試被拒絕的指令、格式錯誤的輸入、重放處理，以及中斷的更新。在車輛部署前，同時驗證安全強制執行與安全失效行為。
- 記錄驗證失敗、特權操作與更新結果，且不含機密。指派負責檢視事件與回應通報的人員。
- 對無法修補的元件，限制可觸及的介面並規劃汰換。閘道過濾可降低暴露，但無法修復有漏洞的韌體。

## 參考資料

- [NHTSA：現代車輛安全的網路安全最佳實務](https://www.nhtsa.gov/sites/nhtsa.gov/files/2022-09/cybersecurity-best-practices-safety-modern-vehicles-2022-tag.pdf)
- [AUTOSAR R25-11：安全車載通訊規格](https://www.autosar.org/fileadmin/standards/R25-11/CP/AUTOSAR_CP_SWS_SecureOnboardCommunication.pdf)
- [Uptane 標準 2.1.0：更新驗證與安裝](https://uptane.org/docs/2.1.0/standard/uptane-standard#543-installing-images-on-primary-or-secondary-ecus)
