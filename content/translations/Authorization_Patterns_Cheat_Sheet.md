# 授權模式 Cheat Sheet

## 簡介

授權模式決定應用程式在哪裡做出並執行存取決策。**策略執行點（Policy Enforcement Point，PEP）** 負責保護某項操作；**策略決策點（Policy Decision Point，PDP）** 負責評估適用的策略。[OpenID AuthZEN](https://openid.net/specs/authorization-api-1_0.html) 定義了這些元件之間的介面。基本控制措施請參考 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md)，可信任的呼叫者情境請參考 [身分傳遞模式](Identity_Propagation_Patterns_Cheat_Sheet.md)。

在圖中，**策略管理點（Policy Administration Point，PAP）** 負責管理規則，**策略資訊點（Policy Information Point，PIP）** 則提供評估規則時所需的屬性。

## 服務層級授權

將執行點放在靠近受保護資源的位置，這樣才能檢查所請求的動作、物件與租戶（tenant）。預設拒絕，並且[在每次請求時驗證權限](Authorization_Cheat_Sheet.md#validate-the-permissions-on-every-request)。將策略評估與執行分開，並不會把 PEP 執行結果的責任轉移出去；[AuthZEN 信任模型](https://openid.net/specs/authorization-api-1_0.html#section-11.4)明確依賴這項責任。

### 寫在應用程式程式碼中的策略

服務自行實作決策與執行邏輯，並盡可能使用框架提供的授權功能。

![Decentralized service-level authorization](../assets/Decentralized_Service_Level_Authorization.png)

這適合策略範圍有限的小型應用程式。請把檢查集中在應用程式的授權層，並測試每一個受保護的進入點。四處分散的條件式檢查會讓遺漏與不一致的策略更難被發現；修改這些規則也需要重新部署應用程式程式碼。以程式碼撰寫的策略並不必然是失敗即放行（fail-open）。

### 獨立管理的策略

服務仍然是 PEP，但會請 PDP 評估與業務程式碼分開管理的策略。PDP 可以是內嵌的、本機的或遠端的；集中的策略所有權並不要求只有單一的集中執行環境。

![Centralized service-level authorization](../assets/Centralized_Service_Level_Authorization.png)

當多個服務需要一致的規則與共同的審查流程時，請使用這種分離方式。提供已驗證的主體（subject）情境與具權威性的資源屬性，在存取資源之前執行所回傳的決策，若沒有有效的決策可用就拒絕該操作。如何讓輸入保持最新請參考[策略與資料分發](Authorization_Policy_And_Data_Distribution_Cheat_Sheet.md)，如何執行結果請參考[決策與輸出處理](Authorization_Decisions_And_Output_Handling_Cheat_Sheet.md)。

## 閘道與代理伺服器的執行

閘道可以在轉送請求之前執行較粗略的存取規則。服務本機的代理伺服器（proxy）可以對單一服務的呼叫做類似的檢查。[Envoy 的外部授權過濾器](https://www.envoyproxy.io/docs/envoy/v1.36.9/configuration/http/http_filters/ext_authz_filter)示範了如何委派給 PDP，並記載了授權之後路由變更可能使先前的檢查失效。

![Edge-level authorization](../assets/Edge_Level_Authorization_Classic.png)

請把完整涵蓋所有流量視為部署上的要求，而不是閘道自動具備的特性。要驗證被允許的呼叫者、限制對服務的直接存取，並涵蓋內部呼叫與其他替代端點。當代理伺服器缺乏必要的情境時，物件層級與業務特定的檢查要保留在服務中。若在檢查之後實際的資源或動作有所改變，必須重新評估授權。

### 傳遞授權情境

閘道可以附上經過簽章的情境，描述已驗證的主體或授權決策，供下游使用。

![Gateway authorization with propagated context](../assets/Edge_Level_Authorization_Modern.png)

下游服務必須驗證受信任的簽發者、完整性、受眾（audience）、到期時間，以及該情境是否適用於實際的請求。拒絕缺少必要情境的直接呼叫。在填入受信任的標頭之前，先移除用戶端自行提供的副本。單靠簽章既無法防止繞過，也不能授權存取不同的資源、租戶或動作；請遵循 [JWT 驗證指引](https://www.rfc-editor.org/rfc/rfc8725#section-3)，並保留服務層級的執行。

## PDP 的部署與失效行為

部署方式的選擇應獨立於存取控制模型。例如，[OPA 支援 HTTP、函式庫與 WebAssembly 整合](https://www.openpolicyagent.org/docs/integration)；產品名稱並不代表只有單一種部署模式或特定的存取控制標準。

| 部署方式 | 安全效益 | 必要的控制措施 |
|------------|------------------|------------------|
| 內嵌函式庫 | 不需連線到遠端 PDP 也能持續評估 | 保持策略與資料為最新；驗證每個進入點都有執行 |
| 本機 sidecar 或常駐程式 | 在服務附近共用決策實作 | 限制其 API 並處理程序失效；僅靠位置接近並不能建立信任 |
| 遠端服務 | 共用評估與集中的策略管理 | 驗證並授權 PEP、保護回應，且在沒有有效決策時拒絕 |

所有模式都依賴其所使用的策略與資料。擁有過期撤銷資料的本機 PDP 仍可能錯誤地允許存取。請記錄決策及其執行情形，並附上足夠的策略／版本情境以便調查差異，同時不要洩漏敏感屬性。

請將 PDP 的錯誤與逾時設定為拒絕受保護的操作。[Envoy 的失效模式設定](https://www.envoyproxy.io/docs/envoy/v1.39.0/api-v3/extensions/filters/http/ext_authz/v3/ext_authz.proto)讓這個選擇變得明確：在授權失敗時允許請求會繞過該控制。先前已載入的策略，只有在符合[策略與資料分發](Authorization_Policy_And_Data_Distribution_Cheat_Sheet.md#freshness-and-outages)所述的新鮮度要求時，才可繼續用於評估。

隨著系統成長，建議採用服務層級的執行，並搭配共用且經過獨立審查的策略。可加入閘道檢查以便及早拒絕與控制流量；並驗證在閘道、策略來源或 PDP 無法使用時，受保護的操作仍然被涵蓋。

## 參考資料

- [OpenID AuthZEN Authorization API 1.0](https://openid.net/specs/authorization-api-1_0.html)
- [OPA 整合文件](https://www.openpolicyagent.org/docs/integration)
- [Envoy 外部授權的安全考量](https://www.envoyproxy.io/docs/envoy/v1.36.9/configuration/http/http_filters/ext_authz_filter#security-considerations)
