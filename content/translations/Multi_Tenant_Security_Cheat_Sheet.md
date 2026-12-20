# 多租戶應用程式安全 Cheat Sheet

## 簡介

多租戶（multi-tenant）應用程式以共用的基礎設施、程式碼庫，以及通常也共用的資料庫，同時服務多個客戶（租戶）。這種架構是現代 SaaS 平台的基礎，能提供成本效益並簡化營運。

然而，多租戶帶來了嚴重的資安挑戰：單一漏洞就可能暴露所有租戶的資料，設定錯誤可能讓資料跨越租戶邊界洩漏，資源爭用則可能影響可用性。

本 Cheat Sheet 提供保護多租戶應用程式、確保租戶隔離，以及防範跨租戶攻擊的最佳實務。

## 主要風險

基本的存取控制請使用 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md)。

- **跨租戶資料洩漏（Cross-Tenant Data Leakage）**：因漏洞或設定錯誤，讓某個租戶的資料暴露給另一個租戶。
- **租戶冒充（Tenant Impersonation）**：攻擊者取得另一個租戶的情境或資源。
- **租戶隔離失效（Broken Tenant Isolation）**：在資料庫、快取、儲存或運算層的分離不足。
- **不安全的直接物件參照（Insecure Direct Object References，IDOR）**：透過操弄租戶／資源 ID 來存取資源。
- **吵鬧鄰居攻擊（Noisy Neighbor Attacks）**：某個租戶耗盡共用資源，影響其他租戶（DoS）。
- **跨租戶的權限提升（Privilege Escalation Across Tenants）**：利用管理功能存取其他租戶。
- **租戶情境注入（Tenant Context Injection）**：操弄請求、權杖或標頭中的租戶識別碼。
- **共用資源汙染（Shared Resource Poisoning）**：快取投毒、佇列注入或儲存汙染，影響其他租戶。
- **不安全的租戶加入／退出流程（Insecure Tenant Onboarding/Offboarding）**：佈建不完整、未授權的殘留存取權，或超出政策的保留期限。
- **稽核與合規缺口（Audit & Compliance Gaps）**：針對法規要求，缺乏足夠的租戶專屬日誌。

## 最佳實務

### 1. 租戶識別與情境管理

- 對於租戶範圍的操作，在請求生命週期的早期（中介層／攔截器）就建立租戶情境。
- 選擇與其暴露風險相稱的識別碼。不透明的隨機識別碼可以減少被列舉的機會，但它們不是授權控制。
- 把用戶端提供的租戶識別碼只當作選擇器（selector）。驗證已通過驗證的主體（principal）是否有權在所選的租戶中行動。
- 把租戶情境綁定到經伺服器驗證的身分，以及目前的租戶成員資格或服務授權。
- 把經伺服器驗證的租戶情境，傳遞給需要它來做租戶敏感決策或可觀測性的元件；不要讓下游元件以未經驗證的輸入取代它。
- 查詢參數化可以防止注入，但無法強制執行租戶隔離；仍然需要租戶授權與租戶範圍的查詢。

<details>
<summary>範例說明：建立經驗證的租戶情境</summary>

```python
from contextvars import ContextVar

# ContextVar stores per-context values; the finally block restores the previous value.
# Tenant-sensitive consumers must reject a missing context, never run an unscoped query.
current_tenant = ContextVar("current_tenant", default=None)

async def tenant_context_middleware(request, call_next):
    # Client-supplied headers (e.g., X-Tenant-ID) are untrusted selectors, not verified context.
    # Obtain tenant identity and principal from server-verified authentication claims.
    # A verified claim may select the tenant, but authorization still depends on issuer
    # guarantees or checking current tenant membership for the authenticated principal.
    claims = getattr(request.state, "verified_claims", None)
    if not claims or "tenant_id" not in claims:
        # Fail closed if verified tenant authentication context is missing
        return JSONResponse(status_code=401, content={"error": "Missing verified tenant context"})

    tenant_id = claims["tenant_id"]
    principal_id = claims["sub"]

    membership = await tenant_service.get_active_membership(principal_id, tenant_id)
    if not membership:
        # Fail closed if the principal is not authorized for the tenant
        return JSONResponse(status_code=403, content={"error": "Tenant access denied"})

    # Bind verified context to request-scoped storage
    token = current_tenant.set({
        "tenant_id": tenant_id,
        "user_id": principal_id,
        "roles": membership.roles,
    })
    try:
        return await call_next(request)
    finally:
        # Reliably reset context to prevent leakage across requests or reused workers
        current_tenant.reset(token)
```

</details>

### 2. 資料庫隔離策略

請依據資安需求、合規需求與營運複雜度，選擇隔離策略：

| 策略 | 可能的邊界 | 條件與取捨 |
|----------|--------------------|---------------------------|
| 獨立資料庫（Separate Databases） | 資料庫與憑證邊界 | 在憑證、網路存取、管理途徑與備份都被隔離時很強；營運成本較高 |
| 獨立 Schema（Separate Schemas） | 命名空間與資料庫角色邊界 | 需要嚴謹的授權（grant）、角色分離、`search_path` 處理與資料庫遷移 |
| 共用資料表（列層級，Shared Tables） | 政策與資料列邊界 | 需要可強制執行的租戶擁有權、對已分類的租戶擁有資料表涵蓋政策、受限的請求角色，以及負向路徑測試 |
| 混合式（Hybrid） | 依工作負載或方案層級而異 | 記錄並測試每個資料類別所使用的邊界 |

<details>
<summary>列層級安全性（Row-Level Security）實作（PostgreSQL）</summary>

```sql
-- Enable RLS on tenant tables
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;

-- Create policy that restricts access to current tenant
CREATE POLICY tenant_isolation_policy ON orders
    FOR ALL
    USING (tenant_id = current_setting('app.current_tenant')::uuid);

CREATE POLICY tenant_isolation_policy ON customers
    FOR ALL
    USING (tenant_id = current_setting('app.current_tenant')::uuid);

-- Force RLS for table owners (not superusers or BYPASSRLS roles)
ALTER TABLE orders FORCE ROW LEVEL SECURITY;
ALTER TABLE customers FORCE ROW LEVEL SECURITY;
```

</details>

#### 租戶範圍的請求路徑不可使用會繞過 RLS 的角色

`FORCE ROW LEVEL SECURITY` 會把政策套用到資料表擁有者身上。它不會限制超級使用者（superuser）或具有 `BYPASSRLS` 屬性的角色；PostgreSQL 記載了[兩者永遠都會繞過列層級安全性](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)。

- 以最小權限的角色連線一般的應用程式請求路徑，該角色既不是超級使用者，也不是 `BYPASSRLS` 角色。
- 把特權連線保留給資料庫遷移與明確授權的管理工作。
- 不要透過特權連線處理一般租戶範圍的請求。特權工作必須明確授權並限制其租戶集合或跨租戶操作，因為 RLS 不會做這件事。
- 檢查已部署的請求角色，而不只是原始碼控管設定中所宣告的角色。PostgreSQL 在 [`pg_roles`](https://www.postgresql.org/docs/current/view-pg-roles.html) 中提供 `rolsuper` 與 `rolbypassrls`。

#### 將租戶情境限定在交易範圍內

範例中的政策依賴 `current_setting('app.current_tenant')`。因為它省略了可選的 `missing_ok => true` 引數，所以當該設定不存在時，PostgreSQL 會引發錯誤，而不是回傳 `NULL`；這是刻意採用失敗即封閉（fail-closed）的選擇。[`current_setting` 文件](https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-ADMIN-SET)說明了這兩種行為。

一般的 `SET` 在其交易提交後，會持續到工作階段結束，而 [`SET LOCAL` 只持續到目前的交易結束](https://www.postgresql.org/docs/current/sql-set.html)。因此，當應用程式或連線池在沒有重設的情況下重複使用資料庫工作階段時，工作階段範圍的租戶狀態可能被下一個請求繼承。

- 開始一個交易，使用 `SET LOCAL` 設定租戶情境，或呼叫 `set_config('app.current_tenant', tenant_id, true)`，然後在同一個交易中執行依賴該設定的查詢。`true` 引數使 [`set_config` 僅限交易內有效](https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-ADMIN-SET)。
- 為每個交易重新建立租戶情境。絕不要假設剛借出的連線已有正確的設定。
- 當租戶情境缺失或無效時採取失敗即封閉；不要退回到不受範圍限制的查詢。
- 在把連線歸還連線池之前，先提交或回滾。

#### ORM 層級的租戶過濾

SQLAlchemy [棄用了 `QueryEvents.before_compile`](https://docs.sqlalchemy.org/en/20/orm/events.html#sqlalchemy.orm.QueryEvents.before_compile)，因為它無法涵蓋 ORM 層級的屬性與關聯載入。目前[建議的模式](https://docs.sqlalchemy.org/en/20/orm/queryguide/api.html#sqlalchemy.orm.with_loader_criteria)是結合 `SessionEvents.do_orm_execute` 與 `with_loader_criteria`，讓條件傳遞到所對應實體出現的各處，包括積極（eager）與延遲（lazy）的關聯載入。

ORM 層級的過濾是縱深防禦，而不是完整的租戶隔離邊界。SQLAlchemy 文件中的 handler 只會把條件加到 ORM 的 `SELECT` 陳述式，而且只在它所註冊的 session 上有效。[`do_orm_execute`](https://docs.sqlalchemy.org/en/20/orm/events.html#sqlalchemy.orm.SessionEvents.do_orm_execute) 不會在 flush 寫入或 Core 連線時執行，而透過 session 執行的原始 SQL 與 Core 陳述式也不會得到租戶條件。請在 `before_flush` 監聽器中，從經驗證的租戶情境設定或驗證 `tenant_id`，對原始 SQL 與批次陳述式加上明確的租戶謂詞（predicate），並在可能時，把資料庫政策與受限角色作為最後的邊界。

#### 驗證租戶隔離

請透過應用程式所使用的同一個角色、連線路徑與連線池模式來測試隔離。特權的測試連線可能讓正確的政策看起來像是壞掉，而從未演練已部署請求角色的測試，則可能漏掉繞過的情形。

- **測試授權矩陣。** 對每個受 RLS 保護的資料表，證明預期的跨租戶操作會被拒絕，且預期的同租戶操作會成功。在刻意設計共用或平台管理的地方，測試那條確切被允許的路徑，並證明它不會授予更廣的存取權。
- **探索涵蓋範圍。** 從 schema 或明確的分類推導出預期的租戶範圍資料表清單，然後與 PostgreSQL 的 [`pg_class.relrowsecurity` 與 `relforcerowsecurity`](https://www.postgresql.org/docs/current/catalog-pg-class.html) 以及 [`pg_policies`](https://www.postgresql.org/docs/current/view-pg-policies.html) 視圖比對。當新資料表沒有分類、RLS 被停用，或預期的政策不存在時，就讓測試失敗。
- **斷言請求角色。** 在已部署的環境中，如果請求路徑的角色設有 `rolsuper` 或 `rolbypassrls`，就讓設定測試失敗。
- **演練連線重複使用。** 對兩個租戶，在重複使用的連線上執行請求，並證明第二個請求無法觀察到第一個請求的租戶情境。

手動維護的資料表清單可能會漂移：讓新資料表沒有啟用 RLS 的同一個疏漏，也可能讓該資料表被排除在測試之外。優先採用由 schema 推導的探索方式，或為 schema 變更設置把關，使每個新資料表都必須被分類為租戶範圍、刻意共用，或以其他方式隔離。

### 3. 防止跨租戶資料存取（IDOR 防護）

- 對每個租戶範圍的資源，驗證已通過驗證的主體能在該資源所屬的租戶中行動。
- 當擁有權是租戶專屬時，在查詢或授權政策中包含租戶範圍。複合鍵（`tenant_id` + `resource_id`）是其中一種選擇，不是通用的要求。
- 在每條租戶擁有的存取路徑都會經過的邊界上強制執行授權。在架構支援的情況下，把資料層的檢查作為縱深防禦加入。
- 把不透明或隨機的識別碼視為對抗列舉的縱深防禦，而不是授權的替代品。
- 依照 [OWASP Insecure Direct Object Reference Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.html) 套用物件層級的存取控制檢查。

<details>
<summary>範例說明：租戶範圍的資源查詢</summary>

```python
# verified_tenant_id comes from the server-verified tenant context (see section 1), never from request input
# Architectures using separate schemas, databases, or RLS enforce this boundary at the data layer
document = (
    db.query(Document)
    .filter(
        Document.id == document_id,
        Document.tenant_id == verified_tenant_id,
    )
    .first()
)
if not document:
    # Return 404 rather than 403 so the response does not reveal that the object exists in another tenant
    raise HTTPException(status_code=404, detail="Document not found")

# Tenant scoping is necessary but not sufficient: also check the caller's permission on this object (owner, role or ACL)
```

</details>

### 4. 快取與工作階段隔離

- 把每個快取的值分類為全域、租戶範圍或使用者範圍。
- 在其值或授權會因租戶而異的每個快取鍵中，都包含租戶識別碼。把租戶範圍的資料存放在全域或未分區的鍵下，會有跨租戶洩漏的風險，尤其是在使用者識別碼於不同租戶間發生衝突時。
- 為刻意共用的項目指定明確的全域命名空間，並記錄它們為何可以安全共用。只有在資料確實完全相同，且可安全地在所有租戶之間共用時，全域快取才是適當的。
- 納入會改變結果的每個其他屬性，例如使用者、語系、功能組合或權限版本。
- 在讀取受保護的快取值之前，先對請求授權；快取鍵的分隔並不能取代授權。
- 對需要更強實體隔離的租戶，使用獨立的快取執行個體。
- 依據新鮮度與授權風險選擇 TTL 與失效行為。不可變、有版本的全域項目可能不需要過期。

<details>
<summary>範例說明：範圍化的快取鍵與授權</summary>

```python
# Authorize the request before reading protected cache entries;
# cache-key separation does not replace authorization.
tenant_id = require_authenticated_tenant()
authorize_user_access(tenant_id, user_id)

# Tenant-scoped key includes tenant identity and user scope
user_cache_key = f"tenant:{tenant_id}:user-preferences:{user_id}"
user_preferences = cache.get(user_cache_key)

# Global keys are reserved for data genuinely identical and safe to share across all tenants
global_cache_key = f"global:country-codes:{version}"
country_codes = cache.get(global_cache_key)
```

</details>

### 5. API、非同步工作與資源控制

#### API 安全與速率限制

- 當租戶共用容量或配額時，除了任何必要的全域、端點、使用者或 IP 限制之外，也把租戶身分納入作為速率限制的一個維度。
- HTTP 邊界上的速率限制，並不會約束每一種共用資源。在租戶負載可能影響其他租戶的地方，對相關的瓶頸套用具租戶感知的限制或排程，例如並行工作、佇列中的訊息、資料庫連線、扇出（fan-out）、CPU 或記憶體。保留全域的安全限制，並在風險或服務承諾足以證明營運成本合理時，隔離工作程序或資源池。[AWS SaaS Lens](https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/pe-selection.html) 把擴展、節流與選擇性的資源隔離，描述為互補的吵鬧鄰居控制措施。
- 依據容量、濫用風險、合約配額與服務層級，而不是任意寫死的值，來選擇租戶的配額與限制。在適用時，支援適當的時間窗與突發（burst）控制。
- 當限制必須跨多個應用程式執行個體適用時，使用具原子更新的共用計數器。
- 以適當的方式傳達節流，例如在適用時回傳 HTTP 429 與 `Retry-After` 標頭。
- 對每個租戶範圍的 API 請求驗證經伺服器驗證的租戶情境，並只在需要租戶情境的路由上掛載具租戶感知的中介層。公開或全域的端點不需要人為的租戶情境。
- 把 API 憑證綁定到明確的租戶集合、環境與權限範圍。刻意跨租戶的服務身分必須另外授權，並遵循最小權限。
- 在需要 B2B 請求簽章時，視情況把簽章綁定到與安全相關的請求情境，例如租戶選擇、目標對象、方法、路徑、本文摘要與到期時間。

#### 具租戶感知的非同步工作

把非同步工作分類為全域、租戶範圍或明確跨租戶。共用的佇列或主題（topic）本身並不是租戶隔離的邊界。[Microsoft 的多租戶訊息傳遞指引](https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/approaches/messaging)說明了共用與專用訊息基礎設施之間的取捨，以及在基礎設施共用時，由應用程式強制執行隔離的必要性。

- 對於租戶範圍的工作，從已驗證的生產者推導出租戶情境，並透過受信任的代理（broker）路由、已驗證的中繼資料，或受完整性保護的 payload 把它綁定到訊息。不要讓未經驗證的訊息欄位取代生產者所獲授權的範圍。
- 在消費者端，驗證生產者或代理路徑、重新建立租戶情境，並授權該操作與目標資源。當延遲執行可能讓原本的決策過時，要重新檢查有時效性的成員資格或權限。
- 當資料或效果因租戶而異時，要為冪等性與去重鍵、重試狀態、死信存取，以及每租戶的順序設定範圍。全域工作與已授權的跨租戶工作，應使用明確的身分與範圍，而不是捏造的租戶。
- 當共用的工作程序群或代理容易受到吵鬧鄰居的負載影響時，套用具租戶感知的佇列深度、並行與吞吐量控制；並保留全服務層級的限制，以因應總量耗盡。

### 6. 檔案儲存與 Blob 隔離

- 把儲存的物件分類為全域、租戶範圍或使用者範圍。把刻意共用的資產放在明確的全域命名空間。
- 以具租戶感知的物件鍵、儲存貯體（bucket）、帳號，或可強制執行的儲存政策，對租戶範圍的物件進行分區。單靠物件命名或前綴並不是授權邊界。
- 除了物件路徑驗證之外，也要依據允許清單的標準格式驗證租戶識別碼。拒絕絕對路徑、`..` 穿越元件，以及可能逃出租戶命名空間的路徑分隔符號技巧。
- 在上傳或下載物件、刪除它，或產生簽署 URL 之前，授權確切的租戶、物件與操作。
- 在適當時驗證物件的擁有權；不要信任用戶端提供的租戶中繼資料作為授權證明。
- 把簽署 URL 限制在所需的物件與操作，並搭配適當的到期與撤銷模型。當授權已在簽署之前完成時，租戶識別碼不必出現在 URL 中。
- 確保租戶刪除只針對該租戶的物件。使用精確的租戶前綴邊界，例如 `tenants/acme/` 而不是 `tenants/acme`，因為後者也可能匹配到 `tenants/acme-west/`。
- 在套用保留與刪除政策時，要考量物件版本、複本與備份。
- 當風險或合規模型要求時，使用租戶專屬的加密金鑰；在強制執行存取情境的前提下，共用的受管理金鑰也可能是適當的。

### 7. 租戶加入與退出的安全

- 以隔離的資源實作安全的租戶佈建。把加入流程視為全有或全無的操作：若某個步驟失敗，就移除部分建立的資源並記錄失敗。
- 在需要時，為每個租戶產生唯一的加密金鑰。
- 使用密碼學安全的隨機產生器，以及至少 128 位元的熵（entropy）來產生租戶 API 憑證。每個憑證只回傳一次，並且只儲存其雜湊，絕不儲存明文值。對於高熵的隨機金鑰，像 SHA-256 這樣經核准的雜湊函式就足夠，如 [NIST SP 800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html#lookupver) 對查詢型密鑰（look-up secrets）所允許的。它無法保護低熵或使用者自選的密鑰；那些請依照 [Password Storage Cheat Sheet](Password_Storage_Cheat_Sheet.md) 儲存。
- 對租戶資料所在的每個地方套用有文件記載的保留與刪除政策：作用中的儲存區、快取、物件版本、複本、匯出檔、備份與加密金鑰。限制對因法律原因而保留的紀錄的存取。
- 在退出流程中，把租戶置於拒絕新操作的狀態，然後撤銷所有作用中的工作階段、API 金鑰與其他租戶範圍的憑證。
- 當保留政策允許刪除時，移除租戶的作用中資料、快取資料與儲存的物件。只有在以該金鑰加密的每一份副本（包括備份、複本與法律保全下的紀錄）都已過了其保留期限之後，才刪除租戶的加密金鑰，除非你有意連那些副本也一併銷毀。
- 維護佈建與取消佈建的稽核軌跡，包括失敗與部分完成的操作。
- 在合約、法規或產品政策要求時，提供租戶資料匯出。

#### 租戶備份還原

共用的備份可能包含多個租戶的資料。若要從共用資料庫針對單一租戶復原，請如 [Azure 的多租戶儲存指引](https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/approaches/storage-data)所述，還原到獨立的資源，並選擇性地復原目標租戶的資料。

- 針對目標租戶授權操作人員，並記錄來源備份、目標、原因與結果。
- 在把紀錄或物件複製到正式的租戶範圍之前，先檢查租戶擁有權。不要讓租戶的操作人員存取共用的備份。
- 重新套用目前的存取與保留規則；備份中可能含有舊的成員資格，或不應該再被存取的資料。
- 以兩個租戶測試備份：復原其中一個租戶，驗證另一個租戶的紀錄與物件不存在，並拒絕未授權行為者的還原請求。

### 8. 記錄、監控與稽核

- 在租戶範圍的資安與稽核事件中，包含經伺服器驗證的租戶情境，並在可取得時記錄已驗證的行為者（使用者或服務身分）。對於沒有行為者的事件，不要求必須有已驗證的行為者；全域的基礎設施事件可能沒有租戶。
- 當讀取存取強制執行租戶範圍時，集中式的稽核儲存區是可以接受的。跨租戶的稽核讀取與寫入需要明確的平台授權。
- 區分租戶稽核讀取者與平台稽核員。租戶管理員的權限不得授予平台範圍的稽核存取權。
- 透過資料庫權限或儲存控制（例如一次寫入多次讀取（WORM））強制執行僅附加（append-only）的稽核行為，而不是單靠應用程式層級的方法。
- 使用防竄改（tamper-evident）機制來偵測對已儲存稽核紀錄的修改；竄改偵測是辨識修改，而不是防止修改。
- 監控被拒絕或非預期的跨租戶存取嘗試，但不要把明確授權的平台操作視為違規。
- 對租戶隔離控制措施的失效，以及反覆出現的可疑拒絕模式發出警示。
- 明確地把機密排除在日誌之外，並盡量減少敏感的租戶資料。對於確實需要保留的敏感欄位，依據適用的政策遮蔽或以其他方式保護。
- 對每個稽核資料類別套用有文件記載的存取與保留政策。
- 依照 [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) 設定收集、保護與保留。

## 應做與不應做的事

**應該做：**

- 從經伺服器驗證的身分，以及目前的成員資格或服務授權，推導出租戶情境。
- 對每個租戶範圍的資源，使用適合資料與威脅模型、可強制執行的隔離邊界。
- 每當資料或授權因租戶而異時，在查詢、快取鍵與儲存邊界中包含租戶範圍。
- 在每條租戶擁有的存取路徑都會經過的邊界上，強制執行租戶擁有權。
- 把跨租戶操作限制在明確授權、最小權限的身分；並稽核每一次操作。
- 當風險或合規模型要求密碼學隔離時，使用獨立的加密金鑰。

**不應該做：**

- 把來自用戶端標頭或請求參數的租戶 ID 視為授權證明；它們是需要伺服器端驗證的選擇器。
- 依賴識別碼的複雜度或隱匿性來防止跨租戶存取；務必明確強制執行授權。
- 允許一般租戶擁有的請求路徑執行不受範圍限制的查詢；任何跨租戶的管理路徑都應明確、另外授權，並且可稽核。
- 在沒有可強制執行的租戶關聯或隔離邊界的情況下儲存租戶擁有的資料。
- 因為某項服務是內部的，或請求來自受信任的網路，就跳過授權。
- 讓租戶範圍的憑證能存取其他租戶。明確跨租戶的服務憑證需要它們自己的最小權限範圍與控制措施。

## 參考資料

- [AWS SaaS Lens: Tenant Isolation](https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/tenant-isolation.html)
- [PostgreSQL: Row Security Policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [Microsoft: Messaging in Multitenant Solutions](https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/approaches/messaging)
