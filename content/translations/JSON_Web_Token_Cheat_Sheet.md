# JSON Web Token Cheat Sheet

## 簡介

本 cheat sheet 提供在使用 JSON Web Token（JWT）時，預防常見安全問題的提示。

[**JSON Web Token**](https://datatracker.ietf.org/doc/html/rfc7519)（JWT）是用來承載資訊（**宣告，claims**）的安全權杖，這些資訊通常與使用者、應用程式等（**主體，subject**）有關。JWT 可以提供宣告的真實性（**已簽署的 JWT**）及／或宣告的機密性（**已加密的 JWT**）。此外，JWT 定義了[標準宣告](https://www.iana.org/assignments/jwt/jwt.xhtml)。

JWT 被廣泛用於各種應用，例如：

- 在 [OpenID Connect](https://openid.net/specs/openid-connect-core-1_0.html) 中，[ID 權杖](https://openid.net/specs/openid-connect-core-1_0.html#IDToken)是用來代表已連線使用者的身分與屬性的 JWT。
- 在 [OAuth 2](https://datatracker.ietf.org/doc/html/rfc6749) 中，用來取得受保護資源存取權的存取權杖[可以是 JWT](https://datatracker.ietf.org/doc/html/rfc9068)。
- JWT 常被建議用於「無狀態」的使用者工作階段。然而，這種用法是不被認同的。
- [DPoP Proof JWT](https://datatracker.ietf.org/doc/html/rfc9449#name-dpop-proof-jwts) 可用來證明持有某個私密金鑰。
- 在 [SPIFFE](https://spiffe.io/) 中，[JWT-SVID](https://github.com/spiffe/spiffe/blob/main/standards/JWT-SVID.md) 可用來驗證工作負載（workload）。

在其最常見的形式（已簽署的 JWT）中，這些資訊由產生它的應用程式（**簽發者，issuer**）使用簽章加以保護，以確保它沒有被竄改。這個簽章可防止攻擊者（例如惡意的用戶端或使用者）偽造權杖，或修改既有權杖中的宣告，例如將使用者角色從一般使用者改成管理員，或更改用戶端的登入。JWT 可以被視為有關使用者、應用程式等的受保護身分證或憑證。應用程式（**出示者，presenter**）向消費端應用程式（**受眾，audience**）出示該權杖，受眾可以驗證權杖的真實性與有效性，並依據這些宣告做出決策或採取行動。

JWT 也可以提供宣告的機密性（已加密的 JWT）。加密本身在 [權杖機密性與 JWE](#token-confidentiality-and-jwe) 中只會簡要介紹，但本 cheat sheet 的許多面向也同樣適用於已加密的 JWT。

## 權杖結構

已簽署的 JWT 具有下列結構：

```
{base64url(json(header))}.{base64url(json(claims))}.{base64url(signature)}
```

已簽署的 JWT 中包含下列元素：

- **受保護標頭（Protected Header）：** JWT 標頭包含有關權杖的一些資訊，例如權杖的類型（IANA 媒體類型）以及用來保護權杖的密碼學演算法。
- **宣告（Claims）：** JWT 的內容是一份宣告清單（通常是關於主體的）。標準宣告清單請見 [JWT IANA Registry](https://www.iana.org/assignments/jwt/jwt.xhtml)。
- **簽章（Signature）：** JWT 中的簽章可以是公開金鑰數位簽章（使用公開／私密金鑰對），也可以是 MAC（使用共享秘密）。簽章同時保護受保護標頭與宣告。

### 範例

例如，下列範例（[取自 JWT.IO](https://jwt.io/#token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOnRydWUsImlhdCI6MTUxNjIzOTAyMn0.KMUFsIDTnFmyG3nMiGM6H9FNFUROf3wh7SmqJp-QV30)）：

```text
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOnRydWUsImlhdCI6MTUxNjIzOTAyMn0.KMUFsIDTnFmyG3nMiGM6H9FNFUROf3wh7SmqJp-QV30
```

第一部分（[**受保護標頭**](https://datatracker.ietf.org/doc/html/rfc7515#section-4)）可解碼為：

```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

第二部分（[**宣告**](https://datatracker.ietf.org/doc/html/rfc7519#section-4)）可解碼為：

```json
{
  "sub": "1234567890",
  "name": "John Doe",
  "admin": true,
  "iat": 1516239022
}
```

最後一部分（**簽章**）保證標頭與宣告兩者的真實性，視 `alg` 標頭值而定，使用公開／私密金鑰對（數位簽章）或共享秘密（MAC）。以我們的範例而言，其計算方式為：

```javascript
base64url(
    HMACSHA256(
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
        + "."
        + "eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOnRydWUsImlhdCI6MTUxNjIzOTAyMn0",
        key
    )
)
```

## 使用 JWT 的考量

### 不使用 JWT

在使用 JWT 解決你的問題之前，你應該考慮在你的使用情境中它們是否真的有必要。

JWT 常被建議用於「無狀態」的使用者工作階段。然而，如果你將 JWT 用於使用者工作階段，你需要有管理工作階段失效的解決方案。這可以透過已撤銷之工作階段／權杖的拒絕清單（deny list）來達成。如果你的應用程式實作了這樣的拒絕清單，使用者工作階段就不再是完全無狀態的，這可能會抵銷無狀態工作階段的好處。你可能會想考慮使用一般的工作階段系統，並遵循專門的[工作階段管理 cheat sheet](Session_Management_Cheat_Sheet.md) 中的建議。

### 公開金鑰簽章 vs. MAC

已簽署的 JWT 可以使用數位簽章或 MAC 來驗證：

- **使用數位簽章時，** 權杖的簽發者使用其私密金鑰產生簽章。權杖的受眾可以使用相關聯的公開金鑰來驗證權杖的真實性。私密金鑰只能由簽發者知道，而公開金鑰則可以是公開的。
- **使用 MAC 時，** 簽發者與受眾之間共享一個共享秘密。簽發者使用*同一個*共享秘密產生權杖，而受眾使用它來驗證權杖的真實性。

兩種做法在憑證的管理方式上有所不同。

使用數位簽章時：

- 簽發者可以將同一把公開金鑰重複用於許多不同的受眾。
- 權杖的受眾只需要公開資訊就能驗證權杖的真實性，這消除了受眾洩漏秘密的風險。
- 因為公開金鑰不需要保密，它可以輕易地被分發（例如發布在公開的 HTTPS URI）。
- 這也讓金鑰輪替更簡單。
- 針對簽發者與驗證者，規劃[簽章演算法的變更](#public-key-signatures)。

使用 MAC 時：

- 每一組（簽發者、受眾）都必須使用不同的秘密。例如，如果同一個秘密被重複用於不同的受眾，其中一個受眾就能偽造權杖（冒充簽發者）。
- 秘密金鑰顯然不得發布在公開的 HTTPS URI。必須找到某種秘密分發與輪替的解決方案。
- MAC 比數位簽章快得多（但這在實務上通常可以忽略）。

在下列情況下，使用 MAC 可能是有意義的：

- 權杖的簽發者是該權杖唯一的受眾。即使在這種情況下，使用數位簽章在秘密輪替／分發上可能還更容易。
- 權杖的簽發者就是受眾。在這種情況下，沒有秘密輪替／分發的問題。

### 公開金鑰簽章

| 簽章方案      | 識別碼                      | 類型         | 狀態
|-----------------------|---------------------------------|--------------|---------
| EdDSA | EdDSA, Ed448, Ed25519 | 傳統 | 不建議。被本系列列為棄用；請見 [PQC 遷移指引](Post_Quantum_Cryptography_Cheat_Sheet.md#stage-2-prioritize-migration-work)。
| ECDSA | ES256 | 傳統 | 不建議。P-256 被視為已被破解；請立即替換。
| ECDSA | ES384, ES512 | 傳統 | 在需要傳統互通性的情況下，優先使用 ES384。
| RSASSA-PSS            | PS256, PS384, PS512             | 傳統  | 傳統的備援方案
| RSASSA-PKCS1-v1_5     | RS256, RS384, RS512             | 傳統  | 不建議
| ML-DSA | ML-DSA-44, ML-DSA-65, ML-DSA-87 | 後量子 | 已在 [RFC 9964](https://www.rfc-editor.org/rfc/rfc9964.html) 中標準化用於 JOSE 與 COSE。請檢查每個驗證者的支援情況。

說明：

- 即使是短效權杖，也應淘汰 ES256。依據 [NIST IR 8547，表 2](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf)，傳統的 RSA 與 ECDSA 簽章在 2030 年後棄用，並於 2035 年後禁用。
- 在隨機性品質可能有問題的嵌入式系統上，產生 ECDSA 簽章可能很危險。在這種情況下，實作必須使用 [RFC 6979](https://datatracker.ietf.org/doc/html/rfc6979) 所定義的確定性 ECDSA。
- 在 JSON Web Key Set（JWKS）中，以各自的 `kid` 與預期的 `alg` 發布每個簽發者的金鑰。依簽發者與金鑰建立演算法允許清單。先部署替代的驗證機制，再切換簽發，然後在近期的期限內，從每個驗證者中移除 ES256。如果受影響的權杖在切換之後仍需保持可用，請重新簽發它們。對於 ML-DSA，請針對傳輸與儲存的限制，測試較大的權杖。

金鑰管理：

- 不要將金鑰對重複用於其他用途（例如用於加密）。
- 只要不會引入權杖類型混淆的風險，將同一把金鑰用於驗證不同類型的 JWT 是可以的。
- 不要發布你的私密金鑰！
- 使用基於 RSA 的 JWT 簽章演算法（`RS256`、`RS384`、`RS512`、`PS256`、`PS384` 或 `PS512`）時，要求 RSA 模數至少 2048 位元，與 [NIST FIPS 186-5，第 5.1 節](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.186-5.pdf)、[RFC 7518，第 3.3 節](https://datatracker.ietf.org/doc/html/rfc7518#section-3.3)以及 [RFC 7518，第 3.5 節](https://datatracker.ietf.org/doc/html/rfc7518#section-3.5)一致。

#### MAC

| 簽章方案      | 識別碼                      | 狀態
|-----------------------|---------------------------------|---------------
| 使用 SHA-2 的 HMAC       | HS256, HS384, HS512             | 建議

秘密管理：

- 不要將同一個秘密重複用於其他用途（例如用於加密）。
- 只要不會引入權杖類型混淆的風險，將同一把金鑰用於驗證不同類型的 JWT 是可以的。
- 不要將同一個秘密用於另一個受眾。
- 不要將同一個秘密用於另一個簽發者。
- 不要使用密碼作為 MAC 秘密。
- 秘密必須使用本機的、密碼學安全的秘密產生器來產生。
- 秘密的大小必須至少與輸出相同（例如 HS256、HS384 與 HS512 分別為 256、384 與 512 位元）。
- 不要發布你的秘密金鑰！
- 秘密必須至少有 160 位元的熵（entropy）。
- 對於 HMAC，秘密[應至少與輸出大小一樣長](https://datatracker.ietf.org/doc/html/rfc2104#section-3)。

有效的 HMAC 秘密產生範例：

```python
import secrets
secret_for_hs256 = secrets.token_bytes(256//8)
secret_for_hs512 = secrets.token_bytes(512//8)
```

無效的 HMAC 秘密產生：

```python
import random
import secrets

# Using a password/passphrase is not OK:
bad_secret = b"MyProject2026"

# Using a hardcoded secret is not OK:
bad_secret = urlsafe_b64decode(b'KYkbbclxtjJMiHzoPvuahOfarej0VV-nQZPFxK0hyro=')

# Not a secure randomness source:
bad_secret = random.randbytes(256//8)

# Not enough entropy:
bad_secret = secrets.token_bytes(128//8)

# Not enough entropy for HS512
meh_secret_for_hs512 = secrets.token_bytes(256//8)
```

### 標頭欄位

下表列出一些與安全相關的重要 JWT（JOSE）標頭參數。

| 參數       | 語意                               | 安全影響
|-----------------|----------------------------------------|----------------
| `alg`           | 簽章演算法                    | 所使用的簽章演算法，金鑰類型混淆的風險
| `typ`           | 媒體類型                             | 防範權杖類型混淆
| `jku`           | 驗證金鑰（指向 JWK 的 URL）      | 使用不受信任金鑰的風險，SSRF 風險
| `x5u`           | 驗證金鑰（指向憑證的 URL）  | 使用不受信任金鑰的風險，SSRF 風險
| `jwk`           | 驗證金鑰（JWK）                 | 使用不受信任金鑰的風險
| `kid`           | 驗證金鑰（金鑰 ID）              | 使用不受信任金鑰的風險
| `x5c`           | 驗證金鑰（憑證鏈）   | 使用不受信任金鑰的風險
| `x5t`           | 驗證金鑰（憑證雜湊）    | 使用不受信任金鑰的風險
| `x5t#S256`      | 驗證金鑰（憑證雜湊）    | 使用不受信任金鑰的風險

標準 JWT（JOSE）標頭參數的清單，請見[標頭參數子登錄庫](https://www.iana.org/assignments/jose/jose.xhtml#web-signature-encryption-header-parameters)。

### 宣告

下表列出一些與安全相關的重要 JWT 宣告。

| 參數       | 語意                               | 安全影響
|-----------------|----------------------------------------|----------------
| `exp`           | 到期時間                             | 權杖有效性
| `nbf`           | 生效時間（在此之前無效）                       | 權杖有效性
| `status`        | 權杖狀態清單的參照         | 權杖撤銷，SSRF 風險
| `iss`           | 簽發者                                 | 宣告的範圍界定（例如 `iss`），不受信任簽發者的風險，SSRF 風險
| `aud`           | 受眾                               | 防範受眾混淆
| `sub`, `sub_id` | 主體識別碼                     | 主體／使用者識別，跨簽發者使用者冒充的風險
| `jti`           | 權杖識別碼                       | 稽核（日誌）
| `iat`           | 簽發時間戳記                     | 稽核（日誌）
| `azp`           | 授權方（OIDC）                | 稽核（日誌），授權
| `client_id`     | 用戶端（OAuth 2）                       | 稽核（日誌），授權
| `auth_time`     | 驗證時間戳記（OIDC）        | 強制執行驗證的新鮮度
| `acr`           | 驗證類別                   | 強制執行驗證強度（例如 MFA）
| `amr`           | 驗證方法參照        | 強制執行驗證強度（例如 MFA）
| `cnf`           | 權杖持有者（公開）金鑰              | 寄件者受限的權杖
| `may_act`       | 授權的行為者（冒充／委派） | 跨簽發者使用者冒充的風險
| `act`           | 行為者（委派，「代表」）     | 稽核（日誌），行為者歸屬無效的風險
| `scope`         | 權杖限制（OAuth 2）            | 授權
| `roles`         | 使用者角色                             | 授權，跨簽發者授權遭偽造的風險
| `groups`        | 使用者群組                            | 授權，跨簽發者授權遭偽造的風險
| `entitlements`  | 使用者權益                      | 授權，跨簽發者授權遭偽造的風險
| `authorization_details` | 細緻的授權    | 授權，跨簽發者授權遭偽造的風險

標準 JWT 宣告的清單，請見 [JSON Web Token Claims 子登錄庫](https://www.iana.org/assignments/jwt/jwt.xhtml)。

許多實作都內建支援驗證核心的 JWT 宣告，例如 `nbf`、`exp`、`iss` 與 `aud`。

## 針對 JWT 的威脅

關於與 JWT 相關之威脅與漏洞的討論，請見 [RFC 8725](https://datatracker.ietf.org/doc/html/rfc8725#name-threats-and-vulnerabilities)。

### 未受保護的 JWT

某些 JWT 函式庫[過去預設接受未受保護的 JWT](https://auth0.com/blog/critical-vulnerabilities-in-json-web-token-libraries/)（`"alg":"none"`）。在這種情況下，攻擊者能夠偽造自己的 JWT：視應用程式而定，他們可能能夠冒充任意使用者、取得任意授權等。

這個問題現在應該已在 JWT 函式庫中修正。

緩解措施：

- 確保你的 JWT 剖析器不接受 `"alg":"none"`。較新的實作應預設停用它。

### 金鑰類型混淆

某些 JWT 實作會接受把用於公開金鑰數位簽章的公開金鑰，當作用於 MAC 驗證的秘密金鑰來使用。在這種情況下，攻擊者可以把真正簽發者的公開金鑰當作秘密金鑰來使用，進而偽造以 MAC 為基礎的 JWT。

這種威脅也被稱為「金鑰混淆」或「演算法混淆」。

合法簽發權杖的範例：

```python
token = jwt.encode(claims, private_key_bytes, algorithm="ES384")
```

攻擊者基於金鑰類型混淆偽造權杖的範例：

```python
token = jwt.encode(claims, public_key_bytes, algorithm="HS256")
```

可能易受金鑰類型混淆影響的驗證範例：

```python
# If the token is using a MAC, the library might interpret the public key bytes as a MAC secret:
decoded = jwt.decode(token, public_key_bytes, algorithms=jwt.algorithms.get_default_algorithms())
```

注意：此問題在較新版本的 PyJWT 函式庫中已透過偵測 MAC 金鑰是否看起來像公開金鑰（PEM 或 SSH 格式）而獲得[緩解](https://github.com/jpadilla/pyjwt/commit/9c528670c455b8d948aff95ed50e22940d1ad3fc)。

緩解措施（在驗證時）：

- 使用不受此問題影響的函式庫（例如對金鑰類型進行強型別化）；
- 依據所要求的簽章演算法選擇金鑰，或驗證用於驗證的金鑰與簽章演算法一致；
- 如果可能，將接受的演算法寫死，且不要混用公開金鑰數位簽章演算法與 MAC 演算法。

因為不接受 MAC 演算法而不受影響的驗證範例：

```python
decoded = jwt.decode(token, public_key_bytes, algorithms=["ES384"])
```

以下示意性的簽章驗證使用 [joserfc 的具型別金鑰匯入](https://jose.authlib.org/en/guide/jwk/#import-keys)與受信任的 EC 公開金鑰。在接受權杖之前，仍然需要進行[宣告驗證](https://jose.authlib.org/en/guide/jwt/#validate-claims)。請從你的簽發者的受信任設定中載入 P-384 公開金鑰；`encoded` 是收到的權杖字串。

```python
from joserfc import jwt, jwk

public_key = jwk.import_key(trusted_issuer_p384_jwk)
decoded = jwt.decode(encoded, public_key, algorithms=["ES384"])
```

參考資料：

- [Algorithm confusion attacks](https://portswigger.net/web-security/jwt/algorithm-confusion)；
- [CVE-2022-29217](https://nvd.nist.gov/vuln/detail/cve-2022-29217)，透過未列入封鎖清單的公開金鑰格式造成的金鑰混淆（PyJWT）；
- [CVE-2023-48223](https://nvd.nist.gov/vuln/detail/CVE-2023-48223)，fast-jwt 中的 JWT 演算法混淆。

### 信任權杖標頭中指名的金鑰材料

JWS 標頭可以攜帶驗證金鑰本身，或指向它的指標：`jwk`（嵌入的金鑰）、`jku`（指向 JWK Set 的 URL）、`x5u`（指向 X.509 憑證的 URL）與 `x5c`（嵌入的憑證鏈），以及金鑰選擇提示 `kid`、`x5t` 與 `x5t#S256`。如果應用程式從這些標頭參數解析或選擇其驗證金鑰，卻沒有把結果與它已經信任的東西連結起來，就可能被誘導去信任攻擊者所控制的金鑰，因為標頭是未經驗證的攻擊者輸入。

攻擊者可以偽造自己的權杖，在 `jwk` 中放入自己的公開金鑰，或將 `jku` 或 `x5u` 指向他們所代管的 JWK Set 或憑證，然後用對應的私密金鑰簽署權杖。信任它剛從權杖中讀取之金鑰的驗證者，就會接受這個偽造的權杖。攻擊者也可能嘗試透過相同的參數夾帶對稱金鑰，希望實作會把它用於 MAC 驗證。

這些參數有其合理的用途，所以重點在於錨定（anchoring）而非避免使用。在憑證鏈能驗證到已被信任為該簽發者之錨點的情況下，可以使用 `x5c` 與 `x5u`；而 `kid`、`x5t` 與 `x5t#S256` 則是從已設定的 JWKS 中選擇哪一把金鑰來驗證特定權杖的一般方式。絕不能發生的是，把它們中的任何一個當作信任的來源，而不是當作信任範圍內的指標。

緩解措施：

- 除非能透過信任鏈將金鑰連結到與簽發者相關聯的根信任錨，否則不要從權杖中取得驗證金鑰。
- 優先使用透過帶外（out of band）方式建立的信任材料，例如固定的金鑰，或簽發者中繼資料中發布的 `jwks_uri`。
- 在使用 `kid` 進行查詢之前先驗證或消毒它，因為它也會作為注入途徑到達資料庫與目錄。
- 在以 URL 抓取金鑰的情況下，請見 [Server Side Request Forgery Prevention Cheat Sheet](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)。

參考資料：

- [RFC 8725, Do Not Trust Received Claims](https://datatracker.ietf.org/doc/html/rfc8725#name-do-not-trust-received-claim)；
- [CVE-2018-0114](https://nvd.nist.gov/vuln/detail/CVE-2018-0114)，嵌入在 JWS 標頭中的金鑰被信任用於驗證。

### 簽發者與受眾混淆

JWT 通常攜帶 `iss`（簽發者）宣告，說明是誰建立了它，以及 `aud`（受眾）宣告，說明預期由哪一方消費並驗證它。這兩個宣告都不是強制的，有些設計會刻意省略其中一個：由應用程式自行簽發並自行消費、且金鑰不用於其他用途的權杖，或是其受眾由隨附的金鑰綁定 JWT 而非 `aud` 宣告所確立的 SD-JWT。然而，在某把金鑰確實代表不只一個簽發者或不只一個接收者的情況下，只檢查簽章與到期時間的驗證者，會接受該金鑰簽署的任何權杖，不論它帶有什麼 `iss` 與 `aud`。持有這類權杖的攻擊者（無論是合法簽發給他們，還是從他們所控制的服務取得），就可能把它重放給不同的接收者。RFC 8725 將此稱為替換攻擊（substitution attack）。

值得區分兩種變體，因為不同的檢查可以擊敗它們。

**受眾混淆。** 攻擊者將為某個服務簽發的權杖，出示給信任同一簽發者的第二個服務。如果第二個服務不要求其自己的識別碼出現在 `aud` 中，該權杖就會被接受。例如，為低權限服務所鑄造的權杖被重放到內部 API，攻擊者因此取得從未被授予的存取權。在另一個面向上，合法接收自己使用之權杖的第三方應用程式，可以將其重放到另一個應用程式（第一方或第三方），取得從未被授予的資料或操作。

**簽發者混淆。** 攻擊者出示來自驗證者也信任的不同簽發者的權杖，例如合作夥伴租戶，或公開身分提供者上的自助服務帳號。如果驗證者獨立於 `iss` 來解析其驗證金鑰，僅比較 `iss` 字串並無法阻止這種攻擊。若驗證者以 `kid` 在多個受信任簽發者的 JWK Set 聯集中查找金鑰，就會接受 `iss` 指名某個簽發者、而 `kid` 指名屬於另一個簽發者之金鑰的權杖：簽章會以 `kid` 所選擇的金鑰驗證通過，而 `iss` 與 `aud` 的比較也會通過，因為攻擊者把兩者都設為驗證者所預期的值。不需要竊取任何金鑰，部署也不一定要是多租戶的。

緩解措施：

- 依據部署所信任的內容驗證 `iss`，以區分大小寫的方式比較整個字串，包括協定（scheme）與路徑。在預期單一簽發者的情況下，這是相等性檢查。在簽發者是動態佈建的情況下（例如透過探索協定），它會變成檢查是否屬於明確的簽發者識別碼允許清單，而不是接受權杖所出示的任何 `iss`。
- 從綁定到已驗證 `iss` 的金鑰集合中選擇驗證金鑰，例如該簽發者的 `jwks_uri`；絕不要針對來自多個簽發者的金鑰聯集進行驗證。在多租戶的部署中，這表示要從以簽發者為鍵的允許清單中解析金鑰集合，而不是搜尋每個租戶的金鑰。
- 驗證接收者自己的識別碼存在於 `aud` 中，無論 `aud` 是單一字串或字串陣列。
- 在部署依賴這些宣告的情況下，拒絕缺少 `iss` 或 `aud` 的權杖。RFC 7519 將兩者都設為選用，所以這是部署上的決定，而不是規範的要求：沒有 `iss` 的驗證者沒有東西可以綁定金鑰，而沒有 `aud` 的驗證者無法判斷權杖是否是給它的，但若某個設定檔（profile）以其他方式確立了其中任一項，就不需要該宣告本身。

相關的情況，也就是金鑰材料本身是取自權杖，而不只是由權杖選擇，已在[信任權杖標頭中指名的金鑰材料](#trusting-key-material-named-in-the-token-header)中說明。在驗證使用 MAC 的情況下，也請參閱 [MAC](#mac) 下關於秘密重複使用的各點。

以下是使用 PyJWT 在 Python 中進行嚴格驗證的範例，從預期簽發者的 JWK Set 解析金鑰，而不是接受獨立提供的金鑰：

```python
import jwt

ISSUER = "https://auth.example.com/"
AUDIENCE = "https://api.example.com/v1/payments"

# Keys come from this issuer's JWK Set only (its published jwks_uri),
# so a `kid` naming a key of some other trusted issuer cannot verify
# this token.
jwks_client = jwt.PyJWKClient("https://auth.example.com/.well-known/jwks.json")
signing_key = jwks_client.get_signing_key_from_jwt(token)

decoded_payload = jwt.decode(
    token,
    signing_key,
    algorithms=["ES384"],
    issuer=ISSUER,
    audience=AUDIENCE,
    options={"require": ["exp", "iss", "aud"]},
)
```

注意：在 PyJWT 中，是 `issuer` 與 `audience` 引數執行驗證。`verify_iss` 與 `verify_aud` 選項預設為啟用，但它們只是控制本身不做任何事的檢查，所以只有在傳入這些引數時，權杖才會依預期的簽發者與受眾被檢查。

參考資料：

- [RFC 8725, Substitution Attacks](https://datatracker.ietf.org/doc/html/rfc8725#name-substitution-attacks)；
- [RFC 8725, Validate Issuer and Subject](https://datatracker.ietf.org/doc/html/rfc8725#name-validate-issuer-and-subject)；
- [RFC 8725, Use and Validate Audience](https://datatracker.ietf.org/doc/html/rfc8725#name-use-and-validate-audience)；
- [RFC 7519, "iss" (Issuer) Claim](https://datatracker.ietf.org/doc/html/rfc7519#section-4.1.1)；
- [RFC 7519, "aud" (Audience) Claim](https://datatracker.ietf.org/doc/html/rfc7519#section-4.1.3)。

### 跨 JWT 與權杖類型混淆

當驗證規則無法區分權杖種類，使得為某個目的所簽發的權杖（例如 ID 或密碼重設權杖）被接受為另一種權杖（例如存取權杖）時，就會發生跨 JWT（或權杖類型）混淆。宣告重疊或共用簽署金鑰是常見的促成條件（請見 [RFC 8725 §2.8](https://datatracker.ietf.org/doc/html/rfc8725#name-cross-jwt-confusion)）。

緩解措施：

- **使用明確的型別標示（`typ`）：** 將 `typ` 標頭參數設為區分權杖用途的特定媒體類型，例如 OAuth 2.0 存取權杖使用 `"at+jwt"`（[RFC 9068](https://datatracker.ietf.org/doc/html/rfc9068)）、登出權杖使用 `"logout+jwt"`（[OpenID Connect Back-Channel Logout 1.0 §2.4](https://openid.net/specs/openid-connect-backchannel-1_0.html#LogoutToken)），或為內部權杖使用自訂類型（例如 `example-reset+jwt`）。
- **在驗證者處驗證 `typ`：** 對於要求或能可靠提供明確型別標示的權杖設定檔，在該端點拒絕缺少 `typ` 或 `typ` 值非預期的權杖。請注意，`typ` 不區分大小寫，且可以省略 `application/` 前綴（[RFC 7515 §4.1.9](https://datatracker.ietf.org/doc/html/rfc7515#section-4.1.9)）。
- **使用互斥的驗證規則：** 在無法以可互通的方式強制執行明確型別標示的情況下（例如省略 `typ` 的標準 OIDC ID 權杖），使用獨立的簽署金鑰、必要宣告，或嚴格的 **`iss` 與 `aud` 隔離**來區分權杖種類（[RFC 8725 §3.12](https://datatracker.ietf.org/doc/html/rfc8725#name-use-mutually-exclusive-vali)）。

強制執行明確權杖類型的驗證範例：

```python
import jwt

# Verify signature and standard claims first
decoded = jwt.decode_complete(
    token,
    public_key,
    algorithms=["ES384"],
    audience="https://api.example.com",
    issuer="https://auth.example.com",
    options={"require": ["exp", "iss", "aud"]},
)

# Enforce explicit token type from the verified header
typ = str(decoded["header"].get("typ", "")).lower()
if typ not in ["at+jwt", "application/at+jwt"]:
    raise jwt.InvalidTokenError("Invalid token type: expected at+jwt")
```

參考資料：

- [RFC 8725 §3.11, Use Explicit Typing](https://datatracker.ietf.org/doc/html/rfc8725#name-use-explicit-typing)；
- [RFC 8725 §3.12, Use Mutually Exclusive Validation Rules for Different Kinds of JWTs](https://datatracker.ietf.org/doc/html/rfc8725#name-use-mutually-exclusive-vali)；
- [RFC 9068, JSON Web Token (JWT) Profile for OAuth 2.0 Access Tokens](https://datatracker.ietf.org/doc/html/rfc9068)。

## JWT 撤銷

### 權杖狀態清單

如果需要由簽發者撤銷 JWT，可以使用[權杖狀態清單（Token Status Lists）](https://datatracker.ietf.org/doc/html/draft-ietf-oauth-status-list)（TSL）：

- JWT 包含 TSL 的 URI；
- TSL 以壓縮形式彙總多個權杖的撤銷狀態；
- 權杖的消費者可以抓取 TSL，以取得該 JWT 的撤銷狀態。

簽發者在 JWT 中包含一個 `status` 宣告。這個宣告包含相關聯 TSL 的 URI，以及該 JWT 的狀態在此清單中的索引：

```json
{
    "iss": "https://issuer.example/",
    "sub": "NsxuACbpJ9N7Ix96aWrYxHX-EZ4",
    "iat": 1783635268,
    "nbf": 1783635268,
    "exp": 1783653268,
    "status": {
        "status_list": {
            "idx": 6,
            "uri": "https://issuer.example/tsl/JAffke55FR5gtJQ_rtktWkSaTlI"
        }
    }
}
```

## 重放防護

### JWT 拒絕清單

在某些情況下，權杖的消費者可能想要維護 JWT 拒絕清單（denylist）。這可以用作例如簡單形式的 JWT 重放防護，或作為「無狀態工作階段」失效問題的權宜解法。

JWT 拒絕清單通常可以基於 `jti` 與 `iss` 宣告來實作：

```python
def revoke_token(claims):
    jti = claims.get("jti")
    iss = claims.get("iss")
    exp = claims.get("exp")
    deny_list.insert((jti, iss), exp)

def is_token_revoked(claims) -> bool:
    jti = claims.get("jti")
    iss = claims.get("iss")
    return deny_list.contains((jti, iss))
```

視應用程式與 JWT 的類型而定，其他宣告可能更合適。

**警告：** 使用原始的 JWT 或 JWT 的安全雜湊（`SHA-256(token)`）作為拒絕清單的鍵，是*不安全的*，並可能讓應用程式暴露於**透過 [JWT 可塑性（malleability）](https://www.gabriel.urdhr.fr/2026/06/27/ecdsa-jwt-malleability/)造成的拒絕清單繞過**。持有已撤銷 JWT 的攻擊者，可能能夠修改該 JWT 的另一種表示形式，使其仍能通過簽章驗證：

- 因為 JWT 實作對 JWT 的剖析不嚴格；
- 對於 ECDSA JWT，因為 ECDSA 簽章的可塑性。

```python
# Not secure. Might be vulnerable to JWT malleability:
def unsafe_revoke_token(claims):
    exp = claims.get("exp")
    token_hash = hashlib.sha256(token.encode("utf-8")).digest()
    deny_list.insert(token_hash, exp)
```

在實作這類 JWT 拒絕清單之前，你應該考慮是否有更好的方案來解決你的問題：

- 權杖狀態清單是由簽發者撤銷 JWT 的可擴充解決方案。
- 新鮮度與重放防護通常可以藉由在 JWT 宣告中使用綁定到工作階段的 `nonce` 來實作。這種做法[被用於 OpenID Connect](https://openid.net/specs/openid-connect-core-1_0.html#NonceNotes)。
- 權杖的重複使用可以藉由在 JWT 中使用較短的到期時間來緩解。
- 寄件者受限的存取權杖，例如 [DPoP 綁定權杖](https://datatracker.ietf.org/doc/html/rfc9449#section-2)或[雙向 TLS 憑證綁定權杖](https://www.rfc-editor.org/rfc/rfc8705.html#section-3)，會限制攻擊者在沒有相關私密金鑰的情況下使用遭竊權杖的能力。它們並不能防止權杖外洩。請保護權杖與金鑰、使用 HTTPS，並防止[不受信任的程式碼使用用戶端的簽署金鑰](https://datatracker.ietf.org/doc/html/rfc9449#section-11.4)。

## 權杖機密性與 JWE

### 已簽署的 JWT 不具機密性

已簽署的 JWT（[JSON Web Signature](https://datatracker.ietf.org/doc/html/rfc7515)，JWS）提供完整性與真實性，但不提供機密性。酬載只是經過 base64url 編碼，並未加密，所以任何取得該權杖的人都能讀取每個宣告。使用 MAC（`HS*`）時，有效的簽章也只能證明該權杖是由共享秘密的某個持有者所產生的，請見[公開金鑰簽章 vs. MAC](#public-key-signatures-vs-mac)。

TLS 可防止權杖在傳輸過程中被讀取，但宣告在其他地方仍會暴露：在應用程式日誌中、在瀏覽器儲存區中、在 referrer 標頭中，以及對任何終止 TLS 的中介者。

[從 JWT 中省略涉及隱私的敏感資訊，是將隱私問題降到最低的最簡單方式](https://datatracker.ietf.org/doc/html/rfc7519#section-12)。優先將敏感資料保留在伺服器端，並以不透明的參照權杖（opaque reference token）來引用。只有在宣告必須隨權杖一起傳送給無法向簽發者解析它們的一方時，才使用 JWE。

### 使用 JWE

當宣告必須保密時，請使用 [JSON Web Encryption（JWE）](https://datatracker.ietf.org/doc/html/rfc7516)。JWE 使用兩種演算法：

- **`alg`：** 金鑰管理演算法，為預定的接收者[加密或協議](https://datatracker.ietf.org/doc/html/rfc7518#section-4.1)內容加密金鑰（Content Encryption Key，CEK）（例如 `RSA-OAEP-256` 或 `ECDH-ES+A256KW`）。這兩個範例都使用易受量子攻擊的金鑰管理。為了傳統的 ECDH 互通性，只允許 P-384 或 P-521，並驗證臨時公開金鑰使用的是接收者金鑰的曲線。請將[長效的敏感宣告](Post_Quantum_Cryptography_Cheat_Sheet.md#stage-2-prioritize-migration-work)保留在伺服器端。
- **`enc`：** 內容加密演算法，使用經過驗證的加密（authenticated encryption）來加密酬載（例如 `A256GCM`）。

JWE 提供機密性與密文完整性，**不**提供簽發者驗證。使用公開金鑰的 `alg` 時，任何持有接收者公開金鑰的人，都能產生可成功解密的權杖，所以絕不要依據來自未簽署 JWE 的宣告做出授權決策。

當同時需要真實性與機密性時，請使用**巢狀 JWT**：先簽署宣告（JWS），再加密其結果（JWE）。這[能防止簽章被剝除而只剩下加密訊息的攻擊，同時也為簽署者提供隱私](https://datatracker.ietf.org/doc/html/rfc7519#section-11.2)。在外層的 JWE 中，`cty` 標頭[必須（MUST）設為 `JWT`](https://datatracker.ietf.org/doc/html/rfc7519#section-5.2)，以標示巢狀結構。

在消費巢狀 JWT 時，要解密外層的 JWE **並且**驗證內層的 JWS 簽章，只要任一步驟失敗就拒絕該權杖。[外層與內層的操作都必須（MUST）被驗證](https://datatracker.ietf.org/doc/html/rfc8725#section-3.3)：成功解密本身並不能證明是誰簽發了這些宣告。

JWE 還適用另外兩項要求：

- 只接受允許清單中的 `alg`/`enc` 組合，並將每把金鑰綁定到單一演算法。絕不要讓權杖標頭選擇演算法，因為這會[造成可還原 CEK 的降級攻擊](https://datatracker.ietf.org/doc/html/rfc7516#section-11.4)。
- 不要在加密之前壓縮宣告（`zip` 標頭），因為[壓縮過的資料常會洩露有關明文的資訊](https://datatracker.ietf.org/doc/html/rfc8725#section-3.6)。

**注意：**

完整的 JWE 實作指引超出本 cheat sheet 的範圍，將在專門的 JWE cheat sheet 中處理。

## 參考資料

- [RFC 7519: JSON Web Token](https://datatracker.ietf.org/doc/html/rfc7519)
- [RFC 8725: JSON Web Token Best Current Practices](https://datatracker.ietf.org/doc/html/rfc8725)
- [RFC 7516: JSON Web Encryption](https://datatracker.ietf.org/doc/html/rfc7516)
- [RFC 7517: JSON Web Key](https://datatracker.ietf.org/doc/html/rfc7517)
