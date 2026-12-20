# FastAPI 安全 Cheat Sheet

## 簡介

FastAPI 是使用非同步伺服器閘道介面（ASGI）的 Python 網頁框架。本 Cheat Sheet 以 [FastAPI 安全文件](https://fastapi.tiangolo.com/tutorial/security/)為基礎，涵蓋驗證相依項、輸入與輸出模型，以及部署控制。

一般的 API 控制請參閱 [REST 安全 Cheat Sheet](REST_Security_Cheat_Sheet.md)。

程式碼片段用來說明個別的控制，並非完整的應用程式。它們假設已有一個現成的 FastAPI 應用程式，以及應用程式專屬的使用者與持久化函式；請依你的應用程式調整並測試。

## 相依性注入與存取控制

使用 FastAPI 的相依性注入系統（透過 `Depends()`）來一致地強制執行驗證與授權。缺少或不足的相依項，可能讓敏感操作被未經授權的使用者存取。請參閱 [FastAPI 相依項教學](https://fastapi.tiangolo.com/tutorial/dependencies/)。

### OAuth2PasswordBearer 不會驗證權杖

輔助類別 `OAuth2PasswordBearer` 會檢查授權機制，並從 `Authorization` 標頭中擷取 bearer 權杖。它**不會驗證權杖或其簽章**。驗證相依項必須在回傳使用者之前驗證權杖，並拒絕無效的憑證。請參閱 [OAuth2PasswordBearer 參考文件](https://fastapi.tiangolo.com/reference/security/#fastapi.security.OAuth2PasswordBearer)。

### 限定授權相依項的範圍

僅有驗證並不足以授權某個操作。需要較高權限的端點（例如管理員任務），還必須檢查使用者的權限。在此範例中，`get_current_user` 是一個會拒絕無效憑證的驗證相依項。

```python
from fastapi import Depends, HTTPException, status

async def get_admin_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation not permitted"
        )
    return current_user

@app.post("/admin/settings")
def update_settings(admin: User = Depends(get_admin_user)):
    return {"status": "success"}
```

### 路由器層級的預設拒絕

將驗證相依項套用到整個 `APIRouter`，讓該路由器中新增的端點都繼承這項檢查。這只涵蓋該路由器的路由；敏感操作仍然需要權限檢查。

```python
from fastapi import APIRouter, Depends

# Enforce authentication for all routes registered under this router by default
router = APIRouter(
    prefix="/items",
    dependencies=[Depends(get_current_user)]
)
```

## 安全的驗證與 JWT 實作

使用 JSON Web Token（JWT）時，開發者要負責權杖驗證與金鑰管理。[FastAPI 的 OAuth2 與 JWT 教學](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)示範了如何使用 PyJWT 進行驗證。

### 密碼學函式庫的選擇

- **使用 PyJWT：** 將權杖驗證交給函式庫處理，而不是自行撰寫解析或密碼學邏輯。請依 [PyJWT 解碼 API](https://pyjwt.readthedocs.io/en/latest/api.html#jwt.decode) 設定驗證。

### 關鍵宣告的驗證

- **驗證必要的宣告：** 驗證簽章，並要求驗證權杖具備 `exp`（到期時間）、`iss`（簽發者）與 `aud`（受眾）。在 PyJWT 中，使用 `options={"require": ["exp", "iss", "aud"]}`，並提供預期的 `issuer` 與 `audience`。要求某個宣告只是檢查它是否存在；請保持對應的驗證為啟用狀態。當 `nbf`（不早於）存在時要驗證它，若你的權杖規範要求，則必須具備它。
- **明確指定演算法：** 在解碼時設定預期的演算法，例如對以該演算法簽發的權杖使用 `algorithms=["HS256"]`。不要從權杖標頭推導可接受的演算法。
- **撤銷與重放：** 到期時間界定了權杖的生命週期。檢查撤銷封鎖清單可以拒絕已撤銷的權杖，但被竊取且仍有效的 bearer 權杖仍然可以被重複使用。到期與撤銷之外的控制，請參閱 [JWT 重放保護指引](../cheatsheets/JSON_Web_Token_Cheat_Sheet.md#replay-protection)。

### 儲存在 Cookie 中的更新權杖

- **Cookie 屬性：** 若將更新權杖（refresh token）存放在 cookie 中，請設定 `HttpOnly`、`Secure`，並在與你的驗證流程相容時設定 `SameSite=Lax` 或 `Strict`。`HttpOnly` 可防止 JavaScript 讀取該 cookie；但無法阻止被注入的指令碼發出已驗證的請求。
- **CSRF 緩解措施：** 瀏覽器會自動附帶 cookie，因而帶來跨站請求偽造（CSRF）風險。請以 [CSRF 防範 Cheat Sheet](../cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md) 中的防禦措施（例如經過驗證的 CSRF 權杖）保護更新端點與其他會改變狀態的端點。將 `SameSite` 視為縱深防禦。

### 簽章金鑰管理

絕不要寫死簽章機密，也不要在正式環境中提供預設的開發用金鑰。請從部署所管理的機密儲存中提供金鑰；優先使用掛載的機密檔案或從機密管理工具取得，只有在無法使用更安全的注入方式時才使用環境變數。Pydantic Settings 可以讀取由部署提供的設定。含有機密的本機 `.env` 檔案不要放進版本控制。佈建與輪替請遵循[機密管理 Cheat Sheet](../cheatsheets/Secrets_Management_Cheat_Sheet.md)。

## Pydantic 驗證與輸入強化

Pydantic 結構描述（schema）會驗證資料，但無法取代授權檢查，也無法防止注入漏洞。請參閱 [Pydantic 模型文件](https://docs.pydantic.dev/latest/concepts/models/)。

### 拒絕無法辨識的欄位

預設情況下，Pydantic 會忽略未宣告的輸入欄位。當 API 應該拒絕含有這類欄位的請求、而不是忽略它們時，請使用 `extra="forbid"`：

```python
from pydantic import BaseModel, ConfigDict

class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str
    password: str
```

### 防止大量賦值

使用獨立且受限的輸入結構描述（`UserCreate`、`UserUpdate`），排除像 `is_admin` 或 `id` 這類由伺服器控制的欄位。只持久化已驗證且允許的欄位，而不是原始的請求字典。`extra="forbid"` 無法阻止客戶端設定你已在輸入結構描述中宣告的敏感欄位。請參閱[大量賦值 Cheat Sheet](../cheatsheets/Mass_Assignment_Cheat_Sheet.md)。

### 防止敏感資料外洩

在路徑裝飾器中明確指定 `response_model`，以過濾資料庫物件，並從回應中排除敏感欄位（例如 `password_hash`）。請參閱 [FastAPI 回應模型文件](https://fastapi.tiangolo.com/tutorial/response-model/)。

```python
class UserResponse(BaseModel):
    username: str

@app.post("/users", response_model=UserResponse)
def create_user(user: UserCreate):
    # Application function must hash the password before storing it.
    return save_user_to_db(user)
```

### 嚴格型別

Pydantic 可以把輸入值轉換成所宣告的型別，例如把 `"123"` 轉成 `int` 欄位的 `123`。當安全決策需要精確的輸入型別時，請使用 `StrictInt` 與 `StrictBool` 等嚴格型別，以拒絕非預期的轉換。

### 注入的對策

輸入驗證無法防止 SQL 注入。請使用參數化查詢，包括透過會綁定參數的物件關聯對映（ORM）API。絕不要用帶有使用者輸入的字串格式化來組出原始 SQL 查詢。請參閱 [SQL 注入防範 Cheat Sheet](../cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.md)。

## 跨來源資源共享（CORS）設定

不正確的 CORS 設定，可能讓私有的 API 回應在使用者的瀏覽器中暴露給不受信任的網站。CORS 無法取代端點授權，也無法限制非瀏覽器的客戶端。請參閱 [FastAPI CORS 文件](https://fastapi.tiangolo.com/tutorial/cors/)。

### 嚴格的 CORS 設定

- **明確指定來源：** 使用 `allow_credentials=True` 時，請在 `allow_origins` 中明確列出受信任的來源。不要將帶憑證的請求與 `allow_origins=["*"]` 合用。
- **限制標頭與方法：** 將 `allow_methods` 與 `allow_headers` 限制為你的客戶端應用程式實際使用的動詞與標頭。
- 完整的 CORS 設計模式，請參考 [OWASP HTML5 安全 Cheat Sheet](../cheatsheets/HTML5_Security_Cheat_Sheet.md)。

## OpenAPI 與 Swagger UI 的暴露

FastAPI 在 `/docs` 與 `/redoc` 提供互動式文件，並在 `/openapi.json` 提供結構描述。請決定這些資訊是否應該公開。[條件式 OpenAPI 指引](https://fastapi.tiangolo.com/how-to/conditional-openapi/#about-security-apis-and-docs)說明了為什麼隱藏文件並不能保護 API 操作本身。

### 在正式環境強化文件

若文件屬於私有，請同時限制對文件頁面與結構描述的存取，或使用 `FastAPI(openapi_url=None)` 將其停用。這可以防止透過這些路由洩漏資訊；授權仍然必須保護每一個 API 操作。

## 非同步事件迴圈與背景任務

阻塞工作程序（worker）的事件迴圈，會使它無法處理其他請求，造成阻斷服務（DoS）風險。請參閱 [FastAPI 非同步教學](https://fastapi.tiangolo.com/async/)。

### 事件迴圈阻塞

- 在 `async def` 路由中使用非同步的資料庫與網路客戶端。對於同步函式庫，請使用 `def` 路由或相依項，FastAPI 會在執行緒池中執行它們。直接在 `async def` 內呼叫的一般輔助函式，不會自動被移到該執行緒池。
- 將耗用大量 CPU 或長時間執行的工作移到獨立的工作系統，例如 Celery。`BackgroundTasks` 仍然在應用程式處理程序內執行；請參閱[背景任務的注意事項](https://fastapi.tiangolo.com/tutorial/background-tasks/#caveat)。

## 例外處理與資訊洩漏

控制哪些錯誤細節會傳到客戶端與記錄中。FastAPI 支援[自訂例外處理器](https://fastapi.tiangolo.com/tutorial/handling-errors/#override-request-validation-exceptions)，可用來清理驗證回應。

### 驗證錯誤洩漏

請求驗證錯誤可能包含所提交的值與自訂的錯誤細節。避免將密碼或權杖反映到回應中，或記錄到日誌裡。在 `RequestValidationError` 處理器中，只回傳安全的欄位位置與錯誤描述，必要時則回傳通用訊息。不要回傳 `str(exc)` 或整個請求本文；這些可能包含敏感輸入或內部脈絡。

## 檔案上傳安全

FastAPI 會將 multipart 上傳解析為 `UploadFile` 物件，較大的檔案會暫存到磁碟的臨時儲存空間。請參閱 [UploadFile 文件](https://fastapi.tiangolo.com/tutorial/request-files/#uploadfile)。

### 上傳保護

- **在解析前限制酬載大小：** 在反向代理或閘道上設定請求本文大小上限，例如 Nginx 的 [`client_max_body_size`](https://nginx.org/en/docs/http/ngx_http_core_module.html#client_max_body_size)。確保客戶端無法繞過該層。FastAPI 會[在執行相依項之前先解析表單](https://github.com/fastapi/fastapi/blob/28a206107302ee20ce6a9a876d05a258c1c8d328/fastapi/routing.py#L438-L502)；在相依項或端點中檢查 `UploadFile.size`，並無法防範解析期間已消耗的資源。
- **將中繼資料視為不受信任：** 不要直接把 `UploadFile.filename` 當作儲存路徑，也不要把 `content_type` 當作檔案類型的證明。請套用[檔案上傳 Cheat Sheet](../cheatsheets/File_Upload_Cheat_Sheet.md) 中的檔名、內容驗證與儲存控制。

## 速率限制

套用請求限制，以減少對敏感或高成本端點的濫用。

### 緩解選項

- 使用專用函式庫（例如 [slowapi](https://github.com/laurentS/slowapi)），在程式碼中實作各路由專屬的速率限制。
- 有多個工作程序或副本時，請使用共用的計數器儲存（例如 Redis），使限制跨實例生效，而不是在各處理程序中各自獨立計算。
- 在反向代理（Nginx、HAProxy）或 API 閘道層實作速率限制。

## ASGI 伺服器強化

明確設定 ASGI 伺服器對代理的信任，讓客戶端無法利用轉發標頭偽造客戶端位址或請求協定。請參閱 [Uvicorn HTTP 設定](https://uvicorn.dev/settings/#http)。

### 部署設定

- **限制代理轉發：** 將 `--forwarded-allow-ips` 設為受信任的反向代理位址，並設定這些代理覆寫不受信任的轉發標頭。避免使用 `--forwarded-allow-ips="*"`，那會信任每一個連線的客戶端。若不需要處理代理標頭，請以 `--no-proxy-headers` 停用。
- **停用 Server 標頭：** 使用 `--no-server-header` 來抑制 Uvicorn 預設的 `Server` 標頭。這只移除了一個識別用標頭；無法防止其他形式的伺服器指紋辨識。

## 參考資料

- [FastAPI：相依項](https://fastapi.tiangolo.com/tutorial/dependencies/)
- [FastAPI：使用 JWT 權杖的 OAuth2](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
