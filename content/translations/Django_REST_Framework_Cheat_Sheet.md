# Django REST Framework（DRF）Cheat Sheet

## 簡介

本 Cheat Sheet 為開發者提供 Django REST Framework 的資安建議。它是一組基本指引，適合需要保護應用程式基本面向的 Django REST 開發者。

關於不安全的反序列化與序列化器（serializer）欄位選擇的原始分析，請參閱 [Django REST Framework (DRF) Secure Code Guidelines](https://openaccess.uoc.edu/handle/10609/147246) 的 4.4.1.12 與 4.4.1.18 節。

## Django 中的 view 是什麼？

Django 中的 view 是一個 Python 類別或函式，在收到網頁請求後會回傳網頁回應。該回應可以是單純的 HTTP、HTML 範本，或是把使用者導向另一個頁面的 HTTP 重新導向請求。

## 設定

要設定 Django REST Framework（DRF），你需要存取命名空間 REST_FRAMEWORK。通常你會在 settings.py 檔案中找到這個命名空間。從資安角度來看，最相關的項目有：

### DEFAULT_AUTHENTICATION_CLASSES

一份驗證類別的清單，預設用來透過存取 request.user 或 request.auth 屬性，判定是哪位使用者通過了驗證。這些類別是 'rest_framework.authentication.SessionAuthentication'（工作階段驗證）與 'rest_framework.authentication.BasicAuthentication'（基本驗證）。

### DEFAULT_PERMISSION_CLASSES

一份權限類別的清單，定義了 Django 在 view 能被存取之前所檢查的預設權限組合。由於預設值是 'rest_framework.permissions.AllowAny'，這表示**除非更改預設的權限類別，否則預設情況下每個人都能存取每個 view。**

### DEFAULT_THROTTLE_CLASSES

一份節流（throttle）類別的清單，決定在 view 開始時預設要檢查的節流組合。**預設情況下沒有任何節流，因為預設的類別是空的。**

### DEFAULT_PAGINATION_CLASS

用於 queryset 分頁的預設類別。**在 Django 中，分頁預設是停用的。** 沒有適當的分頁，若資料量很大，就可能發生阻斷服務（DoS）問題或攻擊。

## OWASP API Security Top 10（2019 版）

[OWASP API Security Top 10](https://owasp.org/www-project-api-security/) 是由 [Open Worldwide Application Security Project (OWASP)](https://owasp.org/) 制定的、API 最關鍵資安風險的清單。它的目的是協助組織找出並排定其 API 最重大風險的優先順序，以便實施適當的控制措施來降低這些風險。

本節採用 2019 版的 API Security Top 10。保護你的網頁 API 的最佳方式，是從最上面的威脅（下方的 A1）開始，一路往下處理。這能確保花在資安上的任何時間都用得最有效，因為你會先涵蓋最主要的威脅。看完 Top 10 之後，通常建議再評估其他威脅，或進行專業的滲透測試。

### API1:2019 損壞的物件層級授權（Broken Object Level Authorization）

使用物件層級權限時，你應該使用方法 `.check_object_permissions(request, obj)`，確保使用者可以存取該物件。

範例：

```python
def get_object(self):
    obj = get_object_or_404(self.get_queryset(), pk=self.kwargs["pk"])
    self.check_object_permissions(self.request, obj)
    return obj
```

不要覆寫（override）方法 `get_object()` 卻不檢查該請求是否應該有權存取該物件。

### API2:2019 損壞的使用者驗證（Broken User Authentication）

要預防損壞的使用者驗證，請使用設定值 DEFAULT_AUTHENTICATION_CLASSES 並搭配適合你專案的正確類別，且每個非公開的 API 端點都要有驗證。除非你對變更有把握並了解其影響，否則不要覆寫類別型 view（變數 `authentication_classes`）或函式型 view（裝飾器 `authentication_classes`）上的驗證類別。

### API3:2019 過度的資料暴露（Excessive Data Exposure）

要預防這個問題，只顯示所需的最少量資訊。務必檢視序列化器以及你所顯示的資訊。如果序列化器繼承自 ModelSerializer，不要使用 exclude 這個 Meta 屬性。

### API4:2019 缺乏資源與速率限制（Lack of Resources & Rate Limiting）

依據應用程式的使用政策設定 `DEFAULT_THROTTLE_CLASSES` 與 `DEFAULT_THROTTLE_RATES`，並檢視任何針對個別 view 的覆寫。DRF 明確警告，其[內建節流並不是對抗暴力破解或阻斷服務攻擊的資安防禦](https://www.django-rest-framework.org/api-guide/throttling/)。它的快取操作是非原子性（non-atomic）的，因此並行的請求可能超出所設定的限制。

除了在應用程式中，也要在反向代理（reverse proxy）或 API 閘道強制執行濫用控制。套用請求大小與資源限制；分層防禦請參閱 [Denial of Service Cheat Sheet](Denial_of_Service_Cheat_Sheet.md)。

### API5:2019 損壞的功能層級授權（Broken Function Level Authorization）

要阻止這個問題，請更改 DEFAULT_PERMISSION_CLASSES 的預設值（`'rest_framework.permissions.AllowAny'`）。使用設定值 DEFAULT_PERMISSION_CLASSES 並搭配適合你專案的正確類別。

除了公開的 API 端點之外，不要使用 `rest_framework.permissions.AllowAny`；除非你對變更有把握並了解其影響，否則也不要覆寫類別型 view（變數 `permission_classes`）或函式型 view（裝飾器 `permission_classes`）上的授權類別。

### API6:2019 大量賦值（Mass Assignment）

對於 DRF API，請在 `ModelSerializer.Meta.fields` 中明確以允許清單列出欄位；避免使用 `Meta.exclude` 與 `fields = "__all__"`，它們可能會暴露新加入的模型欄位。請遵循[序列化器欄位選擇指引](https://www.django-rest-framework.org/api-guide/serializers/#specifying-which-fields-to-include)。用戶端可以讀取但不得修改的欄位，應該設為[唯讀](https://www.django-rest-framework.org/api-guide/serializers/#specifying-read-only-fields)：對自動產生的欄位使用 `Meta.read_only_fields`，對明確宣告的欄位則使用 `read_only=True`。這些序列化器控制措施並不能取代針對所請求操作的授權檢查。

### API7:2019 資安設定錯誤（Security Misconfiguration）

要阻止這個問題，你必須有一套可重複的強化流程，能快速且輕鬆地部署出妥善鎖定的環境。要有自動化流程，持續評估所有環境中組態與設定的有效性。

**不要使用預設密碼。把 Django 設定 `DEBUG` 與 `DEBUG_PROPAGATE_EXCEPTIONS` 設為 False。確保 API 只能透過指定的 HTTP 動詞（verb）存取，其他所有 HTTP 動詞都應該停用。把 `SECRET_KEY` 設為隨機值，且絕不要把機密寫死（hardcode）在程式碼中。**

**務必驗證、過濾並清理所有用戶端提供的資料，或來自整合系統的其他資料。**

### API8:2019 注入（Injection）

#### SQL 注入（SQLi）

**要預防這個問題，請使用參數化查詢。** 使用 `raw()`、`extra()` 與自訂 SQL（透過 `cursor.execute()`）這類危險方法時要小心。不要把使用者輸入加進危險方法（`raw()`、`extra()`、`cursor.execute()`）中。

#### 遠端程式碼執行（RCE）

要阻止這個問題，對 YAML 檔案請使用 `Loader=yaml.SafeLoader`。不要使用方法 `load()` 載入使用者可控制的 YAML 檔案。

此外，不要把使用者輸入加進危險方法（`eval()`、`exec()` 與 `execfile()`），也不要載入使用者可控制的 pickle 檔案，這包括 pandas 的方法 `pandas.read_pickle()`。

### API9:2019 不當的資產管理（Improper Assets Management）

要預防這個問題，請建立所有 API 主機的清冊。在這份清冊中，記錄每台主機的重要面向。重點放在 API 版本與 API 環境（例如 production、staging、test、development），並判定誰應該有該主機的網路存取權（例如公開、內部、合作夥伴）。務必記錄 API 的所有面向，例如驗證、錯誤、重新導向、速率限制、跨來源資源共用（CORS）政策與端點，包括它們的參數、請求與回應。

### API10:2019 記錄與監控不足（Insufficient Logging & Monitoring）

要具備適當的記錄與監控能力，請做到以下幾點：

--記錄所有失敗的驗證嘗試、遭拒絕的存取與輸入驗證錯誤，並附上足夠的使用者情境，以便辨識可疑或惡意的帳號。

--以適合日誌管理方案取用的格式建立日誌，並包含足夠的細節以辨識惡意行為者。

--把日誌當作敏感資料處理，並確保其在靜態與傳輸中的完整性。

--設定監控系統，持續監控基礎設施、網路與 API 的運作。

--使用資安資訊與事件管理（SIEM）系統，彙整並管理 API 堆疊與各主機所有元件的日誌。

--設定自訂儀表板與警示，讓可疑活動能更早被偵測並回應。

--建立有效的監控與警示，使可疑活動能被及時偵測並回應。

不要：

--記錄像 Log.Error("Error was thrown"); 這類泛用的錯誤訊息；應改為記錄堆疊追蹤（stack trace）、錯誤訊息，以及引發該錯誤的使用者 ID。

--記錄敏感資料，例如使用者的密碼、API 權杖或個人識別資訊（PII）。

## 其他資安風險

以下是 OWASP API Security Top 10 中未討論到的 API 資安風險清單。

### 商業邏輯錯誤

要留意可能導致資安漏洞的商業邏輯錯誤。由於商業邏輯錯誤很難甚至不可能用自動化工具偵測，預防商業邏輯資安錯誤的最佳方式是使用威脅模型、進行資安設計審查、進行程式碼審查、結對程式設計，以及撰寫單元測試。

### 機密管理

**機密絕不應該寫死在程式碼中。最佳實務是使用機密管理工具（Secret Manager）。** 更多資訊請參閱 OWASP [Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)

## 更新 Django 與 DRF，並建立更新相依套件的流程

所有應用程式都有相依套件，而這些相依套件可能有漏洞。一個好的做法是稽核你的專案所使用的相依套件。一般來說，擁有更新相依套件的流程很重要。一個範例流程可以定義三種觸發更新回應的機制：

--每月／每季對相依套件進行一般性的更新。

--每週考量重要的資安漏洞，並可能觸發更新。

--在特殊（EXCEPTIONAL）情況下，可能需要套用緊急更新。

Django 資安團隊提供了關於 [Django 如何揭露資安問題](https://docs.djangoproject.com/en/stable/internals/security/#how-django-discloses-security-issues)的資訊。

在考慮使用某個函式庫時，請考量該函式庫的「資安健康度」。它多久更新一次？有沒有已知漏洞？社群是否活躍？等等。有些工具可以協助這項工作（例如 [Snyk Advisor](https://snyk.io/advisor/python)）

## SAST 工具

有幾個優秀的 Python 開源靜態分析資安工具值得考慮，包括：

Bandit – [Bandit](https://bandit.readthedocs.io/en/latest/) 是一個設計用來找出 Python 常見資安問題的工具。Bandit 會處理每個檔案、為其建立抽象語法樹（AST），並對 AST 節點執行適當的外掛。Bandit 掃描完所有檔案後會產生報告。Bandit 最初是在 OpenStack Security Project 中開發，之後轉移到 PyCQA。

Semgrep – [Semgrep](https://semgrep.dev/) 是一個快速、開源的靜態分析引擎，用於找出錯誤、偵測第三方相依套件中的漏洞，以及落實程式碼標準。由「Return To Corporation」（通常稱為 r2c）與開源貢獻者開發。它依據規則運作，規則可以專注於資安、語言最佳實務或其他事項。建立規則很容易，而且 semgrep 非常強大。針對 Django 有 29 條規則。

PyCharm Security – [Pycharm-security](https://pycharm-security.readthedocs.io/en/latest/index.html) 是 PyCharm 或安裝了 Python 外掛的 JetBrains IDE 的外掛。這個外掛會檢查 Python 程式碼中常見的資安漏洞並建議修正方式。它也可以從 Docker 容器中執行。它約有 40 項檢查，其中一些是 Django 專屬的。

## 參考資料

- [Security in Django](https://docs.djangoproject.com/en/stable/topics/security/)
- [Django REST framework permissions](https://www.django-rest-framework.org/api-guide/permissions/)
- [Django REST framework settings](https://www.django-rest-framework.org/api-guide/settings/)
