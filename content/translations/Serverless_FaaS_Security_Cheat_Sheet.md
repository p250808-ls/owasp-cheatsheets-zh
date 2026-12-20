# Serverless / FaaS Security Cheat Sheet

## 簡介

無伺服器運算（Serverless，即函式即服務 Functions as a Service — FaaS）平台，例如 AWS Lambda、Azure Functions 與 Google Cloud Functions，簡化了應用程式的開發與擴展。
然而，其執行模型（在受管環境中執行、短暫存在、由事件驅動的函式）與傳統架構相比，帶來了獨特的安全風險。

本 Cheat Sheet 提供保護無伺服器應用程式、並將攻擊面降到最低的最佳實務。

## 主要風險

- 函式權限過大（過寬的 IAM 角色、`*` 政策）。
- 未經驗證的事件輸入（API Gateway、S3、Pub/Sub、IoT）。
- 冷啟動（cold start）資料外洩（持久化狀態、旁路計時）。
- 函式鏈結濫用（被入侵的函式呼叫其他函式）。
- 共用環境風險（多租戶外洩、`/tmp` 重複使用）。
- 程式碼或平台設定中寫死的密碼與金鑰。
- 過度的網路存取。

## 最佳實務

### 1. 最小權限原則

- 為每個函式指派最少的 IAM 權限。
- 每個函式使用獨立的角色（避免共用高權限角色）。
- 將資料庫／API 金鑰的範圍限縮到所需的最小操作集合。

**不良的 IAM 政策（範圍太廣）：**

```json
{
  "Effect": "Allow",
  "Action": "*",
  "Resource": "*"
}
```

**良好的 IAM 政策（已限縮範圍）：**

```json
{
  "Effect": "Allow",
  "Action": ["dynamodb:GetItem", "dynamodb:PutItem"],
  "Resource": "arn:aws:dynamodb:us-east-1:123456789012:table/Orders"
}
```

### 2. 環境隔離

- 除非必要（例如對外網際網路存取），否則停用預設的網路存取。
- 將函式放在私有子網路（private subnet）中，並控管對外流量（egress）。
- 將敏感函式（例如付款、驗證）與一般用途函式隔離。
- 以嚴格的邊界區分正式（production）與測試（staging）環境。

**AWS Lambda VPC 設定（限制性）：**

```yaml
VpcConfig:
  SubnetIds:
    - subnet-123456
  SecurityGroupIds:
    - sg-restrict-outbound
```

### 3. 安全的函式呼叫

- 對所有觸發來源（API Gateway、Pub/Sub、S3、IoT）強制執行驗證與授權。
- 以簽章權杖或工作負載身分（workload identity）驗證函式之間的呼叫。
- 套用速率限制與節流，以減輕 DoS 與濫用。

**API Gateway 授權器範例（JWT 驗證）：**

```json
{
  "Type": "JWT",
  "IdentitySource": "$request.header.Authorization",
  "Issuer": "https://secure-idp.example.com/",
  "Audience": "my-api-client"
}
```

### 4. 事件資料驗證

- 將所有事件承載（payload）視為不受信任的輸入。
- 套用嚴格的輸入驗證與清理（長度、型別、格式）。
- 防範常見的注入攻擊（SQLi、XSS、JSON 注入、反序列化）。
- 在處理之前移除不必要的欄位與中繼資料。

範例：Lambda 的 Python 輸入驗證

```python
import json
import re

def lambda_handler(event, context):
    body = json.loads(event["body"])
    email = body.get("email", "")

    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return {"statusCode": 400, "body": "Invalid email"}

    # process safely
    return {"statusCode": 200, "body": "OK"}
```

### 5. 冷啟動與執行環境安全

- 不要假設函式的執行期環境在每次呼叫之間都是乾淨的。
- 避免把密碼或暫時性的敏感資料存放在全域／靜態變數中。
- 防範旁路洩漏（計時差異、/tmp 中殘留的檔案）。
- 對於敏感的工作負載，若平台支援，請強制使用一次性的執行環境。

**不良：**

```python
# Secret stays in global variable across invocations
SECRET_KEY = "hardcoded-secret"
```

**良好：**

```python
import os
from my_secrets_lib import get_secret

def lambda_handler(event, context):
    secret = get_secret("db-password")  # fetch fresh each time
    ...
```

### 6. 密碼與金鑰管理

關於密碼與金鑰的生命週期控制，請參閱 [Secrets Management Cheat Sheet](Secrets_Management_Cheat_Sheet.md)。

- 在執行期從保險庫（vault）或快取擴充功能取得密碼與金鑰，而不是從平台層級的函式設定（例如 Lambda 環境變數）取得。
- 使用臨時性憑證（STS、工作負載身分聯邦）。
- 自動輪替密碼與金鑰。

**AWS Lambda 取得密碼（透過 Parameters and Secrets Extension 的 Python 範例）：**

**注意：** 請確認已為你的函式加入並啟用 AWS Lambda Parameters and Secrets Extension（例如作為 Lambda layer）。否則 `http://localhost:2773` 將無法使用，對它的請求會失敗。

```python
import os
import json
import urllib.request
import urllib.parse

def get_secret(secret_name):
    """
    Retrieves a secret using the AWS Lambda Extension local endpoint.
    This method is faster and more cost-effective due to local caching.
    """
    # The extension provides a local HTTP endpoint on port 2773
    encoded_name = urllib.parse.quote_plus(secret_name)

    secrets_extension_endpoint = (
        f"http://localhost:2773/secretsmanager/get?secretId={encoded_name}"
    )

    # Authenticate using the identity token provided by the Lambda environment.
    # Fail fast if the token is missing to avoid confusing 4xx errors.
    session_token = os.environ.get("AWS_SESSION_TOKEN")
    if not session_token:
        raise RuntimeError(
            "Missing AWS_SESSION_TOKEN required for "
            "Parameters and Secrets Extension authentication."
        )

    headers = {
        "X-Aws-Parameters-Secrets-Token": session_token
    }

    request = urllib.request.Request(
        secrets_extension_endpoint,
        headers=headers,
        method="GET"
    )

    with urllib.request.urlopen(request, timeout=3) as response:
        if response.status != 200:
            raise Exception(
                f"Error retrieving secret: {response.read().decode('utf-8')}"
            )

        response_json = json.loads(response.read())
        secret_string = response_json["SecretString"]

        return json.loads(secret_string)
```

### 7. 監控與日誌記錄

- 使用集中式日誌（CloudWatch、Azure Monitor、GCP Logging）。
- 遮蔽密碼與金鑰以及個人識別資訊（PII）。

範例：遮蔽欄位

```python
import logging

def log_event(event):
    safe_event = {k: ("***" if "password" in k else v) for k,v in event.items()}
    logging.info(safe_event)
```

### 8. 供應鏈安全

- 掃描相依套件（`npm audit`、`pip-audit`、`safety`）。
- 使用最精簡的部署套件。
- 請遵循[程式碼簽署指引](Software_Supply_Chain_Security_Cheat_Sheet.md#enforce-code-signing)，為部署套件簽署，並在部署前依據核准的發布者驗證簽章。單靠檢查碼（checksum）無法驗證發布者身分。

對於 AWS Lambda，請使用[程式碼簽署設定](https://docs.aws.amazon.com/lambda/latest/dg/configuration-codesigning.html)，設定允許的簽署設定檔，並將 `UntrustedArtifactOnDeployment` 設為 `Enforce`；預設的 `Warn` 設定會允許未通過到期、發布者或撤銷檢查的部署。加入到已啟用程式碼簽署之函式的 layer，也必須由允許的設定檔簽署。

## 該做與不該做

**該做**：

- 對每個函式強制執行最小權限。
- 驗證所有事件輸入。
- 從保險庫取得密碼與金鑰，而非平台設定。
- 限制網路對外流量。
- 監控函式呼叫與日誌。

**不該做**：

- 在程式碼或設定中寫死密碼與金鑰。
- 假設每次呼叫之間的執行環境都是乾淨的。
- 給予 `*` IAM 權限。
- 把敏感資料留在 `/tmp` 或全域變數中。
- 盲目信任事件來源。

## 參考資料

- [AWS Lambda: Best practices](https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html)
- [Azure Functions: Security concepts](https://learn.microsoft.com/en-us/azure/azure-functions/security-concepts)
- [Google Cloud Run: Security](https://docs.cloud.google.com/run/docs/securing/security)
