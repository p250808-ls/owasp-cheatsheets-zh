---
title_zh: FastAPI 安全
category: frameworks
level: 中級
summary: 用 FastAPI 做 API 時，如何做好授權、JWT、輸入驗證、CORS 與部署設定。
---

## 一句話重點

用依賴注入統一做驗證與授權，用 Pydantic 嚴格管資料進出。

## 白話解釋

FastAPI 是用 Python 做 API 的熱門框架，寫起來快，但「快」也意味著很多安全決定要你自己下。原文用一句話提醒最常見的誤會：`OAuth2PasswordBearer` 只是幫你從標頭取出權杖，它不驗證權杖的真假。如果你沒自己驗證簽章，任何人隨便塞一串文字進去，程式可能就當作登入成功。

另一個常被忽略的是授權：登入只代表「你是誰」，不代表「你能做什麼」。像管理員專用功能，必須另外檢查權限。攻擊者可能利用多餘欄位把自己升為管理員、拿別人的資料、塞過大的上傳檔案耗盡資源，或利用阻塞的非同步函式拖垮服務。

## 核心觀念

- **依賴注入做存取控制**：用 `Depends()` 一致套用驗證；在整個 `APIRouter` 加上驗證依賴，達成預設拒絕。
- **JWT 要自己負責驗證**：用 PyJWT，要求 `exp`、`iss`、`aud`，明確指定演算法，不要從權杖標頭決定。
- **Cookie 中的 Refresh Token**：設 `HttpOnly`、`Secure`、`SameSite`，並防 CSRF。
- **簽章金鑰**：不要寫死，來自密鑰管理或掛載的密鑰檔。
- **Pydantic 輸入**：用 `extra="forbid"` 拒絕多餘欄位；輸入與輸出使用不同模型，防批量賦值；用 `response_model` 過濾敏感欄位；需要時使用嚴格型別。
- **注入防護**：輸入驗證不能防 SQL 注入，要用參數化查詢。
- **CORS**：使用憑證時明確列出來源，不要用 `*`；CORS 不能取代授權。
- **文件頁面**：`/docs`、`/openapi.json` 在正式環境要限制或關閉，但隱藏文件不等於保護 API。
- **非同步與背景工作**：不要在 `async def` 中呼叫阻塞函式；重工作交給 Celery 等獨立系統。
- **錯誤、上傳、限流、ASGI 伺服器**：不回傳驗證錯誤的敏感內容；在代理層限制上傳大小；用 slowapi 或共享計數器限流；正確設定 `--forwarded-allow-ips`。

## 實際例子

情境：`/admin/settings` 只檢查有沒有登入，一般使用者也能改系統設定。原文的做法是新增一個管理員依賴：

```python
# ✅ 先驗證，再檢查權限
async def get_admin_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Operation not permitted")
    return current_user
```

批量賦值的情境：註冊 API 直接把請求內容存入資料庫，攻擊者多送 `"is_admin": true`。

```python
# ✅ 輸入模型只開放安全欄位並拒絕多餘欄位
class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str
    password: str
```

## 自我檢查清單

- [ ] 驗證依賴是否真的驗證了權杖，而不只是取出？
- [ ] 管理類端點是否有額外的權限檢查？
- [ ] JWT 是否要求 `exp`、`iss`、`aud`，並明確指定演算法？
- [ ] 簽章金鑰是否沒有寫在程式碼或預設值裡？
- [ ] 輸入與輸出模型是否分開，並設定 `response_model`？
- [ ] CORS 是否使用明確來源，而非 `*` 搭配憑證？
- [ ] 正式環境的 `/docs`、`/openapi.json` 是否已限制或關閉？
- [ ] 上傳大小是否在代理層限制，檔名是否不被直接當儲存路徑？

## 常見誤解

- **誤解**：用了 `OAuth2PasswordBearer`，權杖就被驗證過了。
  **事實**：它只檢查格式並取出權杖，驗證要自己做。
- **誤解**：Pydantic 驗證通過就不會有注入問題。
  **事實**：Pydantic 不能取代授權，也不能防止 SQL 注入。
- **誤解**：關掉 `/docs`，API 就安全了。
  **事實**：隱藏文件並不保護操作本身，授權仍必須保護每一個端點。

## 延伸閱讀

- [REST 安全](REST_Security_Cheat_Sheet.md)
- [JSON Web Token](JSON_Web_Token_Cheat_Sheet.md)
- [批量賦值](Mass_Assignment_Cheat_Sheet.md)
- [檔案上傳](File_Upload_Cheat_Sheet.md)
- [CORS 安全](CORS_Security_Cheat_Sheet.md)
