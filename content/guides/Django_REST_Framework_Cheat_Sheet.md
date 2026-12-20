---
title_zh: Django REST Framework 安全
category: frameworks
level: 中級
summary: 用 DRF 做 API 時，預設設定太寬鬆，要逐項收緊權限、欄位與限流。
---

## 一句話重點

DRF 預設人人可存取，上線前必須改掉預設權限並明確列出可用欄位。

## 白話解釋

Django REST Framework（DRF）是用 Python 做 API 的常用工具。它像一間剛蓋好的房子：門鎖預設是「不上鎖」。原文特別指出，`DEFAULT_PERMISSION_CLASSES` 預設是 `AllowAny`，意思是除非你改掉，否則每個 API 端點任何人都能呼叫；限流（throttle）預設是空的，分頁預設也沒開，資料一多就可能被拿來癱瘓伺服器。

原文用「OWASP API 安全 Top 10（2019 版）」的順序逐項說明：物件層級授權、驗證、資料過度暴露、資源與限流、功能層級授權、批量賦值（Mass Assignment）、設定錯誤、注入、資產管理、記錄與監控。從最上面的風險開始處理，投入的時間最划算。

攻擊者可能做的事包括：換個 ID 就看到別人的資料、利用序列化器把不該公開的欄位一起吐出來、送一個多餘欄位就改掉自己的角色。

## 核心觀念

- **改掉預設權限**：在 `REST_FRAMEWORK` 設定 `DEFAULT_PERMISSION_CLASSES`，只有公開端點才用 `AllowAny`，也不要隨意覆寫單一 view 的 `permission_classes`。
- **物件層級檢查**：覆寫 `get_object()` 時，一定要呼叫 `check_object_permissions(request, obj)`。
- **序列化器明確列欄位**：`ModelSerializer` 用 `Meta.fields` 白名單，避免 `exclude` 與 `fields = "__all__"`；唯讀欄位用 `read_only_fields`。這些不能取代授權檢查。
- **限流不是萬靈丹**：DRF 內建限流並非防暴力破解或 DoS 的安全機制，快取操作非原子，併發時可能超量；要在反向代理或 API 閘道也做限制。
- **正式環境設定**：`DEBUG` 與 `DEBUG_PROPAGATE_EXCEPTIONS` 設 False、`SECRET_KEY` 用隨機值且不寫死、關掉不需要的 HTTP 動詞。
- **防注入**：用參數化查詢，不要把使用者輸入放進 `raw()`、`extra()`、`cursor.execute()`；YAML 用 `SafeLoader`，不載入使用者提供的 pickle。
- **記錄與監控**：記錄驗證失敗、拒絕存取、輸入驗證錯誤，但不要記錄密碼、權杖與個資。
- **依賴更新**：建立定期更新與緊急更新的流程。

## 實際例子

情境：一個訂單 API 用 `fields = "__all__"`，後來資料表新增了 `is_admin` 之類的欄位，API 就自動把它公開，客戶端甚至能改它。

```python
# ❌ 不安全
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = "__all__"

# ✅ 安全：明確列出，且敏感欄位唯讀
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "name", "email", "role"]
        read_only_fields = ["id", "role"]
```

設定面也要改：

```python
# ✅ 預設要求登入
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}
```

## 自我檢查清單

- [ ] `DEFAULT_PERMISSION_CLASSES` 是否已不再是 `AllowAny`？
- [ ] 每個覆寫 `get_object()` 的地方是否都有 `check_object_permissions`？
- [ ] 所有序列化器是否都用 `fields` 白名單，沒有 `__all__` 或 `exclude`？
- [ ] 是否設定了限流與分頁，且在閘道層也有限制？
- [ ] 正式環境 `DEBUG` 是否關閉、`SECRET_KEY` 是否來自環境變數或密鑰管理服務？
- [ ] 程式裡有沒有把使用者輸入放進 `raw()`、`eval()`、`yaml.load()`？
- [ ] 是否有 API 主機與版本的清單（資產管理）？
- [ ] 日誌是否涵蓋失敗登入與拒絕存取，且不含密碼與權杖？

## 常見誤解

- **誤解**：DRF 有內建限流，就不用擔心暴力破解。
  **事實**：原文明說內建限流不是防暴力破解或 DoS 的安全防線，還需要代理或閘道層的控制。
- **誤解**：序列化器設了唯讀欄位，就等於做了授權。
  **事實**：欄位控制不能取代對該操作的授權檢查。

## 延伸閱讀

- [Django 安全](Django_Security_Cheat_Sheet.md)
- [批量賦值](Mass_Assignment_Cheat_Sheet.md)
- [阻斷服務防禦](Denial_of_Service_Cheat_Sheet.md)
- [機密管理](Secrets_Management_Cheat_Sheet.md)
