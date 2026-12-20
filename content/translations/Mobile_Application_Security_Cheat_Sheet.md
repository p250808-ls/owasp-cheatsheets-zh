# 行動應用程式安全 Cheat Sheet

與網頁應用程式及其他形式的軟體相比，行動應用程式開發面臨一些獨特的安全挑戰。
本 Cheat Sheet 針對行動 App 開發的安全考量提供指引。
它絕非一份完整的指南，而是讓開發者在行動 App 開發中思考安全問題的起點。

## 架構與設計

### 1. 安全設計（Secure by Design）

- 在開發初期就選擇安全的設計，而不是事後才補強。
- 牢記最小權限、縱深防禦與關注點分離等安全原則。
- 遵循業界標準與最佳實務，例如：
    - 美國國家標準與技術研究院（NIST）
    - 網際網路工程任務組（IETF）

更多資訊請參閱
[安全產品設計 Cheat Sheet](Secure_Product_Design_Cheat_Sheet.md)。

### 2. 安全的 API

- 確保你的行動 App 與後端服務之間的通訊是安全的。
- 使用 OAuth2、JWT 或類似機制進行安全驗證。
- 定期更新並輪替所使用的任何 API 金鑰或權杖。

### 3. 最小權限原則

- 只請求你的 App 所需要的權限。
- 這不僅適用於使用者授予的裝置權限，也適用於後端服務授予 App 的權限。
- 避免以過於寬鬆的權限儲存應用程式檔案。
- 預設安全：應用程式預設就應採用最安全的設定。

### 4. 供應鏈

使用第三方函式庫與元件進行開發，會帶來安全上的未知風險。

- 確保 App 已簽章。
- 只使用受信任且經過驗證的第三方函式庫與元件。
- 為 App 的更新、修補與發布建立安全控制。
- 監控並偵測所使用之第三方產品的安全事件。

發現漏洞時如何管理第三方相依套件，請參閱[有漏洞相依套件管理 Cheat Sheet](Vulnerable_Dependency_Management_Cheat_Sheet.md) 的建議。

## 驗證與授權

驗證是個複雜的主題，有許多陷阱。
驗證邏輯必須以極度謹慎的態度撰寫與測試。這裡的提示只是起點，
僅觸及皮毛。更多資訊請參閱
[驗證 Cheat Sheet](Authentication_Cheat_Sheet.md)，以及 OWASP Mobile Top 10 的
[M3: Insecure Authentication/Authorization](
https://owasp.org/www-project-mobile-top-10/2023-risks/m3-insecure-authentication-authorization)。

### 1. 不要信任客戶端

- 在伺服器端執行驗證／授權，並且只在驗證成功後才把資料載入到裝置上。
- 對於敏感的本機資料，請加密並以
[平台金鑰儲存](https://mas.owasp.org/MASWE/MASVS-STORAGE/MASWE-0003/)保護加密金鑰。
若設計需要以密碼衍生金鑰，請使用
[專用的密碼式金鑰衍生函式](https://mas.owasp.org/MASWE/MASVS-CRYPTO/MASWE-0014/)，
搭配唯一的隨機鹽值與適當的工作因子；密碼本身或其快速雜湊值，都不是合適的加密金鑰。
- 不要在裝置上儲存使用者密碼；請使用可撤銷的、裝置專屬的權杖。
- 避免使用裝置識別碼這類可被偽造的值來進行驗證。
- 假設所有客戶端控制都可以被繞過，並同樣在伺服器端執行這些控制。
- 加入客戶端程式碼，以偵測程式碼／二進位檔遭竄改。

### 2. 憑證處理

- 不要在行動 App 中寫死憑證。
- 在傳輸過程中加密憑證。
- 不要在裝置上儲存使用者憑證。請考慮使用安全且可撤銷的存取權杖。

### 3. 密碼與 PIN 政策

- 對於帳號密碼，依循
[NIST 的密碼指引](https://pages.nist.gov/800-63-4/sp800-63b/authenticators/)，允許長密語且不要求字元組成規則，並封鎖常見或已外洩的密碼。
長度與其他政策要求，請參閱[密碼強度控制](Authentication_Cheat_Sheet.md#implement-proper-password-strength-controls)。
- 不要允許像 4 位數這樣的短 PIN。
- 使用平台專屬的安全儲存機制，例如
Keychain（iOS）或 Keystore（Android）。

### 4. 生物辨識驗證

- 使用平台支援的生物辨識驗證方法。
- 一律提供備援方案，例如 PIN。

### 5. 工作階段管理

- 工作階段應在閒置後逾時。
- 提供遠端登出功能。
- 使用隨機產生的工作階段權杖。
- 保護工作階段資料，包括客戶端與伺服器端。

### 6. 權杖儲存

- 安全地儲存驗證權杖。
- 優雅地處理權杖到期。

### 7. 敏感操作

- 對於變更密碼或更新付款資訊等敏感操作，要求使用者重新驗證。
- 在顯示高度敏感的資訊之前，也考慮要求重新驗證。
- 對任何後端功能都要求進行授權檢查。

## 資料儲存與隱私

### 1. 資料加密

- 對敏感資料在靜態與傳輸中都加密。
- 將私人資料儲存在裝置的內部儲存空間。
- 使用平台 API 進行加密。不要嘗試自行實作加密演算法。
- 在可用時，善用硬體式安全功能（例如 iOS 上的 Secure Enclave、
  Android 上的 Strongbox）進行金鑰儲存與密碼學運算。

### 2. 資料洩漏

- 注意快取、記錄與背景快照。確保敏感資料不會透過這些機制洩漏。

不應被記錄之資料的範例，請參閱[記錄 Cheat Sheet](Logging_Cheat_Sheet.md#data-to-exclude)。

### 3. 使用 HTTPS

- 網路通訊一律使用 HTTPS。

### 4. 第三方函式庫

- 確保所有第三方函式庫都是安全且最新的。

### 5. 個人可識別資訊（PII）

- 將 PII 最小化至必要的程度。
- 可能的話，嘗試以較不關鍵的資訊取代 PII。
- 減少 PII，例如降低位置更新的頻率。
- 實作 PII 的自動到期與刪除，以減少保留。
- 在收集或使用 PII 之前，先徵求使用者同意。

## 網路通訊

### 1. 不要信任網路

- 假設所有網路通訊都不安全，且可能被攔截。

### 2. 使用安全協定

- 所有網路通訊都使用 HTTPS。
- 不要覆寫 SSL 憑證驗證而允許自簽或無效的憑證。
- 避免混合版本的 SSL 工作階段。
- 即使透過 SSL 傳送，也要加密資料，以防未來出現 SSL 漏洞。
- 使用強而符合業界標準的加密套件，並搭配適當的金鑰長度。
- 使用由受信任 CA 供應商簽署的憑證
- 避免透過簡訊傳送敏感資料。

### 3. 憑證綁定（Certificate Pinning）

- 考慮使用憑證綁定。此做法的優缺點，請參閱[憑證綁定 Cheat Sheet](Pinning_Cheat_Sheet.md)。

## 使用者介面

### 1. UI 資料遮罩

- 在 UI 欄位上遮罩敏感資訊，以防止肩窺（shoulder surfing）。

### 2. 使用者通知

- 告知使用者與安全相關的活動，例如從新裝置登入。

### 3. 輸入驗證

- 驗證並清理使用者輸入。更多資訊請參閱
  [輸入驗證 Cheat Sheet](Input_Validation_Cheat_Sheet.md)。

### 4. 輸出驗證

- 驗證並清理輸出，以防止注入與執行攻擊。

## 程式碼品質

### 1. 靜態分析

- 使用靜態分析工具來識別漏洞。

### 2. 程式碼審查

- 在程式碼審查中，把安全當作重點。

### 3. 更新函式庫

- 讓所有函式庫保持最新，以修補已知漏洞。

## 應用程式完整性

- 停用除錯。
- 加入程式碼以驗證應用程式程式碼的完整性。
- 對 App 二進位檔進行混淆。
- 實作執行期的防竄改控制：
    - 檢查是否有除錯、掛鉤（hooking）或程式碼注入的跡象。
    - 偵測 App 是否在模擬器或已 root／越獄的裝置上執行。
    - 在執行期驗證 App 簽章。
    - 對偵測到的竄改採取適當的回應（例如限制功能）。

## 測試

### 1. 滲透測試

- 執行道德駭客測試以識別漏洞。
- 測試範例：
    - 密碼學漏洞評估。
    - 移除 POST/GET 請求中的任何工作階段權杖，嘗試以匿名方式執行後端伺服器的功能。

### 2. 自動化測試

- 善用自動化測試，確保安全功能如預期運作，且存取控制被確實執行。

### 3. 可用性測試

- 確保安全功能不會損害可用性，否則可能導致使用者繞過安全功能。

## 部署後

### 1. 事件回應

- 備妥明確的事件回應計畫。

### 2. 更新

- 規劃定期更新與修補。就行動 App 而言，這特別重要，因為從修補程式發布到
  使用者實際收到更新版本之間有延遲，原因是 App 商店的審查流程，
  以及使用者更新 App 所需的時間。

- 在必要時，使用機制強制使用者更新 App 版本。

### 3. 監控與分析

- 使用即時監控來偵測並回應威脅。

## 平台專屬指引

### Android

- 使用 Android 的 ProGuard 進行程式碼混淆。
- 避免將敏感資料儲存在 SharedPreferences 中。更多細節請參閱
  [Android 文件](https://developer.android.com/topic/security/data)中關於安全處理資料的說明。
- 停用備份模式，以防止敏感資料被儲存到備份中。

- 使用具備硬體支援（TEE 或 StrongBox）的 Android Keystore 來安全地儲存
  密碼學金鑰。
    - **做法**：在可用時（Android 9+），於 `KeyGenParameterSpec.Builder` 中指定
      `.setIsStrongBoxBacked(true)`，產生具備硬體支援的金鑰。
    - 透過 `KeyInfo.isInsideSecureHardware()` 驗證硬體支援的儲存。
    - 若無法使用 Strongbox，則退回使用一般的硬體支援 keystore。
    - 對敏感操作，以 `.setUserAuthenticationRequired(true)`
      設定金鑰使用限制。
    - 請參閱[硬體支援的 Keystore 文件](https://developer.android.com/training/articles/keystore)。

- 實作 Google 的 [Play Integrity API](https://developer.android.com/google/play/integrity) 來進行裝置與 App 完整性檢查。
    - **做法**：從裝置取得完整性判定結果，在伺服器端驗證，
      並在完整性檢查失敗時採取行動。
    - SafetyNet Attestation API 已於 2025 年 1 月完全停用。所有
      開發者都必須遷移到 Play Integrity API。
    - 請參閱 [Play Integrity API 文件](https://developer.android.com/google/play/integrity/overview)。

### iOS 與 iPadOS

#### 捷徑（Shortcuts）權限

- iOS/iPadOS 的捷徑可讓 App 功能自動化，這可能使敏感動作即使在裝置鎖定時也能執行。

- 有數種情境下，使用者可以在裝置鎖定時執行捷徑：

  1. 若捷徑被加入「今天」檢視的小工具，則可在裝置鎖定時存取並執行。
  2. 若捷徑被指派給動作按鈕（Action Button，用於 iPhone 15 Pro 與
iPhone 16 Pro 機型），則可在裝置鎖定時按下動作按鈕來執行。
  3. 若捷徑被指派到控制中心（iOS/iPadOS 18+），
則可在裝置鎖定時拉出控制中心並按下該捷徑按鈕來執行。
  4. 捷徑可在裝置鎖定時透過 Siri 叫用。
  5. 若捷徑被加入使用者的主畫面（iOS/iPadOS 18+），
則可在裝置鎖定時，直接點選使用者鎖定畫面上的捷徑按鈕來執行。
  6. 若捷徑被設定為在特定間隔或特定時間執行，
則即使裝置處於鎖定狀態也能執行。

- 透過捷徑觸發的敏感 App 功能，執行前應一律要求裝置解鎖。

- **做法**：對於敏感的 App Intent（iOS/iPadOS 16+），將
[`authenticationPolicy`](https://developer.apple.com/documentation/appintents/appintent/authenticationpolicy)
設為 [`.requiresLocalDeviceAuthentication`](https://developer.apple.com/documentation/appintents/intentauthenticationpolicy/requireslocaldeviceauthentication)。
當裝置處於鎖定狀態時，這會要求先解鎖執行該 intent 的裝置；若該裝置已解鎖，
則不會要求重新驗證。請持續執行 App 的工作階段與授權檢查。
[`isProtectedDataAvailable`](https://developer.apple.com/documentation/uikit/uiapplication/isprotecteddataavailable)
回報的是受保護檔案是否可用，在內容保護被停用時也可能為 true；
不要把它當作驗證檢查。

#### Siri 權限

- Siri 可以透過語音或[輸入 Siri 指令](
  https://support.apple.com/guide/iphone/change-siri-accessibility-settings-iphaff1d606/ios)
  存取 App 功能，預設即使在裝置鎖定時也能使用，
  可能讓未經授權的動作得以執行。
- **做法**：對敏感的 Siri 動作套用上述 App Intent 驗證政策。若要在破壞性操作之前取得明確核准，請呼叫
[`requestConfirmation()`](https://developer.apple.com/documentation/appintents/appintent/requestconfirmation())，
並在使用者取消時停止；確認並不能取代驗證或授權。對於由 App 處理的舊式 SiriKit intent，請在 Xcode 中將所支援 intent 的 Authentication 層級設為 **Restricted While Locked**，這會設定
[`INIntentsRestrictedWhileLocked`](https://developer.apple.com/documentation/bundleresources/information-property-list/inintentsrestrictedwhilelocked)。

#### 深層連結（Deep Link）安全

- 深層連結提供直接進入特定 App 畫面的方式，若未加以保護，
  可能繞過驗證，使未經授權的使用者得以存取 App 的安全區域。
- Microsoft Authenticator for iOS 就有這樣的例子（已於 2024 年 7 月修補），
  使用者只要導向 `msauth://microsoft.aad.brokerplugin/?`，
  就能繞過 App 鎖定，該連結會開啟 Authenticator 並略過 Face ID/Touch ID/密碼提示。
- **做法**：對任何透過深層連結存取的 view controller
  或端點實作驗證檢查。使用 apple-app-site-association 檔案設定並驗證 Universal
  Links，以達成安全的深層連結。對透過深層連結接收到的所有參數進行清理與驗證，
  以防止注入攻擊。確保未經授權的使用者被導向
  登入畫面，防止在未經適當驗證的情況下直接存取 App 的敏感部分。（更多資訊請參閱 Apple Developer 的
  [Supporting universal links in your app](
  https://developer.apple.com/documentation/xcode/supporting-universal-links-in-your-app)
  文件。）

#### WidgetKit 安全

- 鎖定畫面上的小工具可能顯示敏感資料，
  使其在裝置未解鎖的情況下就可能被看到。
- **做法**：以 `privacySensitive(_:)` 標記敏感的檢視，並提供經過遮蔽的
  預留內容，讓 WidgetKit 能遵循使用者的隱私設定。若小工具
  必須在裝置鎖定時隱藏其內容，請為小工具延伸功能啟用資料保護（Data Protection）
  功能，並選擇 `NSFileProtectionComplete`。
  請遵循 Apple 的[小工具隱私指引](https://developer.apple.com/documentation/widgetkit/creating-a-widget-extension)。

#### 其他安全考量

- 設定適當的背景重新整理政策，以防止在裝置鎖定時更新敏感資料。
- 針對需要使用者權限的功能，在 `Info.plist` 中實作適當的隱私相關設定。
- 在 App 與小工具之間共用資料時，使用 App Groups 並搭配適當的安全設定。
- 使用 ATS（App Transport Security）對網路通訊強制執行強健的安全政策。
- 不要將敏感資料儲存在 `plist` 檔案中。

- 使用 Apple 的 Secure Enclave 來安全地儲存密碼學金鑰並執行
  敏感操作。
    - **做法**：使用 `SecKeyCreateRandomKey` 並將 `kSecAttrTokenID`
      設為 `kSecAttrTokenIDSecureEnclave` 來建立金鑰。
    - 在 Secure Enclave 中建立的金鑰永遠不會離開安全硬體 -
      只有使用這些金鑰的操作會在其中執行。
    - 對於生物辨識操作，請搭配 `evaluatePolicy` 使用 `LAContext`，
      直接透過 Secure Enclave 執行驗證，而不會
      向你的應用程式暴露生物辨識資料。
    - 考慮使用 `kSecAccessControlBiometryAny` 或
      `kSecAccessControlUserPresence` 等存取控制選項，要求在
      使用金鑰之前先進行使用者驗證。
    - 請參閱 [Secure Enclave 文件](https://support.apple.com/guide/security/secure-enclave-sec59b0b31ff/web)。

- 使用 Apple 的 [App Attest API](https://developer.apple.com/documentation/devicecheck/establishing_your_app_s_integrity)（iOS 14+）來驗證 App 完整性。
    - **做法**：以 `DCAppAttestService` 產生證明金鑰與斷言（assertion），
      並在伺服器端驗證斷言。
    - 搭配 Apple 的 [DeviceCheck API](https://developer.apple.com/documentation/devicecheck) 追蹤持久的裝置狀態。
    - 請參閱 [App Attest 文件](https://developer.apple.com/documentation/devicecheck/dcappattestservice)。

## 進階硬體安全與監控

- 現代裝置通常提供受信任執行環境（TEE）或
  安全硬體模組。請透過標準的作業系統 API 善加利用。
- 在風險較高的情境中，考慮額外的執行期安全措施（行為異常
  偵測、執行期監控），以補強內建的作業系統防護。

進一步閱讀請參閱
[OWASP Mobile Top 10 專案](https://owasp.org/www-project-mobile-top-10/)。
關於更詳細的行動安全框架，請參閱
[OWASP 行動應用程式安全專案](https://mas.owasp.org/)。

## 參考資料

- [OWASP MASVS-STORAGE-1：敏感資料的安全儲存](https://mas.owasp.org/MASVS/controls/MASVS-STORAGE-1/)
- [Android Keystore 系統](https://developer.android.com/privacy-and-security/keystore)
- [Apple 平台安全：Secure Enclave](https://support.apple.com/guide/security/the-secure-enclave-sec59b0b31ff/web)
