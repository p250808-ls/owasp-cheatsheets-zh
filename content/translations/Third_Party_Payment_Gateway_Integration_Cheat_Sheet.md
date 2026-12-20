# 第三方支付閘道安全整合 Cheat Sheet

## 簡介

整合第三方支付閘道，可讓商家安全地將支付處理外包。這些閘道負責處理持卡人資訊等敏感資料，若整合得當，還能縮小 PCI DSS 的適用範圍。

然而，不安全的整合可能導致嚴重的漏洞，從支付偽造、訂單竄改，到詐欺與商業邏輯缺陷都有可能。本 Cheat Sheet 說明整合任何第三方支付閘道時的安全做法，以通用流程為主軸，指出每個步驟可能出錯之處，並提供實用建議以避免常見錯誤。

## 了解支付流程

典型的第三方支付流程包含五個核心步驟：

1. **購物車準備**  
   使用者選擇商品並開始結帳。

2. **訂單初始化（商家後端 → 支付閘道）**  
   商家後端透過 API 建立交易或訂單，並取得 `order_id` 或 `payment_url`。

3. **將使用者導向支付閘道**  
   使用者被重新導向至閘道代管的支付頁面。

4. **支付執行（使用者 → 閘道）**  
   使用者完成或未能完成支付。

5. **返回與驗證（支付閘道 → 商家）**  
   使用者被重新導向回商家網站（callback／return URL），閘道也可能另外發送伺服器對伺服器的通知。商家驗證結果後，才繼續進行訂單出貨或履行。

下方的循序圖說明了上述步驟。

![Payment integration sequence flow](../assets/third_party_integration_workflow.png)

---

## 每個步驟可能出什麼問題，以及如何預防

### 1. 傳送訂單資料

**風險：**

- 透過用戶端操控，竄改價格或替換商品。
- 缺少伺服器端的購物車驗證。

**緩解措施：**

- 在後端驗證所有購物車細節（商品 ID、價格、折扣）。
- 在建立訂單之前，使用可信資料在伺服器端重新計算總額。

---

### 2. 重新導向至 webhook

**風險：**

- 信任未經驗證或偽造的 callback。
- 在驗證支付狀態之前就處理訂單。
- 多個 callback 造成的競爭條件（race condition）。
- 重放（replay）callback 以觸發重複履行（例如重複出貨、重複入帳）。
- 假設使用者重新導向的參數可信（這些參數不可信，可能被竄改）。

**緩解措施：**

- 在後端驗證所有購物車細節（商品 ID、價格、折扣）。
- 在履行訂單之前，務必透過閘道的 API 在伺服器端驗證支付狀態。
- 比對預期的金額、幣別與訂單 ID。
- 驗證 callback 的真實性（例如 HMAC 簽章、秘密權杖）。
- 實作冪等性（idempotency）：無論收到幾次 callback，同一筆訂單只處理一次。
- 將結帳逾期與 webhook 簽章的時效分開看待。閘道可能會[重試遞送](https://docs.stripe.com/webhooks#automatic-retries)，或[亂序發送事件](https://docs.stripe.com/webhooks#event-ordering)；對於遲到的通知，應加以驗證並核對目前的支付狀態，而不是僅因結帳已逾期就捨棄。請依照 [Webhook Security Cheat Sheet](Webhook_Security_Cheat_Sheet.md#idempotency-and-duplicate-events) 的說明，使用持久化的重複事件紀錄與冪等的履行流程。
- 只有伺服器對伺服器的 callback 才應被信任，用於支付驗證與訂單履行。
- 記錄所有 callback 嘗試，以供鑑識分析。

## 日誌與監控

**為什麼重要：**
即使驗證與邏輯都正確，監控對於偵測濫用、詐欺嘗試或系統異常行為仍然至關重要。

**建議：**

- 記錄所有支付嘗試（發起、重新導向、callback），並附上時間戳記與 IP。
- 針對以下情況發出警報：
    - 非預期的訂單狀態（例如沒有任何閘道確認卻顯示「已付款」）。
    - 同一筆訂單出現過多的 callback 嘗試。
    - 支付失敗後，以相同資料重複嘗試。
- 記錄 callback 識別碼、驗證結果與訂單關聯資料，而不是原始的標頭與內容。排除憑證，以及不必要的個人或支付資料；請套用 [Logging Cheat Sheet 的資料排除指引](Logging_Cheat_Sheet.md#data-to-exclude)。
- 授權完成後，不得保留敏感驗證資料（例如卡片驗證碼或 PIN 資料），[即使已加密也一樣](https://www.pcisecuritystandards.org/faqs/1154/)。限制僅有獲准者可存取調查紀錄，並訂定其保存期限。
- 納入詐欺與風險評分機制，以便在支付執行期間偵測盜刷測試（carding）攻擊及其他可疑活動。

---

## 參考資料

- [OWASP WSTG: Payment Functionality](https://wstg.owasp.org/latest/14-Business_Logic/10-Payment_Functionality/)
- [Adyen: API idempotency](https://docs.adyen.com/development-resources/api-idempotency)
- [Adyen: Verify HMAC signatures](https://docs.adyen.com/development-resources/webhooks/secure-webhooks/verify-hmac-signatures)
