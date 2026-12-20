# gRPC 安全 Cheat Sheet

## 簡介

gRPC（gRPC Remote Procedure Call，遠端程序呼叫）是一個高效能、與程式語言無關的 RPC 框架，使用 HTTP/2 進行傳輸，並以 Protocol Buffers 進行序列化。gRPC 為微服務與分散式系統帶來顯著的效能優勢，但也引入了與傳統 REST API 不同的獨特安全挑戰。

以下各節涵蓋保護 gRPC 服務免受常見攻擊途徑侵害的基本安全控制措施。

## 傳輸安全

### 正式環境務必使用 TLS

正式環境的部署需要 TLS 加密，以防範竊聽與中間人攻擊。

```go
// Go - Secure server with TLS
creds, err := credentials.NewServerTLSFromFile(certFile, keyFile)
if err != nil {
    log.Fatalf("Failed to load TLS credentials: %v", err)
}
s := grpc.NewServer(grpc.Creds(creds))
```

請設定 TLS 1.2 或更高版本，搭配強式加密套件（cipher suite），並停用弱協定與弱加密演算法。建議使用[搭配 `X25519MLKEM768` 的 TLS 1.3](Transport_Layer_Security_Cheat_Sheet.md#set-the-appropriate-diffie-hellman-groups)。

### 服務對服務通訊實作雙向 TLS（mTLS）

設定伺服器要求並驗證客戶端憑證。下列客戶端設定會出示自己的憑證並驗證伺服器。

```go
// Go - mTLS client configuration
cert, err := tls.LoadX509KeyPair(clientCertFile, clientKeyFile)
caCert, err := ioutil.ReadFile(caCertFile)
caCertPool := x509.NewCertPool()
caCertPool.AppendCertsFromPEM(caCert)

creds := credentials.NewTLS(&tls.Config{
    Certificates: []tls.Certificate{cert},
    RootCAs:      caCertPool,
})
conn, err := grpc.Dial(address, grpc.WithTransportCredentials(creds))
```

使用短效期憑證（90 天或更短）並搭配自動輪替，以限制金鑰遭洩漏時的影響。

## 驗證與授權

### 實作強式驗證

對每個受保護的服務方法實作驗證檢查。

#### 以權杖為基礎的驗證

下列[一元（unary）伺服器攔截器](https://pkg.go.dev/google.golang.org/grpc#UnaryServerInterceptor)僅示範一元 RPC 的驗證。請將它註冊到伺服器；受保護的串流 RPC 需要在叫用串流處理常式之前，於[串流伺服器攔截器](https://pkg.go.dev/google.golang.org/grpc#StreamServerInterceptor)中進行等效檢查。註冊一元攔截器並不會保護串流方法。

```go
// Go - JWT token validation interceptor
func authInterceptor(ctx context.Context, req interface{}, info *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (interface{}, error) {
    md, ok := metadata.FromIncomingContext(ctx)
    if !ok {
        return nil, status.Errorf(codes.Unauthenticated, "missing metadata")
    }
    
    tokens := md["authorization"]
    if len(tokens) == 0 {
        return nil, status.Errorf(codes.Unauthenticated, "missing authorization token")
    }
    
    token := strings.TrimPrefix(tokens[0], "Bearer ")
    if !validateJWT(token) {
        return nil, status.Errorf(codes.Unauthenticated, "invalid token")
    }
    
    return handler(ctx, req)
}
```

#### API 金鑰驗證

```go
// Go - API key validation
func validateAPIKey(ctx context.Context) error {
    md, ok := metadata.FromIncomingContext(ctx)
    if !ok {
        return status.Error(codes.Unauthenticated, "missing metadata")
    }
    
    keys := md["x-api-key"]
    if len(keys) == 0 || !isValidAPIKey(keys[0]) {
        return status.Error(codes.Unauthenticated, "invalid API key")
    }
    return nil
}
```

請實作權杖到期與更新機制，並使用短效期權杖（15 至 60 分鐘）。避免把憑證嵌入 gRPC 方法參數中，請改用 metadata 標頭。

### 強制執行細粒度授權

依據最小權限原則，實作方法層級的授權檢查。

```go
// Go - Role-based authorization
func authorizeMethod(ctx context.Context, methodName string, userRoles []string) error {
    requiredRole, exists := methodPermissions[methodName]
    if !exists {
        return status.Errorf(codes.PermissionDenied, "method not found")
    }
    
    for _, role := range userRoles {
        if role == requiredRole {
            return nil
        }
    }
    
    return status.Errorf(codes.PermissionDenied, "insufficient permissions")
}
```

記錄所有授權失敗，以偵測潛在的攻擊與合規違規。

## 輸入驗證與資料安全

### 驗證所有 Protocol Buffer 訊息

Protocol Buffers 提供型別安全，但不提供商業邏輯驗證。請務必在伺服器端執行徹底的驗證。

```protobuf
// Use protoc-gen-validate for automatic validation
syntax = "proto3";
import "validate/validate.proto";

message CreateUserRequest {
  string email = 1 [(validate.rules).string.email = true];
  string name = 2 [(validate.rules).string = {min_len: 1, max_len: 100}];
  int32 age = 3 [(validate.rules).int32 = {gte: 0, lte: 150}];
}
```

對字串輸入使用允許清單（allowlist）驗證，以防止非預期字元與注入嘗試。

### 防範注入攻擊

當使用者輸入被用於資料庫查詢或系統操作時，請謹慎驗證。

```go
// Go - Safe database query with parameterization
func getUserByEmail(email string) (*User, error) {
    if !isValidEmail(email) {
        return nil, errors.New("invalid email format")
    }
    
    query := "SELECT id, name, email FROM users WHERE email = ?"
    row := db.QueryRow(query, email)
    
    var user User
    err := row.Scan(&user.ID, &user.Name, &user.Email)
    return &user, err
}
```

資料庫操作請一律使用預備語句（prepared statement），以防範 [SQL 注入](SQL_Injection_Prevention_Cheat_Sheet.md)。

### 實作訊息大小限制

請在兩個方向上，為個別訊息設定適合應用程式的限制。在 grpc-go 中，伺服器的 [`MaxRecvMsgSize`](https://pkg.go.dev/google.golang.org/grpc#MaxRecvMsgSize) 預設已是 4 MiB。串流仍可能承載大量各自有效的訊息，因此每則訊息的限制並不能約束該串流的總資料量或處理工作量。

```go
// Go - Set message size limits
s := grpc.NewServer(
    grpc.MaxRecvMsgSize(4*1024*1024), // 4 MiB max receive
    grpc.MaxSendMsgSize(4*1024*1024), // 4 MiB max send
)
```

限制串流工作階段與訊息數量，以防止資源耗盡。請監控並強制執行每個串流的最大訊息數與最長工作階段持續時間。

## 速率限制與資源保護

### 實作請求速率限制

保護服務免於請求氾濫與資源耗盡。下列範例僅限制一元 RPC。請透過串流攔截器套用串流准入限制，並在串流內強制執行每則訊息的限制；只限制串流的建立，並不會限制在既有串流上傳送的訊息。

```go
// Go - Illustrative unary rate limiting with bounded entry count
import (
    "golang.org/x/time/rate"
    "sync"
    "time"
)

type RateLimiterStore struct {
    limiters map[string]*rateLimiterEntry
    mu       sync.RWMutex
}

type rateLimiterEntry struct {
    limiter  *rate.Limiter
    lastSeen time.Time
}

var store = &RateLimiterStore{
    limiters: make(map[string]*rateLimiterEntry),
}

func rateLimitInterceptor(ctx context.Context, req interface{}, info *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (interface{}, error) {
    clientIP := getClientIP(ctx)
    
    store.mu.Lock()
    entry, exists := store.limiters[clientIP]
    if !exists {
        if len(store.limiters) >= maxLimiterEntries {
            store.mu.Unlock()
            return nil, status.Error(codes.ResourceExhausted, "limiter capacity reached")
        }
        entry = &rateLimiterEntry{
            limiter:  rate.NewLimiter(rate.Limit(10), 20), // 10 req/sec, burst 20
            lastSeen: time.Now(),
        }
        store.limiters[clientIP] = entry
    }
    entry.lastSeen = time.Now()
    store.mu.Unlock()
    
    if !entry.limiter.Allow() {
        return nil, status.Errorf(codes.ResourceExhausted, "rate limit exceeded")
    }
    
    return handler(ctx, req)
}

// Cleanup old limiters periodically
func cleanupOldLimiters() {
    store.mu.Lock()
    defer store.mu.Unlock()
    
    cutoff := time.Now().Add(-time.Hour)
    for ip, entry := range store.limiters {
        if entry.lastSeen.Before(cutoff) {
            delete(store.limiters, ip)
        }
    }
}
```

請依據行程的記憶體預算，將 `maxLimiterEntries` 設定為正數上限。請將 `cleanupOldLimiters` 排入服務生命週期中執行；僅僅定義它並不會讓它執行。達到上限時，此示範會拒絕新的客戶端鍵值，同時保留既有的限制，因此請監控飽和狀況及其對合法客戶端的影響。客戶端鍵值應來自可信任的連線或已驗證的身分，而非任意的轉送標頭。

每個 [`rate.Limiter`](https://pkg.go.dev/golang.org/x/time/rate#Limiter) 只限制單一鍵值的事件；它並不會限制對應表中鍵值的數量。此儲存僅限單一行程使用。若限制必須跨多個副本生效，請使用持續維護的共用速率限制服務。

### 設定適當的逾時

設定逾時，以防止長時間執行的請求造成資源耗盡。

```go
// Go - Server-side timeout for resource protection
func (s *server) GetUser(ctx context.Context, req *pb.GetUserRequest) (*pb.User, error) {
    // Check if client already set a deadline
    if deadline, ok := ctx.Deadline(); ok && time.Until(deadline) < 5*time.Second {
        return processGetUser(ctx, req)
    }
    
    // Set defensive timeout to prevent resource exhaustion
    ctx, cancel := context.WithTimeout(ctx, 5*time.Second)
    defer cancel()
    
    return processGetUser(ctx, req)
}
```

請依你的使用情境，適當地同時設定客戶端與伺服器端的逾時。

## 錯誤處理與資訊洩漏

### 安全的錯誤回應

詳細的錯誤訊息可能向攻擊者洩漏系統內部資訊。請回傳一般性的錯誤訊息，並把詳細資訊記錄在伺服器端。

```go
// Go - Secure error handling
func (s *server) ProcessPayment(ctx context.Context, req *pb.PaymentRequest) (*pb.PaymentResponse, error) {
    if err := validatePayment(req); err != nil {
        // Log detailed error server-side
        log.Printf("Payment validation failed for user %s: %v", getUserID(ctx), err)
        // Return generic error to client
        return nil, status.Error(codes.InvalidArgument, "invalid payment request")
    }
    
    // Continue processing...
}
```

請使用適當的 gRPC 狀態碼：驗證失敗用 `UNAUTHENTICATED`，授權失敗用 `PERMISSION_DENIED`，驗證（validation）錯誤用 `INVALID_ARGUMENT`。

### 實作結構化日誌記錄

記錄安全事件，以協助偵測攻擊與調查事件。內容應包含驗證嘗試、授權失敗與可疑活動。

```go
// Go - Security event logging
func logSecurityEvent(event string, userID string, clientIP string, success bool) {
    log.Printf("SECURITY_EVENT: %s | User: %s | IP: %s | Success: %t | Time: %s",
        event, userID, clientIP, success, time.Now().UTC().Format(time.RFC3339))
}
```

請納入關聯 ID（correlation ID），以便在分散式服務之間追蹤請求，並確保日誌中不含密碼或權杖等敏感資料。

## 服務探索與反射

### 正式環境停用 gRPC 反射

gRPC 反射（reflection）允許客戶端在執行階段探索服務方法與訊息結構描述，對開發與除錯非常有價值。然而，這項能力也讓攻擊者取得關於你服務 API 介面的詳細資訊，使其更容易設計針對性攻擊。

```go
// Go - Conditional reflection (development only)
if os.Getenv("ENVIRONMENT") != "production" {
    reflection.Register(s)
}
```

### 安全的服務探索

服務探索機制需要保護，以防止攻擊者注入惡意的服務端點或攔截服務資訊。

**使用 mTLS 的 Consul：**

```go
consulConfig := &api.Config{
    Address:    "consul.example.com:8500",
    Scheme:     "https",
    TLSConfig: &api.TLSConfig{
        CertFile: "/path/to/client.crt",
        KeyFile:  "/path/to/client.key",
        CAFile:   "/path/to/ca.crt",
    },
}
```

**Kubernetes RBAC：**

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: grpc-service-discovery
rules:
- apiGroups: [""]
  resources: ["services", "endpoints"]
  verbs: ["get", "list", "watch"]
```

可使用 Istio 或 Linkerd 等服務網格（service mesh）方案，達成自動化 mTLS 與集中式安全政策。

## 監控與事件回應

### 實作安全監控

監控 gRPC 服務的安全事件與潛在攻擊。

應監控的主要指標：

- 每個方法與每個客戶端的請求速率
- 驗證與授權失敗率
- 錯誤率與錯誤類型
- 異常的流量模式

請為下列情況設定警示：

- 高驗證失敗率
- 嘗試存取不存在的方法
- 資源耗盡的模式

### 啟用分散式追蹤

跨微服務追蹤請求，以進行安全分析。

```go
// Go - OpenTelemetry tracing with security context
tracer := otel.Tracer("grpc-service")
ctx, span := tracer.Start(ctx, "grpc.method.call")
defer span.End()

span.SetAttributes(
    attribute.String("grpc.method", info.FullMethod),
    attribute.String("client.ip", getClientIP(ctx)),
)
```

## 測試與驗證

### 執行 gRPC 安全測試

在你的開發管線中納入 gRPC 專屬的安全測試。

測試類別：

- 繞過驗證的嘗試
- 授權邊界測試
- 輸入驗證與注入測試
- 速率限制的有效性
- 訊息大小限制的執行情形

使用 `grpcurl` 與自訂測試客戶端等工具驗證安全控制措施。

```bash
# Test authentication requirement
grpcurl -plaintext localhost:50051 list
grpcurl -plaintext localhost:50051 myservice.MyService/GetUser

# Test with invalid tokens
grpcurl -plaintext -H "authorization: Bearer invalid_token" \
  localhost:50051 myservice.MyService/GetUser
```

### 安全評估指引

- 測試所有 gRPC 方法是否具備適當的驗證與授權
- 驗證所有訊息欄位的輸入驗證
- 測試速率限制與資源耗盡的防護
- 驗證 TLS 設定與憑證處理
- 檢查錯誤訊息中是否有資訊洩漏

## 各語言的注意事項

### Go

- 使用攔截器處理橫切性的安全議題
- 善用 `context` 套件傳遞請求範圍內的安全資訊
- 明確設定 TLS：Go 的 gRPC 需要手動設定 TLS

### Java

- 善用 Java 豐富的安全生態系（Spring Security 等）
- 為 TLS 設定妥善設定 Netty
- 確保支援 HTTP/2 所需的 ALPN

### Python

- 驗證所有輸入，因為 Python 的動態型別可能隱藏型別問題
- 使用安全的憑證管理方式來儲存憑證
- 在高併行情境下，注意 GIL 的限制

### C# (.NET)

- 善用 ASP.NET Core 內建的安全功能
- 在服務方法上使用 `[Authorize]` 屬性
- 在正式環境中正確設定 HTTPS

## 參考資料

- [gRPC Authentication Documentation](https://grpc.io/docs/guides/auth/)
- [gRPC: Deadlines](https://grpc.io/docs/guides/deadlines/)
- [gRPC: Reflection](https://grpc.io/docs/guides/reflection/)
