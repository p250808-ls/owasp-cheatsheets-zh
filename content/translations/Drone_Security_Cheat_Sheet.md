# 無人機安全 Cheat Sheet

## 簡介

由於無人機在軍事、營建與社區服務等產業被廣泛採用，無人機安全至關重要。隨著無人機群（swarm）的使用日益增加，即使是微小的安全疏失也可能造成重大風險。

本 cheat sheet 概述無人機系統中易受攻擊的端點，以及緩解安全威脅的策略。

---

## 無人機系統元件

典型的無人機架構由三個主要元件組成：

1. **無人機本體（Unmanned Aircraft，UmA）** – 實體的無人機本身，包括其感測器與機載系統。
2. **地面控制站（Ground Control Station，GCS）** – 用來控制與監控無人機運作的介面。
3. **通訊資料鏈路（Communication Data-Link，CDL）** – 無人機與 GCS 之間的網路連線。

![Drone](https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/assets/Drone_Security_Cheat_Sheet.png)

無人機與 GCS 之間的通訊容易遭到攔截與攻擊，後續章節也會說明這一點。同時要了解，連接在無人機上的週邊裝置也可能有弱點！為了說明這一點，我們在下方整理了一份**易受攻擊的端點**清單。

---

## 易受攻擊的端點與安全風險

### 1. 通訊安全

- **不安全的通訊鏈路** – 若未妥善加密，無人機與 GCS 之間傳輸的資料可能被攔截。對所有傳送的資料，請使用標準協定進行加密。

- **指令偽造與重放攻擊** – 要驗證指令訊息，並使用協定的新鮮度檢查來拒絕被重放的訊息。對於 MAVLink，請使用[訊息簽署與時間戳記驗證](https://mavlink.io/en/guide/message_signing.html#accept_signed_packets)；單靠加密並不提供這些控制。

- **Wi-Fi 弱點** – 薄弱的驗證或未受保護的通道可能允許未經授權的存取。這甚至可以透過簡單的[微控制器（如 ESP8266）](https://github.com/SpacehuhnTech/esp8266_deauther)做到！

    - 使用 **802.11w MFP（Management Frame Protection，管理訊框保護）** 來防止 Wi-Fi 解除驗證（deauthentication）攻擊。別擔心，如果你的 Wi-Fi 系統是最新的，現在這已經是預設協定了。

### 2. 驗證與存取控制

大多數無人機控制器使用兩組電腦：

1. 負責執行 PID 控制並處理馬達的主晶片

2. 另一顆 SoC（稱為**伴隨電腦**，companion computer），負責管理週邊裝置（如攝影機、LiDAR 等）並傳送遙測資料。

因此，維護它們的安全也變得非常重要。這種情況下可能的風險有：

- **伴隨電腦** – 若未安全設定，開放的連接埠（例如 SSH、FTP）可能被利用。

- **使用者錯誤與設定錯誤** – 錯誤設定的安全設定可能使無人機暴露於風險之中。

### 3. 資料保護

無人機經常處理敏感資訊（例如任務細節、感測器日誌或邊緣 AI 模型），且有很高的遺失或被俘獲風險。因此，保護機載資料很重要：

- **儲存加密** - 確保資料在靜止時是安全的，即使有人在無人機關機時取得實體存取權也一樣。範例：用於區塊層級加密的 [LUKS](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/8/html/security_hardening/encrypting-block-devices-using-luks_security-hardening)、用於使用者空間檔案系統的 [gocryptfs](https://nuetzlich.net/gocryptfs/)、用於檔案加密的 [age](https://github.com/FiloSottile/age)。
- **記憶體中的敏感資料** - 將高度敏感的資訊（例如加密金鑰、憑證、智慧財產）存放在 RAM 中，並在使用後清除。請在任務開始前，透過安全通道提供這些資料。

### 4. 實體安全

如果你的無人機曾被俘獲或遺失，你應確保無法從實體上竊取其中的資料。以下情況可能會發生這種事：

- **實體安全不足** – 未受保護的 USB 連接埠或外露的硬體，可能導致資料遭竊或被竄改。

- **不安全的供應鏈** – 供應商提供的遭入侵元件可能引入隱藏的漏洞。

- **報廢除役的風險** – 未妥善除役的無人機可能保留敏感資料，或被惡意改作他用。

### 5. 系統完整性

在保護韌體、軟體或設定免於未經授權的修改這方面，無人機與傳統的 IoT 裝置有許多共通之處。若缺乏這些保護，攻擊者可能注入惡意韌體或修改控制堆疊，取得持久且往往不易察覺的存取權，特別是當裝置在實體上可被他們接觸到時（例如存放期間）。

幸好，IoT 針對這類情況也有一些安全控制：

- **安全開機（Secure Boot）** – 安全開機確保無人機只會以受信任的軟體啟動：
    - 每一份韌體都以密碼學金鑰簽署。只有已簽署的軟體才被允許執行。
    - 第一階段的開機載入程式（bootloader）是不可變的（位於 ROM 或以 eFuse 鎖定的程式碼中）。它會驗證第二階段開機載入程式上的簽章。在新硬體上，請選擇支援[後量子簽章](Post_Quantum_Cryptography_Cheat_Sheet.md)（例如 ML-DSA、SLH-DSA 或有狀態的 LMS/XMSS）的第一階段驗證器與更新格式。對於不可變驗證器需要 P-256 的已部署裝置，要規劃硬體更換。
    - 每個元件都會驗證下一個元件（例如第二階段開機載入程式 -> 核心 -> 應用程式）。

- **度量開機（Measured Boot）** – 度量開機進一步擴充了安全開機，會記錄每個階段載入了哪些軟體。這讓遠端系統（如機隊管理員或地面站）能驗證無人機只執行受信任的程式碼。它也允許在本機授權某些動作，例如只有在裝置正常開機時才釋出解密金鑰。

- **韌體簽署** – 確保韌體與設定更新都以密碼學簽章簽署。實作回滾保護，防止攻擊者載入較舊且有漏洞的韌體版本。加密韌體套件也是個好主意，特別是當它們包含敏感的智慧財產時。

### 6. 感測器安全

當無人機依據與其他無人機或飛行載具的距離來實作控制邏輯時，操弄感測器資料可能造成災難性的後果！

攻擊者可以操弄無人機的感測器（GPS、攝影機、高度計）來餵入錯誤的資料。可以把它想成類似 [stuxnet](https://en.wikipedia.org/wiki/Stuxnet) 改變伊朗鈾離心機的轉速，同時卻仍回報轉速正常。

為了防止這種情況，目前有新的研究正在發展，利用**浮水印訊號（watermarked signals）**，並以其**熵（entropy）**來判斷感測器的數值是否正確。想了解更多此方法，請見[這裡](https://ieeexplore.ieee.org/abstract/document/9994719)。

### 7. 日誌與監控

- **日誌與監控不足** – 若沒有足夠的監控，安全入侵或營運異常可能不會被發現。

- **整合問題** – 有些攝影機需要設定網頁伺服器，若整合不佳，攝影機或遙測系統上的這些網頁伺服器可能暴露出可被用來蒐集敏感資訊的漏洞。

為了防止這種情況，請確保你的憑證夠強！

---

## 安全的通訊協定

以下是無人機系統用來通訊的一些協定。通訊可能發生在彼此之間（若為群體作業），或與地面站之間。我們說明了每個協定可能出什麼問題，並提供建議。

1. **MAVLink 2.0** – 一種廣泛用於無人機與地面控制站（GCS）之間通訊的協定。

   - 對於從不受信任的鏈路收到的指令，要求有效的 [MAVLink 2 訊息簽章](https://mavlink.io/en/guide/message_signing.html#accepting_unsigned_packets)。拒絕未簽署或簽章不正確的指令。保護共用的簽署金鑰，並[在重新啟動之間持久保存簽署時間戳記](https://mavlink.io/en/mavgen_c/message_signing_c.html#handling-timestamps)，使重放檢查持續有效。

   - [Heartbeat 訊息](https://mavlink.io/en/services/heartbeat.html)用來宣告某個元件的存在、類型與狀態。請將收到 heartbeat 視為存活訊號，而不是執行指令的授權。

   - **ArduPilot** 與 **PX4** 等工具支援 MAVLink 2.0 的安全增強功能。它們經過徹底測試，因此建議使用。

   - 使用**端對端加密**！透過 TLS 或 DTLS 皆可。

近期的 CVE 凸顯了未經驗證的 MAVLink 所帶來的風險。缺乏預設驗證並非理論上的問題，它已在兩大主流開源自動駕駛儀（autopilot）中造成了嚴重、可遠端觸及的漏洞：

- [CVE-2026-1579](https://www.cisa.gov/news-events/ics-advisories/icsa-26-090-02)（PX4，CVSS 9.8，CISA ICSA-26-090-02，CWE-306）：在停用 MAVLink 2 訊息簽署的情況下，未經驗證的一方可以送出 SERIAL_CONTROL 以取得互動式 shell 存取權。

- [CVE-2026-38971](https://www.cve.org/CVERecord?id=CVE-2026-38971)（ArduPilot ArduPlane ≤ 4.6.3，CVSS 9.1，CWE-125）：SERIAL_CONTROL 處理常式（GCS_serial_control.cpp）中的越界讀取，未經驗證的攻擊者可透過 MAVLink 觸及，導致飛控記憶體洩漏與阻斷服務。

- CVE-2026-32743 與相關的 PX4 問題（CWE-121）：日誌處理常式中可由 MAVLink 觸及的堆疊緩衝區溢位，造成阻斷服務。

- [CVE-2020-10283](https://www.cve.org/CVERecord?id=CVE-2020-10283)（MAVLink）：較早期的驗證降級問題，顯示這個弱點由來已久，並非新問題。

超越訊息簽署的縱深防禦。由於簽署在現場經常被停用，且任何軟體緩解措施都運行在攻擊者可能已入侵的同一信任網域內，請考慮以頻外（out-of-band）方式強制執行協定的完整性：

- 標頭驗證 — 使用系統 ID 允許清單與[封包序號](https://mavlink.io/en/guide/serialization.html#mavlink2_packet_format)來偵測非預期的傳送者與封包遺失。這些欄位無法驗證未簽署的訊息；它們不能取代簽章與時間戳記的驗證。

- 具型別的酬載驗證 — 拒絕非有限的參數值（PARAM_SET），並限制 FTP 路徑長度，以抵禦格式錯誤的值與緩衝區溢位這幾類問題。

- 硬體強制的執行點 — 在無法修改或信任自動駕駛儀韌體的情況下，可在伴隨電腦與飛行控制器之間放置一個串接式（bump-in-the-wire）驗證裝置，在獨立的硬體網域中套用上述檢查，不受可能已遭入侵之軟體堆疊的影響。

2. **CAN（Controller Area Network）匯流排** – 一種用於無人機內部系統元件之間（例如飛行控制器、ESC、GPS 模組）的通訊協定。

   - 大多數攻擊需要**實體存取**才能利用 CAN。它以差動訊號運作，透過接上這些訊號線可能達成硬體駭入。

   - 不要只依賴 DroneCAN 來驗證 CAN 的傳送者。其[多訊框循環冗餘檢查（CRC）](https://dronecan.github.io/Specification/4.1_CAN_bus_transport_layer/#transfer-crc)是沒有金鑰的檢查碼，不是訊息驗證碼。請保護對匯流排的實體存取，並將匯流排與不受信任的元件隔離。

3. **ZigBee** – 一種低功耗無線協定，常用於備援系統中的遙測與感測器通訊。

   - 它有啟用 **AES-128 加密**來保護傳輸的方法。請務必啟用。

   - 部署**經常輪替的網路金鑰**，以防止金鑰遭洩漏。閱讀更多關於[金鑰輪替的資訊](https://cloud.google.com/kms/docs/key-rotation#:~:text=A%20rotation%20schedule%20defines%20the,require%20periodic%2C%20automatic%20key%20rotation.)。

   - 使用 **HackRF** 或 **YARD Stick One** 等基於 SDR 的工具，監控 **ZigBee 封包嗅探攻擊**。

4. **Bluetooth** – 用於裝置連線，例如無人機控制器或行動應用程式。

   - 在 Bluetooth 4.2 或更新版本上，要求使用 Bluetooth Low Energy（LE）Secure Connections 配對。它使用 [P-256 上的 ECDH（NIST SP 800-121，第 3.2 節）](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-121r2-upd1.pdf)，而本系列[將其視為已被破解](Post_Quantum_Cryptography_Cheat_Sheet.md#stage-2-prioritize-migration-work)。請使用具獨立金鑰、經過驗證的應用層加密來保護敏感流量，例如在製造時安全配發的裝置專屬金鑰。

   - 像 [_Just works_](https://devzone.nordicsemi.com/f/nordic-q-a/17165/ble-just-works-pairing) 這類配對方式容易受到 MITM 攻擊！如果你要自行設定 Bluetooth 配接器，請不要使用。

5. **Wi-Fi（802.11a/b/g/n/ac/ax）** – FPV（第一人稱視角）影像傳輸與無人機控制的常見方式。

   - 請確保使用 **WPA3 加密**以取得最高等級的安全性。請注意，像 **WEP** 這類協定是有弱點的！

   - 使用 **802.11w 管理訊框保護（MFP）** 來緩解解除驗證攻擊（這類攻擊是偽造封包來模擬伺服器並造成解除驗證）。

   - 不要依賴隱藏 Wi-Fi 網路名稱或過濾媒體存取控制（MAC）位址來防止未經授權的存取：[隱藏的網路仍然可被發現，MAC 位址也可以被偽造](https://support.apple.com/en-ca/102766#hiddennetwork)。請使用上述的 Wi-Fi 驗證與加密。

藉由實施這些安全措施，無人機操作者可以大幅降低網路攻擊與對 UAV 通訊系統未經授權存取的風險。

## 摘要

下表將常見的攻擊對應到相關的控制措施。請針對無人機與 GCS 上實際存在的介面選擇控制措施；其影響取決於實作方式。無線電干擾、偽造訊息與軟體漏洞，需要不同的防禦。

| 攻擊或暴露 | 安全措施與限制 |
| --- | --- |
| 惡意軟體 | 從受信任的來源安裝韌體與 GCS 軟體並保持更新；限制指令碼與外掛。請遵循 [GCS 強化指引](https://ardupilot.org/dev/docs/security-landing-page.html#ground-control-stations)。 |
| 後門存取 | 限制管理介面並使用[已驗證的韌體](https://ardupilot.org/dev/docs/secure-firmware.html)。單靠登入驗證無法阻止繞過它的後門存取。 |
| 社交工程 | 訓練操作者[透過受信任的聯絡管道驗證可疑的請求](https://www.ncsc.gov.uk/collection/phishing-scams/spot-scams)，特別是索取憑證或要求安裝軟體的請求。 |
| 誘餌攻擊（Baiting） | 限制在 GCS 與伴隨電腦上使用不受信任的卸除式媒體與週邊裝置；將操作者訓練與[裝置存取控制](https://www.ncsc.gov.uk/collection/device-security-guidance/policies-and-settings/using-peripherals-securely)結合。 |
| 訊息注入或修改 | 驗證訊息，並在據以行動之前驗證其內容；套用[上述的 MAVLink 控制措施](#secure-communication-protocols)。有效的簽章並不會讓不安全的指令變得安全。 |
| 偽造指令 | 要求來自受信任控制器的已驗證指令。對於 MAVLink，[在不受信任的鏈路上拒絕未簽署的指令，並保護共用的簽署金鑰](https://mavlink.io/en/guide/message_signing.html#accepting_unsigned_packets)；持有該金鑰的人都能簽署訊息。 |
| 偵察 | 減少暴露的介面並保護敏感的遙測資料。[加密並不會隱藏所有流量中繼資料](https://datatracker.ietf.org/doc/html/rfc8446#appendix-E.3)。 |
| 網路掃描 | [停用未使用的介面並限制網路存取](https://ardupilot.org/dev/docs/security-landing-page.html#security-attack-surface)。加密流量並不會關閉可被連到的連接埠。 |
| TCP SYN 洪水攻擊 | 對於暴露的 TCP 服務，使用平台的 [SYN 洪水防護](https://datatracker.ietf.org/doc/html/rfc4987#section-3)，例如 SYN cookie。正常的三向交握並不是攻擊。 |
| 竊聽 | 使用[上述的安全通訊協定](#secure-communication-protocols)加密敏感的遙測與控制流量。單靠訊息簽署並不提供機密性。 |
| 流量分析 | 當封包長度會暴露敏感資訊時，評估[協定支援的填充（padding）](https://datatracker.ietf.org/doc/html/rfc8446#appendix-E.3)。一般的加密不會隱藏流量的時間與量；填充會帶來頻寬與延遲的成本。 |
| 中間人攻擊 | 驗證通訊雙方並加密連線；驗證憑證或已配發的金鑰。請參閱 [TLS Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md)。 |
| 密碼猜測或破解 | 使用強而唯一的密碼、登入速率限制，並在支援時使用多因素驗證；請參閱 [Authentication Cheat Sheet](Authentication_Cheat_Sheet.md)。不要依賴定期更換密碼。 |
| Wi-Fi 憑證攻擊 | 在支援時使用 [WPA3 與強度足夠的網路密碼](https://support.apple.com/en-ca/102766#security)。避免 WEP 與其他已棄用的安全模式；入侵偵測系統無法修復薄弱的驗證。 |
| Wi-Fi 無線電干擾 | 針對該載具與任務，設定並測試[鏈路中斷故障保護（link-loss failsafe）](https://docs.px4.io/main/en/config/safety#data-link-loss-failsafe)。它們能降低鏈路中斷的後果，但無法防止無線電干擾。 |
| 偽造的 Wi-Fi 解除驗證 | 在相容的端點上要求 [802.11w 管理訊框保護](https://www.cisco.com/c/en/us/support/docs/wireless-mobility/wireless-lan-wlan/212576-configure-802-11w-management-frame-prote.pdf)。它能防範偽造的管理訊框，但不能防範無線電干擾。 |
| 重放 | 驗證訊息並驗證其新鮮度；維護重放狀態，包括跨越重新啟動。請參閱[上述的 MAVLink 簽署指引](#secure-communication-protocols)。 |
| 緩衝區溢位 | 使用記憶體安全的元件，或強制執行[緩衝區邊界檢查](https://cwe.mitre.org/data/definitions/120.html)，並修補有漏洞的解析器。變更無線電頻率無法修復記憶體損毀。 |
| 透過資源耗盡造成的阻斷服務 | 限制訊息大小與處理資源、套用速率限制，並隔離關鍵的控制功能。請參閱 [Denial of Service Cheat Sheet](Denial_of_Service_Cheat_Sheet.md)；變更無線電無法解決應用程式的資源耗盡。 |
| 位址解析協定（ARP）快取毒化 | 在 IP 網路上，隔離不受信任的參與者，並在支援時使用[具備受信任位址綁定的動態 ARP 檢查](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst9500/software/release/16-8/configuration_guide/sec/b_168_sec_9500_cg/configuring_dynamic_arp_inspection.html)。這是區域網路攻擊，不是無線電干擾。 |
| Ping-of-Death / 格式錯誤的 IP 封包 | 讓網路堆疊保持修補，並使用受支援的[格式錯誤封包過濾](https://www.cisco.com/c/en/us/td/docs/switches/lan/csbss/CBS220/CLI-Guide/b_220CLI/security_dos_commands.pdf)。變更無線電頻率無法修正封包處理的漏洞。 |
| GPS 欺騙 | 使用導航一致性檢查，並評估[以非 GPS 導航作為備援](https://ardupilot.org/dev/docs/security-landing-page.html#security-attack-surface)。當位置估計不可信時，不要假設返航（return-to-home）是安全的；請測試載具的導航故障保護。 |

有多個 GitHub 儲存庫可協助進行無人機攻擊的[模擬](https://github.com/nicholasaleks/Damn-Vulnerable-Drone)與[實際漏洞利用](https://github.com/dhondta/dronesploit)。請務必也去看看，以更深入了解無人機安全。

## 參考資料

- [NIST SP 800-193: Platform Firmware Resiliency Guidelines](https://csrc.nist.gov/pubs/sp/800/193/final)
- [MAVLink: Message Signing (Authentication)](https://mavlink.io/en/guide/message_signing.html)
