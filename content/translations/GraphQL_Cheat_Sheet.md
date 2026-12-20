# GraphQL Cheat Sheet

## 簡介

[GraphQL](https://graphql.org) 是最初由 Facebook 開發的開源查詢語言，可用來建構 API，作為 REST 與 SOAP 的替代方案。自 2012 年問世以來，它因為對建構與呼叫 API 的人提供原生的彈性而日益普及。GraphQL 伺服器與客戶端有多種語言的實作。[許多公司](https://graphql.org/community/foundation/members/)都使用 GraphQL，包括 GitHub、Credit Karma、Intuit 與 PayPal。

本 Cheat Sheet 針對使用 GraphQL 時需要考量的各個面向提供指引：

- 對所有傳入的資料套用適當的[輸入驗證](Input_Validation_Cheat_Sheet.md)檢查。
- 成本高的查詢會導致[阻斷服務（DoS）](Denial_of_Service_Cheat_Sheet.md)，因此要加入檢查來限制或阻止成本過高的查詢。
- 確保 API 具備適當的[存取控制](Access_Control_Cheat_Sheet.md)檢查。
- 停用不安全的預設設定（_例如_ 過多的錯誤資訊、introspection、GraphiQL 等）。

## 常見攻擊

- [注入](https://github.com/OWASP/API-Security/blob/master/editions/2019/en/0xa8-injection.md) - 這通常包含但不限於：
    - [SQL](https://owasp.org/www-community/attacks/SQL_Injection) 與 [NoSQL](https://www.netsparker.com/blog/web-security/what-is-nosql-injection/) 注入
    - [OS 指令注入](https://owasp.org/www-community/attacks/Command_Injection)
    - [SSRF](https://portswigger.net/web-security/ssrf) 與 [CRLF](https://owasp.org/www-community/vulnerabilities/CRLF_Injection) [注入](https://www.acunetix.com/websitesecurity/crlf-injection/)／[請求](https://portswigger.net/web-security/request-smuggling)[走私](https://www.pentestpartners.com/security-blog/http-request-smuggling-a-how-to/)
- [DoS](https://owasp.org/www-community/attacks/Denial_of_Service)（[阻斷服務](https://www.cloudflare.com/learning/ddos/glossary/denial-of-service/)）
- 濫用失效的授權：包括[不當](https://github.com/OWASP/API-Security/blob/master/editions/2019/en/0xa1-broken-object-level-authorization.md)或[過度](https://github.com/OWASP/API-Security/blob/master/editions/2019/en/0xa3-excessive-data-exposure.md)的存取，含 [IDOR](https://portswigger.net/web-security/access-control/idor)
- 批次攻擊（Batching Attacks），一種 GraphQL 特有的暴力破解攻擊方式
- 濫用不安全的預設設定

## 最佳實務與建議

關於最初的安全分析，請參閱 [Doyensec 的 GraphQL 安全概觀](https://blog.doyensec.com/2018/05/17/graphql-security-overview.html)。

### 輸入驗證

加入嚴格的輸入驗證，有助於防範注入與 DoS。GraphQL 的主要設計是，使用者提供一個或多個識別碼，而後端有若干資料擷取器（data fetcher），使用所提供的識別碼發出 HTTP、資料庫或其他呼叫。這表示使用者輸入會被包含在 HTTP 請求、資料庫查詢或其他請求／呼叫中，這就提供了注入的機會，可能導致各種注入攻擊或 DoS。

關於如何做好輸入驗證與防止注入的完整細節，請參閱 OWASP Cheat Sheet 的[輸入驗證](Input_Validation_Cheat_Sheet.md)與一般[注入防範](Injection_Prevention_Cheat_Sheet.md)。

#### 一般實務

驗證所有傳入的資料，只允許有效的值（亦即允許清單）。

- 使用特定的 GraphQL [資料型別](https://graphql.org/learn/schema/#type-language)，例如[純量（scalars）](https://graphql.org/learn/schema/#scalar-types)或[列舉（enums）](https://graphql.org/learn/schema/#enumeration-types)。針對較複雜的驗證，撰寫自訂的 GraphQL [驗證器](https://graphql.org/learn/validation/)。[自訂純量](https://itnext.io/custom-scalars-in-graphql-9c26f43133f3)也可能派上用場。
- 為 mutation 的輸入定義[結構描述](https://graphql.org/learn/schema/#input-types)。
- [列出允許的字元](Input_Validation_Cheat_Sheet.md#allowlist-vs-denylist) - 不要使用拒絕清單
    - 允許字元的清單越嚴格越好。通常一個好的起點是只允許英數字、非 unicode 的字元，因為這會擋掉許多攻擊。
- 為了正確處理 unicode 輸入，請使用[單一的內部字元編碼](Input_Validation_Cheat_Sheet.md#validating-free-form-unicode-text)
- 優雅地[拒絕無效輸入](Error_Handling_Cheat_Sheet.md)，並小心不要洩漏過多關於 API 及其驗證運作方式的資訊。

#### 注入防範

處理要傳遞給另一個直譯器的輸入時（_例如_ SQL/NoSQL/ORM、OS、LDAP、XML）：

- 一律選擇提供安全 API 的函式庫／模組／套件，例如參數化陳述式。
    - 確保你遵循文件，以便正確使用該工具
    - 使用 ORM 與 ODM 是個好選擇，但必須正確使用，以避免像 [ORM 注入](https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/07-Input_Validation_Testing/05.7-Testing_for_ORM_Injection)這類缺陷。
- 如果沒有這類工具可用，請一律依目標直譯器的最佳實務對輸入資料進行跳脫／編碼
    - 選擇文件完善且持續維護的跳脫／編碼函式庫。許多語言與框架都內建此功能。

更多資訊請參閱以下頁面：

- [SQL 注入防範](SQL_Injection_Prevention_Cheat_Sheet.md)
- [NoSQL 注入防範](https://www.netsparker.com/blog/web-security/what-is-nosql-injection/)
- [LDAP 注入防範](LDAP_Injection_Prevention_Cheat_Sheet.md)
- [OS 指令注入防範](OS_Command_Injection_Defense_Cheat_Sheet.md)
- [XML 安全](XML_Security_Cheat_Sheet.md)與 [XXE 注入防範](XML_External_Entity_Prevention_Cheat_Sheet.md)

#### 流程驗證

使用使用者輸入時，即使已經過清理和／或驗證，也不應將它用於會讓使用者控制資料流向的某些目的。例如，不要對使用者所提供的主機發出 HTTP／資源請求（除非有絕對的業務需求）。

### DoS 防範

DoS 是針對 API 可用性與穩定性的攻擊，可能使其變慢、無回應或完全無法使用。本 CS 詳述了在應用程式層級與技術堆疊其他層級限制 DoS 攻擊可能性的幾種方法。另外也有一份專門討論 [DoS](Denial_of_Service_Cheat_Sheet.md) 主題的 CS。

以下是針對 GraphQL、用於限制 DoS 可能性的建議：

- 對傳入的查詢加入深度限制
- 對傳入的查詢加入數量限制
- 加入[分頁](https://graphql.org/learn/pagination/)，以限制單一回應中可回傳的資料量
- 在應用層、基礎設施層或兩者都加入合理的逾時
- 考慮執行查詢成本分析，並強制每個查詢的最大允許成本
- 依 IP 或使用者（或兩者）對傳入請求強制執行速率限制，以防止基本的 DoS 攻擊
- 在伺服器端實作[批次與快取技術](https://graphql.org/learn/best-practices/#server-side-batching-caching)（可使用 Facebook 的 [DataLoader](https://github.com/facebook/dataloader)）

#### 查詢限制（深度與數量）

在 GraphQL 中，每個查詢都有深度（_例如_ 巢狀物件），而查詢中請求的每個物件都可以指定數量（_例如_ 99999999 個某物件）。預設情況下，這兩者都可能沒有上限，這可能導致 DoS。你應該設定深度與數量的限制來防止 DoS，但這通常需要小幅度的自訂實作，因為 GraphQL 並未原生支援。關於這些攻擊以及如何加入深度與數量限制的更多資訊，請參閱[這個](https://www.apollographql.com/blog/securing-your-graphql-api-from-malicious-queries)與[這個](https://www.howtographql.com/advanced/4-security/)頁面。加入[分頁](https://graphql.org/learn/pagination/)也有助於效能。

使用 graphql-java 的 API 可以利用內建的 [MaxQueryDepthInstrumentation](https://github.com/graphql-java/graphql-java/blob/master/src/main/java/graphql/analysis/MaxQueryDepthInstrumentation.java) 來限制深度。使用 JavaScript 的 API 可以使用 [graphql-depth-limit](https://www.npmjs.com/package/graphql-depth-limit) 實作深度限制，並使用 [graphql-input-number](https://github.com/joonhocho/graphql-input-number) 實作數量限制。

以下是一個深度為 N 的 GraphQL 查詢範例：

```javascript
query evil {            # Depth: 0
  album(id: 42) {       # Depth: 1
    songs {             # Depth: 2
      album {           # Depth: 3
        ...             # Depth: ...
        album {id: N}   # Depth: N
      }
    }
  }
}
```

以下是一個請求 99999999 個某物件的 GraphQL 查詢範例：

```javascript
query {
  author(id: "abc") {
    posts(first: 99999999) {
      title
    }
  }
}
```

#### 逾時

加入逾時是限制單一請求可消耗多少資源的簡單方式。但逾時並不一定有效，因為它可能要等到惡意查詢已經消耗了過多資源後才會啟動。逾時需求會因 API 與資料擷取機制而異；沒有一個逾時值能適用於所有情況。

在應用程式層級，可以為查詢與 resolver 函式加入逾時。這個選項通常更有效，因為一旦達到逾時，就可以停止查詢／解析。GraphQL 並未原生支援查詢逾時，因此需要自訂程式碼。關於在 GraphQL 中使用逾時的更多資訊，請參閱[這篇部落格文章](https://medium.com/workflowgen/graphql-query-timeout-and-complexity-management-fab4d7315d8d)，或下面的兩個範例。

_**JavaScript 逾時範例**_

程式碼片段取自[這個 SO 回答](https://stackoverflow.com/a/53277955/1200388)：

```javascript
request.incrementResolverCount =  function () {
    var runTime = Date.now() - startTime;
    if (runTime > 10000) {  // a timeout of 10 seconds
      if (request.logTimeoutError) {
        logger('ERROR', `Request ${request.uuid} query execution timeout`);
      }
      request.logTimeoutError = false;
      throw 'Query execution has timeout. Field resolution aborted';
    }
    this.resolverCount++;
  };
```

_**使用 [Instrumentation](https://www.graphql-java.com/documentation/instrumentation) 的 Java 逾時範例**_

```java
public class TimeoutInstrumentation extends SimpleInstrumentation {
    @Override
    public DataFetcher<?> instrumentDataFetcher(
            DataFetcher<?> dataFetcher, InstrumentationFieldFetchParameters parameters
    ) {
        return environment ->
            Observable.fromCallable(() -> dataFetcher.get(environment))
                .subscribeOn(Schedulers.computation())
                .timeout(10, TimeUnit.SECONDS)  // timeout of 10 seconds
                .blockingFirst();
    }
}
```

_**基礎設施逾時**_

另一個通常更容易的逾時加入方式，是在 HTTP 伺服器（[Apache/httpd](https://httpd.apache.org/docs/2.4/mod/core.html#timeout)、[nginx](http://nginx.org/en/docs/http/ngx_http_core_module.html#send_timeout)）、反向代理或負載平衡器上加入逾時。但是，基礎設施逾時往往不夠精確，且比應用程式層級的逾時更容易被繞過。

#### 查詢成本分析

查詢成本分析是指為傳入查詢中欄位或型別的解析指派成本，讓伺服器能拒絕執行成本過高或會消耗過多資源的查詢。這不容易實作，也不一定必要，但它是防止 DoS 最徹底的做法。關於實作此控制的更多細節，請參閱[這篇部落格文章](https://www.apollographql.com/blog/securing-your-graphql-api-from-malicious-queries)中的「Query Cost Analysis」。

Apollo 建議：

> **在你花大量時間實作查詢成本分析之前，先確定你真的需要它。** 試著用一個惡劣的查詢讓你的預備（staging）API 當機或變慢，看看能做到什麼程度 — 也許你的 API 並沒有這類巢狀關係，或者它可以完全沒問題地一次擷取數千筆記錄，不需要查詢成本分析！

使用 graphql-java 的 API 可以利用內建的 [MaxQueryComplexityInstrumentationto](https://github.com/graphql-java/graphql-java/blob/master/src/main/java/graphql/analysis/MaxQueryComplexityInstrumentation.java) 來強制最大查詢複雜度。使用 JavaScript 的 API 可以利用 [graphql-cost-analysis](https://github.com/pa-bru/graphql-cost-analysis) 或 [graphql-validation-complexity](https://github.com/4Catalyzer/graphql-validation-complexity) 來強制最大查詢成本。

#### 速率限制

使用請求速率控制（例如 [Nginx 的 `limit_req` 模組](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html)）來限制每個客戶端傳入的 HTTP 請求。Apache 的 [`mod_ratelimit`](https://httpd.apache.org/docs/2.4/mod/mod_ratelimit.html) 限制的是每個回應的傳輸頻寬；它不會限制每個客戶端傳入的請求數量或總流量。

僅靠 HTTP 請求數量，無法反映成本高的查詢，或單一請求中的多個操作。請在業務邏輯層套用 [GraphQL 速率限制](https://graphql.org/learn/security/#rate-limiting)，並搭配[查詢成本限制](#query-cost-analysis)與[批次限制](#mitigating-batching-attacks)。

#### 伺服器端批次與快取

為了提高 GraphQL API 的效率並降低其資源消耗，可以使用[批次與快取技術](https://graphql.org/learn/best-practices/#server-side-batching-caching)，防止在短時間內對同樣的資料片段重複發出請求。Facebook 的 [DataLoader](https://github.com/facebook/dataloader) 工具是實作這點的一種方式。

#### 系統資源管理

若未適當限制你的 API 可使用的資源量（_例如_ CPU 或記憶體），可能會損及 API 的回應能力與可用性，使其容易受到 DoS 攻擊。部分限制可以在作業系統層級完成。

在 Linux 上，可以結合使用[控制群組（cgroups）](https://en.wikipedia.org/wiki/Cgroups)、[使用者限制（ulimits）](https://linuxhint.com/linux_ulimit_command/)，以及 [Linux 容器（LXC）](https://linuxcontainers.org/lxc/security/)。

不過，容器化平台往往讓這項工作容易得多。關於使用容器時如何防止 DoS，請參閱 [Docker 安全 Cheat Sheet](Docker_Security_Cheat_Sheet.md#rule-7-limit-resources-memory-cpu-file-descriptors-processes-restarts) 中的資源限制章節。

### 存取控制

為確保 GraphQL API 具備適當的存取控制，請執行以下事項：

- 一律驗證請求者是否被授權檢視或變更／修改其所請求的資料。這可以透過 [RBAC](Authorization_Cheat_Sheet.md#prefer-attribute-and-relationship-based-access-control-over-rbac) 或其他存取控制機制完成。
    - 這將防止 [IDOR](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md) 問題，包括 [BOLA](https://github.com/OWASP/API-Security/blob/master/editions/2019/en/0xa1-broken-object-level-authorization.md) 與 [BFLA](https://github.com/OWASP/API-Security/blob/master/editions/2019/en/0xa5-broken-function-level-authorization.md)。
- 在邊（edge）與節點（node）上都強制執行授權檢查（請參閱此[錯誤報告](https://hackerone.com/reports/489146)範例，其中節點沒有授權檢查，但邊有）。
- 使用[介面（Interfaces）](https://graphql.org/learn/schema/#interfaces)與[聯集（Unions）](https://graphql.org/learn/schema/#union-types)建立結構化、階層式的資料型別，可依請求者權限回傳較多或較少的物件屬性。
- 查詢與 Mutation 的 [Resolver](https://graphql.org/learn/execution/#root-fields-resolvers) 可用來執行存取控制驗證，可能搭配一些 RBAC 中介軟體。
- 在任何正式環境或可公開存取的環境中，於系統範圍[停用 introspection 查詢](https://graphql.org/learn/security/#introspection)。
- 在正式環境或可公開存取的環境中，停用 [GraphiQL](https://github.com/graphql/graphiql) 與其他類似的結構描述探索工具。

#### 一般資料存取

GraphQL 請求包含一個或多個物件的直接 ID，以便擷取或修改它們，是很常見的事。例如，對某張圖片的請求可能包含該 ID，而這個 ID 實際上就是該圖片在資料庫中的主鍵。如同任何請求一樣，伺服器必須驗證呼叫者是否有權存取其所請求的物件。但有時開發者會誤以為，持有物件的 ID 就代表呼叫者應該有存取權。在這種情況下未能驗證請求者的存取權，稱為[物件層級驗證失效（Broken Object Level Authentication）](https://github.com/OWASP/API-Security/blob/master/editions/2019/en/0xa1-broken-object-level-authorization.md)，也稱為 [IDOR](Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)。

GraphQL API 有可能支援以物件的 ID 存取物件，即使這並非預期。有時查詢物件中會有 `node` 或 `nodes`，或兩者皆有的欄位，而這些可用來以 `ID` 直接存取物件。你可以在命令列中執行下列指令，檢查你的結構描述是否有這些欄位（假設 `schema.json` 包含你的 GraphQL 結構描述）：`cat schema.json | jq ".data.__schema.types[] | select(.name==\"Query\") | .fields[] | .name" | grep node`。從結構描述中移除這些欄位應該就能停用該功能，但你仍應一律套用適當的授權檢查，以驗證呼叫者有權存取其所請求的物件。

#### 查詢存取（資料擷取）

[Detectify 對 New Relic 的揭露](https://labs.detectify.com/crowdsource-community/graphql-abuse-bypass-account-level-permissions-through-parameter-smuggling/)說明了為什麼欄位存取必須遵守帳號權限。

作為 GraphQL API 的一部分，會有各種可回傳的資料欄位。需要考慮的一件事是，你是否希望對這些欄位有不同層級的存取。例如，你可能只希望某些消費者能擷取特定的資料欄位，而不是允許所有消費者擷取所有可用欄位。這可以透過在程式碼中加入檢查來完成，確保請求者應該能夠讀取其嘗試擷取的欄位。

#### Mutation 存取（資料操作）

關於原始的案例研究，請參閱 [Pen Test Partners 對 WordPress GraphQL 的揭露](https://www.pentestpartners.com/security-blog/pwning-wordpress-graphql/)。

除了最常見的資料擷取用途外，GraphQL 還支援 mutation，也就是對資料的操作。如果 API 實作／允許 mutation，可能就需要設置存取控制，以限制哪些消費者（如果有的話）可以透過 API 修改資料。需要 mutation 存取控制的設置，包括只打算讓請求者唯讀存取的 API，或只有特定對象才應能修改特定欄位的 API。

### 批次攻擊

GraphQL 支援批次請求，也稱為[查詢批次（query batching）](https://www.apollographql.com/blog/batching-client-graphql-queries)。這讓呼叫者可以在單一網路呼叫中，批次處理多個查詢，或批次請求多個物件實例，因而可能發生所謂的[批次攻擊](https://lab.wallarm.com/graphql-batching-attack/)。這是一種 GraphQL 特有的暴力破解攻擊，通常能讓攻擊更快、更不易被偵測。以下是最常見的查詢批次方式：

```javascript
[
  {
    query: < query 0 >,
    variables: < variables for query 0 >,
  },
  {
    query: < query 1 >,
    variables: < variables for query 1 >,
  },
  {
    query: < query n >
    variables: < variables for query n >,
  }
]
```

以下是一個單一批次 GraphQL 呼叫的查詢範例，請求 `droid` 物件的多個不同實例：

```javascript
query {
  droid(id: "2000") {
    name
  }
  second:droid(id: "2001") {
    name
  }
  third:droid(id: "2002") {
    name
  }
}
```

在這個例子中，它可用來以極少的網路請求，列舉儲存在伺服器上的每一個可能的 `droid` 物件；而在標準的 REST API 中，請求者需要為每個想請求的不同 `droid` ID 提交不同的網路請求。這類攻擊可能導致下列問題：

- 應用層級的 DoS 攻擊 - 單一網路呼叫中大量的查詢或物件請求，可能使資料庫卡住，或耗盡其他可用資源（_例如_ 記憶體、CPU、下游服務）。
- 列舉伺服器上的物件，例如使用者、電子郵件與使用者 ID。
- 暴力破解密碼、雙因素驗證碼（OTP）、工作階段權杖，或其他敏感的值。
- WAF、RASP、IDS/IPS、SIEM 或其他安全工具很可能偵測不到這些攻擊，因為它們看起來只是單一請求，而不是大量的網路流量。
- 這種攻擊很可能繞過 Nginx 等工具或其他代理／閘道上既有的速率限制，因為它們依賴的是原始的請求數量。

#### 緩解批次攻擊

為了緩解這類攻擊，你應該在程式碼層級對傳入的請求設定限制，使其能依每個請求套用。主要有 3 種選項：

- 在程式碼中加入物件請求的速率限制
- 對敏感物件禁止批次
- 限制可同時執行的查詢數量

一種選項是在程式碼層級建立速率限制，限制呼叫者可請求多少物件。這表示後端會追蹤呼叫者已請求了多少不同的物件實例，因此即使他們把物件請求批次放在單一網路呼叫中，在請求太多物件之後也會被封鎖。這複製了 WAF 或其他工具會做的網路層級速率限制。

另一種選項是對你不希望被暴力破解的敏感物件禁止批次，例如使用者名稱、電子郵件、密碼、OTP、工作階段權杖等。這樣一來，攻擊者就被迫像攻擊 REST API 那樣攻擊該 API，對每個物件實例發出不同的網路呼叫。這並未被原生支援，因此需要自訂解決方案。不過一旦設置了這項控制，其他標準控制就能正常運作，幫助防止任何暴力破解。

限制可批次並同時執行的操作數量，是緩解導致 DoS 的 GraphQL 批次攻擊的另一種選項。不過這不是萬靈丹，應與其他方法搭配使用。

### 安全設定

預設情況下，大多數 GraphQL 實作都有一些應該更改的不安全預設設定：

- 不要回傳過多的錯誤訊息（_例如_ 停用堆疊追蹤與除錯模式）。
- 依你的需求，停用或限制 Introspection 與 GraphiQL。
- 在 introspection 被停用時，仍會建議拼錯的欄位

#### Introspection + GraphiQL

GraphQL 通常預設啟用 introspection 和／或 GraphiQL，且不需要驗證。這讓你的 API 的消費者可以得知關於你的 API、結構描述、mutation、已棄用欄位，以及有時不希望公開的「私有欄位」的一切。

如果你的 API 設計給外部客戶端使用，這可能是預期的設定，但如果 API 設計為僅供內部使用，這也可能成為問題。雖然不建議以隱匿求安全（security by obscurity），但考慮移除 Introspection 以避免任何洩漏，可能是個好主意。
如果你的 API 是公開使用的，你可能要考慮對未經驗證或未獲授權的使用者停用它。

對於內部 API，最簡單的做法是在系統範圍直接停用 introspection。請參閱 [Apollo Server 的 `introspection` 選項](https://www.apollographql.com/docs/apollo-server/api/apollo-server#introspection)，或查閱你所用 GraphQL 實作的文件，了解如何完全停用 introspection。如果你的實作並未原生支援停用 introspection，或你想讓某些消費者／角色擁有這項存取權，你可以在你的服務中建立過濾器，只允許經核准的消費者存取 introspection 系統。

請記住，即使 introspection 被停用，攻擊者仍然可以透過暴力破解來猜測欄位。此外，GraphQL 有一項內建功能，當請求者提供的欄位名稱與某個現有欄位相似（但不正確）時，會回傳提示（_例如_ 請求中有 `usr`，回應會詢問 `Did you mean "user?"`）。如果你已停用 introspection，應考慮停用這項功能以降低暴露程度，但並非所有 GraphQL 實作都支援這樣做。[Shapeshifter](https://github.com/szski/shapeshifter) 是[應該能做到這點](https://www.youtube.com/watch?v=NPDp7GHmMa0&t=2580)的一個工具。

_**停用 Introspection - Java**_

```Java
GraphQLSchema schema = GraphQLSchema.newSchema()
    .query(StarWarsSchema.queryType)
    .fieldVisibility( NoIntrospectionGraphqlFieldVisibility.NO_INTROSPECTION_FIELD_VISIBILITY )
    .build();
```

_**停用 Introspection 與 GraphiQL - JavaScript**_

對於使用[已棄用的 `express-graphql` 中介軟體](https://github.com/graphql/express-graphql#this-library-is-deprecated)的既有應用程式，此範例假設 `NoIntrospection` 是一個已匯入的、拒絕 introspection 的驗證規則。新的應用程式請使用有持續維護的伺服器實作。

```javascript
app.use('/graphql', graphqlHTTP({
  schema: MySessionAwareGraphQLSchema,
  validationRules: [NoIntrospection],
  graphiql: process.env.NODE_ENV === 'development',
}));
```

#### 不要回傳過多的錯誤

正式環境中的 GraphQL API 不應回傳堆疊追蹤，也不應處於除錯模式。如何做到取決於實作，但使用中介軟體是更好地控制伺服器所回傳錯誤的一種常見方式。若要在 Apollo Server 中[省略堆疊追蹤](https://www.apollographql.com/docs/apollo-server/data/errors/)，請將 `includeStacktraceInErrorResponses: false` 傳入其建構函式。未指定此選項時，`NODE_ENV=production` 或 `NODE_ENV=test` 預設會抑制堆疊追蹤；錯誤訊息仍需另外遮罩。不過，如果你想在內部記錄堆疊追蹤而不回傳給使用者，請參閱[這裡](https://www.apollographql.com/docs/apollo-server/data/errors/#masking-and-logging-errors)，了解如何遮罩並記錄錯誤，讓開發者可取得，而 API 的呼叫者看不到。

## 參考資料

- [GraphQL：安全](https://graphql.org/learn/security/)
- [GraphQL：授權](https://graphql.org/learn/authorization/)
