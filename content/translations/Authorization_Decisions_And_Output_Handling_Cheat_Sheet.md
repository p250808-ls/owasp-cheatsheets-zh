# 授權決策與輸出處理 Cheat Sheet

## 簡介

**政策決策點（Policy Decision Point，PDP）** 負責評估存取權限；**政策執行點（Policy Enforcement Point，PEP）** 則在釋出資料或執行動作之前套用評估結果。[OpenID AuthZEN Authorization API 1.0](https://openid.net/specs/authorization-api-1_0.html) 定義了單一評估、多筆評估以及搜尋介面。本 Cheat Sheet 涵蓋如何落實執行個別決策、已授權的資源清單，以及查詢過濾條件。關於放置位置，請參閱 [Authorization Patterns](Authorization_Patterns_Cheat_Sheet.md)；關於可信任的輸入，請參閱 [Policy and Data Distribution](Authorization_Policy_And_Data_Distribution_Cheat_Sheet.md)。

## 單筆與批次決策

每一個決策都要綁定到已驗證身分的主體（subject）、動作、資源、租戶（tenant）以及相關的情境。[AuthZEN 的評估介面](https://openid.net/specs/authorization-api-1_0.html#section-6)會攜帶評估存取權限所需的資訊。當政策需要時，提供經過驗證的角色或關係屬性是正當的；但接受用戶端自行宣稱的權限則不行。

批次（batch）是把多個獨立的存取檢查組合在一起。請依 API 定義的順序或識別碼，將每個回應對應到其請求，並且對於結果遺失、無效或發生錯誤的項目一律拒絕。不要把某一項的允許結果套用到整個批次。介面（UI）檢查可以決定要顯示哪些按鈕，但操作本身仍然需要[伺服器端授權](Authorization_Cheat_Sheet.md#validate-the-permissions-on-every-request)。

## 對集合落實存取控制

請依據 PDP 文件所載的輸出語意以及資料儲存庫所支援的整合方式來選擇做法，而不是依據「關係型存取控制（ReBAC）」之類的標籤。[OpenFGA 的 ListObjects 文件](https://openfga.dev/docs/interacting/relationship-queries#listobjects)與 [Cerbos 的查詢計畫 API](https://docs.cerbos.dev/cerbos/latest/api/#resources-query-plan) 說明了不同的契約。

### 逐一檢查候選項目

PEP 取得一組有上限的候選集合，並逐項評估，可以單獨評估，也可以批次評估。

![PDP as a filter](../assets/PDP_as_filter.png)

當沒有清單或過濾介面可用時，這個方式適用於小型集合。在檢查完成之前，候選資料必須留在受信任的服務內；被拒絕以及尚未判定的項目都要排除。對於可能洩漏受保護資料的計數、匯出及其他輸出，也要套用相同的限制。

### 取得已授權的資源識別碼

PDP 回傳主體針對特定動作可以存取的識別碼。應用程式將其資料擷取限制在這些識別碼，以及它自己的租戶與商業邏輯條件之內。

![Authorized data set](../assets/Authorized_data_set.png)

只有在 API 保證結果完整時，才能將結果視為完整。OpenFGA 的文件指出 ListObjects 有期限與結果數量的限制；不要假設每個實作都提供分頁游標或無限制的串流。被截斷的已授權子集，在 API 保證每個回傳項目都被允許時可以顯示為部分結果，但無法據此確立完整的已授權集合。絕不要把空的或不完整的清單解讀為可以移除限制的許可。後續操作，或相關狀態改變時，必須重新檢查授權。

### 套用授權過濾條件

PDP 回傳一個條件式（predicate）或查詢計畫，由資料層在擷取資源時強制執行。

![Authorization filter](../assets/Authorization_filter.png)

請針對確切的 PDP 與資料儲存庫，使用有持續維護的轉接器（adapter）。[Cerbos PlanResources](https://docs.cerbos.dev/cerbos/latest/api/#resources-query-plan) 區分了永遠允許、永遠拒絕與有條件的計畫；[OPA 的 Compile API](https://www.openpolicyagent.org/docs/rest-api#compile-api) 支援部分評估（partial evaluation）。其能力取決於實作與政策語言，而不是對 ReBAC 或其他模型家族的通用限制。

## 安全考量

輸出只有在 PEP 落實其完整涵義時才有用。[AuthZEN 的回應完整性與信任要求](https://openid.net/specs/authorization-api-1_0.html#section-11)適用於傳遞決策的通道與元件。

- **涵蓋每一條資料路徑。** 對清單、搜尋、匯出、計數、彙總以及直接物件讀取，都要落實該限制。已授權的清單並不代表授權了後續的更新或刪除。
- **取條件交集。** 以邏輯 AND 將授權限制與應用程式及租戶的條件結合。「永遠允許」的授權結果不會移除那些其他限制；「永遠拒絕」則必須不回傳任何受保護資料。
- **保留查詢語意。** 拒絕不支援的運算子或不完整的轉譯。請對照政策的涵義，檢查轉接器對於 null、缺少的屬性、join 以及集合成員資格的行為。不要默默省略無法轉譯的運算式。
- **將值與語法分開。** 將過濾值以參數方式繫結，並對欄位名稱與運算子等結構性選項採用允許清單。不要把回傳的除錯字串當作查詢執行。請參閱 [SQL Injection Prevention](SQL_Injection_Prevention_Cheat_Sheet.md#parameterized-queries)。
- **失敗時封閉（Fail closed）。** 當 PDP 發生錯誤、逾時或輸出無法使用時，拒絕受保護的操作。請套用[預設拒絕（Deny by Default）](Authorization_Cheat_Sheet.md#deny-by-default)，包括缺少過濾條件的情況；缺少過濾條件不代表不受限制的結果。
- **限制重複使用。** 只對相同的主體、動作、資源範圍、租戶，以及相關的政策／輸入狀態進行快取，且必須在核准的新鮮度期限內。要考慮評估與使用之間發生的變化；快取的允許結果不得比必要的撤銷期限存活得更久。

請以允許與被拒絕的資源、租戶邊界、每一種明確的過濾結果類型、不完整的批次或清單，以及 PDP 故障來驗證整合。針對具代表性的政策案例，將過濾條件所選出的資源與個別決策進行比較。這些檢查驗證的是轉接器與執行路徑，而不只是與 PDP 的通訊成功。

批次與過濾可以減少工作量，但不要為了達成延遲目標而犧牲執行力道或新鮮度。對於大型可查詢的集合，優先採用有文件記載的查詢過濾整合；當該整合不可用，或無法保留政策涵義時，才使用有上限的逐項檢查。

## 參考資料

- [OpenID AuthZEN Authorization API 1.0](https://openid.net/specs/authorization-api-1_0.html)
- [OpenFGA relationship queries and ListObjects limitations](https://openfga.dev/docs/interacting/relationship-queries#listobjects)
- [Cerbos resource query plans](https://docs.cerbos.dev/cerbos/latest/api/#resources-query-plan)
