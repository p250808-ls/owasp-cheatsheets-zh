# 授權政策與資料分發 Cheat Sheet

## 簡介

授權決策的可靠度，取決於其政策與輸入資料。**政策決策點（Policy Decision Point，PDP）**會使用由**政策執行點（Policy Enforcement Point，PEP）**或具權威性的**政策資訊點（Policy Information Point，PIP）**所提供的屬性來評估規則。[OPA 的外部資料指引](https://www.openpolicyagent.org/docs/external-data)說明了傳遞這些輸入的常見方式。元件的配置位置請參考 [Authorization Patterns](Authorization_Patterns_Cheat_Sheet.md)。

## 定義擁有權與時效性需求

記錄誰可以變更每項政策與屬性、哪個服務是其權威來源，以及變更必須影響決策之前的最大延遲。要區分政策變更（例如新增限制）與資料變更（例如撤銷使用者的成員資格）。可接受的延遲既不由組織上的擁有權決定，也不由更新頻率決定：集中式政策可能需要緊急更新，而另一項政策則可能有排定的生效日期。

依這些需求選擇傳遞方式。[OPA bundles](https://www.openpolicyagent.org/docs/management-bundles) 可以同時承載政策與資料，但其分發屬於最終一致性（eventually consistent）。發布成功並不代表每個 PDP 都已啟用更新。

| 需求 | 適合的起點 | 安全條件 |
|-------------|------------------------|--------------------|
| 緊急限制或撤銷 | 動態更新或權威來源查詢 | 量測傳播的時間上限，無法達成時拒絕受影響的操作 |
| 排定的、穩定的規則 | 版本化部署或動態分發 | 在生效期限之前啟用所需的修訂版本 |
| 經常變動的資源或關係資料 | 從其權威來源同步或查詢 | 考量複寫延遲與已快取的決策 |
| 請求特有的屬性 | 由 PEP 傳入經過驗證的情境資料 | 驗證 PEP 的身分，並確認每個與安全相關的值來自何處 |

## 傳遞政策與資料

**政策管理點（Policy Administration Point，PAP）**負責管理政策變更。當限制必須比部署流程能可靠完成的時間更快生效時，應將已核准的政策獨立於應用程式發行版本之外進行分發。傳遞可以採用推送或拉取；[OPA bundle 下載](https://www.openpolicyagent.org/docs/management-bundles)就是在決策請求之外以拉取方式更新的範例。只有當部署流程能滿足所需的更新期限時，才適合將政策內嵌於發行版本中。

對於輸入資料，應依據來源的一致性保證與 PDP 的實際能力，從下列方法中選擇。光憑模型名稱並無法確定某個產品支援哪些機制。

### 評估期間查詢

PDP 從具權威性的 PIP 取得所需的屬性。

![On-demand data lookup](../assets/On_demand_data_pull.png)

當來源能滿足該決策的可用性與時效性需求時，可使用此方式。若來源、複本或中間快取已過期，查詢並不保證資料是最新的。當無法可靠取得必要屬性時，應拒絕受影響的操作。

### 複寫的資料

更新在評估之前就先到達 PDP 的本機資料儲存區。

![Out-of-band data delivery](../assets/Out_of_band_data_push.png)

這讓 PIP 不在即時請求的路徑上，但會造成撤銷延遲。應監控同步進度，並處理遺漏、重複與順序錯亂的更新。不要把本機可用性說成是時效性保證。

### 請求時資料

PEP 收集屬性，並將其包含在決策請求中。

![Request-time data injection](../assets/Request_time_data_injection.png)

[AuthZEN 安全考量](https://openid.net/specs/authorization-api-1_0.html#section-11)探討了 PEP 的驗證與信任。已通過驗證的 PEP 仍必須從受信任的來源取得使用者身分、角色、擁有權與租戶（tenant）成員資格；從終端使用者請求複製的值並不會因此變得具權威性。應針對實際的目標驗證資源識別碼，並區分使用者提供的情境資料與已驗證的屬性。

### 內嵌資料

穩定的資料隨 PDP 或政策發行版本一併封裝。

![Embedded data](../assets/Embedded_data.png)

只有當透過部署來變更資料能滿足其時效性需求時，才使用此方式。避免將可變動的帳號狀態或撤銷資料內嵌在無法即時更新的發行版本中。

## 保護分發與管理

應保護對網路公開的決策 API，以及讀取或修改政策與資料的 API。驗證 PEP 與管理者，將每個對象限制在其所需的租戶與操作範圍內，並防止服務團隊取代組織層級的限制。[OPA 的 API 安全文件](https://www.openpolicyagent.org/docs/security)說明了這些介面的驗證與授權。行程內（in-process）的 PDP 與應用程式共用同一個信任邊界；它不需要另外的網路驗證交換。

在啟用之前驗證政策產物。對於 bundle，應要求來自已設定之受信任發布者的簽章，並驗證所有涵蓋的檔案；[OPA 記載了驗證與啟用的規則](https://www.openpolicyagent.org/docs/management-bundles#signature-verification)。傳輸通道與簽署金鑰也要加以保護。有效的簽章只能證明來源與完整性，並不代表政策是正確或最新的。

將部署固定在經過審查的政策與綱要版本，並記錄每個 PDP 實際啟用的修訂版本。拒絕非預期或已過時的修訂版本；僅允許透過經審查的發行流程進行回滾。測試服務自有的規則無法覆寫強制性的限制。無論是內嵌式發行版本或動態傳遞，都需要這些控制措施。

## 時效性與中斷

要區分政策分發服務的失效與可用授權決策的喪失。[當新的 bundle 驗證失敗時，OPA 會保留既有的 bundle](https://www.openpolicyagent.org/docs/management-bundles#signature-verification)；這能維持可用性，但無法證明舊的 bundle 仍然夠新。

- 只有在先前已驗證之政策的政策、資料以及任何決策快取的時效性需求仍然滿足時，才繼續評估該政策。
- 啟動時，在所需的政策與資料可用且有效之前，不要提供受保護的操作。
- 當必要的輸入缺少、無效或比允許的上限更舊時，拒絕受影響的操作。不要把逾時或未定義的結果轉為允許；請遵循 [預設拒絕（Deny by Default）](Authorization_Cheat_Sheet.md#deny-by-default)。
- 演練撤銷、延遲更新、無效產物、來源無法使用以及復原。要驗證在 PEP 上的實際有效決策，而不只是傳遞到 PDP。

優先採用經過審查、具版本的政策，並為每個與安全相關的輸入訂定明確的時效性預算。選擇能滿足這些限制的最簡單傳遞機制；當無法滿足時，就停止授予受影響的存取權。

## 參考資料

- [OPA external data integration](https://www.openpolicyagent.org/docs/external-data)
- [OPA policy and data bundles](https://www.openpolicyagent.org/docs/management-bundles)
- [OpenID AuthZEN security considerations](https://openid.net/specs/authorization-api-1_0.html#section-11)
