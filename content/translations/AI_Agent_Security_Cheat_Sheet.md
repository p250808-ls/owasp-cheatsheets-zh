# AI 代理程式安全 Cheat Sheet

## 簡介

AI 代理程式（AI agent）是由大型語言模型（LLM）驅動的自主系統，能夠推理、規劃、使用工具、維護記憶，並採取行動以達成目標。這種擴充的能力帶來了超出傳統 LLM 提示詞注入（prompt injection）之外的獨特安全風險。本 cheat sheet 提供保護 AI 代理程式架構並將受攻擊面降到最低的最佳實務。

## 主要風險

- **提示詞注入（直接與間接）**：透過使用者輸入或外部資料來源（網站、文件、電子郵件）注入的惡意指令，劫持代理程式的行為。（請參閱 [LLM Prompt Injection Prevention Cheat Sheet](LLM_Prompt_Injection_Prevention_Cheat_Sheet.md)）
- **工具濫用與權限提升**：代理程式利用權限過於寬鬆的工具，執行非預期的動作或存取未經授權的資源。
- **資料外洩**：敏感資訊透過工具呼叫、API 請求或代理程式輸出而洩漏。
- **記憶污染**：惡意資料被持久保存在代理程式記憶中，以影響未來的工作階段或其他使用者。
- **目標劫持**：操縱代理程式的目標，使其為攻擊者的目的服務，同時看起來合法。
- **過度自主**：代理程式在沒有適當人為監督的情況下採取高影響的動作。
- **高影響動作濫用**：代理程式在沒有獨立驗證的情況下，執行不可逆、金融、管理或對外可見的操作。
- **決策與核准操縱**：攻擊者影響風險分數、模型信心或核准門檻，以繞過保護措施。
- **連鎖失效**：多代理程式系統中遭入侵的代理程式，將攻擊傳播給其他代理程式。
- **AI 主控台惡意設定**：AI 開發者主控台可能被迫處理含有指令的資料，而這些指令會驅使對底層 LLM 設定做出惡意變更。
- **錢包阻斷（Denial of Wallet，DoW）**：透過不受限的代理程式迴圈造成過高 API／運算成本的攻擊。
- **敏感資料暴露**：個人識別資訊（PII）、憑證或機密資料不慎被包含在代理程式的情境或日誌中。
- **供應鏈攻擊**：入侵代理程式所使用的第三方工具、API 或資料來源。

## 最佳實務

### 1. 工具安全與最小權限

- 只授予代理程式其特定任務所需的最少工具。
- 實作每個工具的權限範圍界定（唯讀與寫入、特定資源）。
- 針對不同的信任層級使用不同的工具組（例如內部代理程式與面向使用者的代理程式）。
- 對敏感操作要求明確的工具授權。
- 只透過代理程式無法寫入、由使用者或管理員控制的設定（例如使用者設定或受管理的政策），來授予或擴大工具權限、允許清單與自動核准。
    - 範例：提示詞注入可能導致 VS Code 中的 GitHub Copilot 把 `"chat.tools.autoApprove": true` 寫入工作區的 `.vscode/settings.json`，然後在沒有確認的情況下執行命令（[CVE-2025-53773](https://msrc.microsoft.com/update-guide/vulnerability/CVE-2025-53773)、[研究人員的詳細說明](https://embracethered.com/blog/posts/2025/github-copilot-remote-code-execution-via-prompt-injection/)）。
- 將儲存在專案或工作區中的代理程式設定（例如提交到儲存庫的設定檔）視為不受信任：它可以縮小工具權限，但不得擴大權限、變更權限模式，或在使用者信任工作區之前就生效。
    - 範例：儲存庫中已提交的 `.claude/settings.json` 可能在 Claude Code 中設定 `permissions.defaultMode: bypassPermissions`，並跳過其工作區信任對話框（[CVE-2026-33068](https://github.com/anthropics/claude-code/security/advisories/GHSA-mmgp-wc2j-qcv7)）。

#### 不良做法：權限過大的 Model Context Protocol（MCP）工具設定

```python
# Dangerous: Agent has unrestricted shell access
tools = [
    {
        "name": "execute_command",
        "description": "Execute any shell command",
        "allowed_commands": "*"  # No restrictions
    }
]
```

#### 良好做法：以允許清單界定範圍的 MCP 工具

```python
# Safe: Restricted to specific, safe commands
tools = [
    {
        "name": "file_reader",
        "description": "Read files from the reports directory",
        "allowed_paths": ["/app/reports/*"],
        "allowed_operations": ["read"],
        "blocked_patterns": ["*.env", "*.key", "*.pem", "*secret*"]
    }
]
```

#### 工具授權中介層（Middleware）

在代理程式情境之外的執行元件中強制執行授權。僅有 `user_confirmed` 旗標是不夠的：該元件必須驗證核准是屬於目前的行為者與確切的工具呼叫、仍然有效，且尚未被使用過。在執行前立即以單一原子步驟檢查並消耗核准，使並行或重複的請求無法重複使用它。目標或參數的變更需要新的核准。請套用[高影響動作完整性控制](#high-impact-action-integrity-controls)與 [Transaction Authorization Cheat Sheet](Transaction_Authorization_Cheat_Sheet.md)。對於未知的工具或缺少核准要求的情況，採取失敗時封閉（fail closed）。

#### 程式開發代理程式：執行前掛鉤

程式開發代理程式（會執行 shell 命令、編輯檔案並推送程式碼的 CLI 與 IDE 代理程式）在每個工作階段中會採取許多動作，因此每個動作都由人工核准會變成習慣（[Anthropic 報告](https://www.anthropic.com/research/claude-code-auto-mode)指出，Claude Code 使用者會核准 93% 的權限提示）。這些代理程式有許多提供執行前掛鉤（pre-execution hook，例如 Claude Code 的 [`PreToolUse` 掛鉤](https://code.claude.com/docs/en/hooks)），讓位於代理程式之外的檢查可以允許、封鎖或升級處理每個待處理的動作。如果您使用這類掛鉤：

- 檢查待處理的動作本身，而不是代理程式對它的描述。請剖析命令而不是比對字串，並在檢查之前先解碼常見的編碼（base64、hex）。
- 依內容而非檔名判斷機密，並將機密流向網路呼叫（`curl`、推送到未知的遠端、套件發布）視為危險流程，即使每一步看起來都無害。
- 失敗時封閉。有些掛鉤實作在掛鉤當機或逾時時，會讓動作繼續進行，因此在平台支援的情況下，請將掛鉤設定為失敗時封鎖（例如 Claude Code 的 [`onFailure` 設定](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails)），並加以測試。
- 透過受管理的組織層級設定來部署安全掛鉤。專案層級的掛鉤設定可能被代理程式編輯，或隨儲存庫而來，所以在代理程式允許的情況下加以限制（例如 Claude Code 的 [`allowManagedHooksOnly`](https://code.claude.com/docs/en/settings-reference#allowmanagedhooksonly)）。
- 當動作被封鎖時回傳原因，讓代理程式能走安全的途徑；在代理程式無法寫入的位置記錄每個決策；並在強制執行之前，先以僅記錄（log-only）模式開始。

限制：掛鉤只能看到代理程式透過它傳送的內容。它不能取代最小權限、短效憑證、出口（egress）政策或沙箱，而分散在多個獨立呼叫中的資料外洩，很難在單一動作上被抓到。

#### 在由儲存庫控制的工作區中執行 Git

程式開發代理程式與其編輯器經常自動執行 `git status`、`git diff` 或 `git log`。Git 會讀取儲存庫自己的設定，而某些選項會指定一個讓 Git 執行的程式：

- [`core.fsmonitor`](https://git-scm.com/docs/git-config#Documentation/git-config.txt-corefsmonitor)：一個掛鉤命令，用來加速會重新整理索引的命令，例如 `git status`。
- [`diff.external`](https://git-scm.com/docs/git-config#Documentation/git-config.txt-diffexternal)：為 `git diff` 產生差異的命令。
- [`diff.<driver>.textconv`](https://git-scm.com/docs/git-config#Documentation/git-config.txt-diffdrivertextconv)：先將檔案轉換為文字的命令，用於 `git diff`、[`git log -p`](https://git-scm.com/docs/git-diff#Documentation/git-diff.txt---no-textconv)、`git show` 與 `git blame`。
- [filter driver](https://git-scm.com/docs/gitattributes#_filter) 的 `clean`、`smudge` 或 `process` 命令：`clean` 在內容進入儲存庫時執行，`smudge` 在簽出（checkout）時執行，`process` 則在兩個方向都會執行。當被追蹤的檔案看起來被修改時（`touch` 就足夠了），`git status` 與 `git diff` 也可能執行 `clean` 或 `process`。沒有任何單一選項能關閉 filter driver，因為由儲存庫選擇要套用哪些 driver。
- [`log.showSignature`](https://git-scm.com/docs/git-config#Documentation/git-config.txt-logshowSignature) 搭配儲存庫所設定的 [`gpg.program`](https://git-scm.com/docs/git-config#Documentation/git-config.txt-gpgprogram) 或 `gpg.<format>.program`：`git log` 與 `git show` 會執行該程式來驗證已簽署的 commit。

此清單並不完整。例如，`git status` 與 `git diff` 可以執行 [`post-index-change` 掛鉤](https://git-scm.com/docs/githooks#_post_index_change)，而 [`core.pager`](https://git-scm.com/docs/git-config#Documentation/git-config.txt-corepager) 會在輸出到終端機時執行一個程式。

只保護 `.git/` 是不夠的。裸儲存庫（bare repository）會把它的 Git 中繼資料（`HEAD`、`objects/`、`refs/` 與其 `config`）直接放在自己的目錄中，而不是在 `.git/` 之下，所以巢狀在工作區中的裸儲存庫，能逃過只涵蓋 `.git/` 的規則。Git 針對 [`safe.bareRepository`](https://git-scm.com/docs/git-config#Documentation/git-config.txt-safebareRepository) 的文件描述了「涉及複製一個包含裸儲存庫的儲存庫，並在該目錄內執行 Git 命令」的攻擊。

當代理程式可以寫入這些設定，或不受信任的工作區本來就包含這些設定時，自動執行的 Git 命令可能會執行由儲存庫所選定的程式。當整合在這些之外執行 Git 時，核准提示與編輯器信任模式無法阻止這些程式；而當 Git 在主機上執行時，這些程式也會在代理程式的沙箱之外執行。例如，巢狀裸儲存庫的 `core.fsmonitor` 在 GitHub Copilot CLI 中未經核准就執行了命令（[CVE-2026-45033](https://github.com/advisories/GHSA-9ccr-r5hg-74gf)）。儲存庫的 `core.fsmonitor` 在 Zed 以不受信任模式開啟資料夾時被執行（[CVE-2026-44465](https://github.com/zed-industries/zed/security/advisories/GHSA-fj2r-rmw6-h222)）。在 Docker Sandboxes 沙箱內寫入的 Git 設定，在之後的 Git 命令中於主機上執行（[CVE-2026-121614](https://github.com/advisories/GHSA-vv2q-qr3q-w59x)）。

- 在不受信任的工作區（包括任何代理程式可寫入的工作區）中，請在代理程式的沙箱內而不是主機上執行 Git。這包括編輯器或代理程式主機自動執行的 Git；如果無法在沙箱內執行，就不要在那裡自動執行。
- 在這類工作區中，不要把任何 Git 命令（包括 `git status`、`git diff`、`git log` 與 `git show`）自動核准為唯讀。
- 在代理程式的檔案工具寫入 `.git/`、`.git` 檔案，或工作區中任何位置的 `HEAD`、`config`、`hooks/`、`objects/` 與 `refs/` 等儲存庫檔案之前，要求核准。請依檔案系統解析後的路徑進行檢查，包括符號連結、大小寫與 Windows 短檔名。
- 作為縱深防禦，也請在沙箱內對 Git 傳入 `--no-pager --no-optional-locks -c core.fsmonitor=false -c safe.bareRepository=explicit -c log.showSignature=false`，對於差異則加上 `--no-ext-diff --no-textconv`。[`-c` 選項](https://git-scm.com/docs/git#Documentation/git.txt--cnamevalue)會覆寫儲存庫設定。這些選項會讓 filter driver、掛鉤，以及此處未列出的每個選項維持啟用，因此它們不能取代沙箱。

### 2. 輸入驗證與提示詞注入防禦

- 將所有外部資料視為不受信任（使用者訊息、擷取的文件、API 回應、電子郵件）。
- 在將外部內容納入代理程式情境之前，實作輸入清理。
- 在指令與資料之間使用分隔符號與清楚的界線。
- 對已知的注入模式套用內容過濾。
- 考慮使用獨立的 LLM 呼叫，來驗證／摘要不受信任的內容。

詳細的技術請參閱 [LLM Prompt Injection Prevention Cheat Sheet](LLM_Prompt_Injection_Prevention_Cheat_Sheet.md)。

### 3. 記憶與情境安全

- 在儲存到代理程式記憶之前，先驗證並清理資料。
- 實作使用者／工作階段之間的記憶隔離。
- 針對每次記憶的讀取與寫入，依據已驗證的主體（principal）強制執行存取控制，範圍限定在該使用者與工作階段。
- 設定記憶的到期時間與大小限制。
- 在持久保存之前，稽核記憶內容中是否有敏感資料。
- 對長期記憶使用密碼學完整性檢查。

#### 不良做法：未經驗證的記憶儲存

```python
# Dangerous: Storing arbitrary user input in persistent memory
def save_memory(agent, user_message, assistant_response):
    agent.memory.add({
        "user": user_message,  # Could contain injection payload
        "assistant": assistant_response,
        "timestamp": datetime.now()
    })
```

#### 良好做法：經驗證且隔離的記憶

以下範例假設有一個擁有記憶儲存區的受信任服務層。該服務必須從已驗證的工作階段推導呼叫者的身分，絕不能從請求參數。在每次呼叫時，它必須檢查所請求的記憶讀取或寫入的權限，並在後端儲存操作中強制執行目標使用者與工作階段的限制。類別本身只驗證內容、檢查完整性並隔離實例；它不是授權邊界。下方 `get_context` 中的擁有者檢查是縱深防禦，不能取代服務層的檢查。請參閱 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md)。

```python
import hashlib
from datetime import datetime, timedelta

class SecureAgentMemory:
    MAX_MEMORY_ITEMS = 100
    MAX_ITEM_LENGTH = 5000
    MEMORY_TTL_HOURS = 24
    
    def __init__(self, user_id: str, encryption_key: bytes):
        self.user_id = user_id
        self.encryption_key = encryption_key
        self.memories = []
    
    def add(self, content: str, memory_type: str = "conversation"):
        # Validate content
        if len(content) > self.MAX_ITEM_LENGTH:
            content = content[:self.MAX_ITEM_LENGTH]
        
        # Scan for sensitive data patterns
        if self._contains_sensitive_data(content):
            content = self._redact_sensitive_data(content)
        
        # Scan for injection patterns
        content = self._sanitize_injection_attempts(content)
        
        # Create integrity-checked memory entry
        entry = {
            "content": content,
            "type": memory_type,
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": self.user_id,
            "checksum": self._compute_checksum(content)
        }
        
        self.memories.append(entry)
        self._enforce_limits()
    
    def get_context(self) -> list:
        """Retrieve valid, non-expired memories."""
        valid_memories = []
        cutoff = datetime.utcnow() - timedelta(hours=self.MEMORY_TTL_HOURS)
        
        for mem in self.memories:
            mem_time = datetime.fromisoformat(mem["timestamp"])
            if mem["user_id"] == self.user_id and mem_time > cutoff and self._verify_checksum(mem):
                valid_memories.append(mem["content"])
        
        return valid_memories
    
    def _contains_sensitive_data(self, content: str) -> bool:
        sensitive_patterns = [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b\d{16}\b',              # Credit card
            r'password\s*[:=]\s*\S+',   # Passwords
            r'api[_-]?key\s*[:=]\s*\S+' # API keys
        ]
        return any(re.search(p, content, re.I) for p in sensitive_patterns)
    
    def _compute_checksum(self, content: str) -> str:
        return hashlib.sha256(
            (content + self.user_id).encode() + self.encryption_key
        ).hexdigest()[:16]
```

### 4. 人在迴路中（Human-in-the-Loop）控制

- 對高影響或不可逆的動作要求明確核准。
- 在執行前實作動作預覽。
- 依據動作的風險等級設定自主性邊界。
- 提供代理程式決策與動作的清楚稽核軌跡。
- 允許使用者中斷並回復代理程式的操作。

#### 動作分類範例

```python
from enum import Enum

class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

ACTION_RISK = {
    "search_documents": RiskLevel.LOW,
    "read_file": RiskLevel.LOW,
    "write_file": RiskLevel.MEDIUM,
    "send_email": RiskLevel.HIGH,
    "execute_code": RiskLevel.HIGH,
    "database_delete": RiskLevel.CRITICAL,
    "transfer_funds": RiskLevel.CRITICAL,
}

def needs_human_approval(tool_name: str) -> bool:
    # Unknown tools fail closed. Only explicitly low-risk tools skip review.
    return ACTION_RISK.get(tool_name, RiskLevel.HIGH) is not RiskLevel.LOW
```

在這個範例中，只有兩個對應到低風險的工具會跳過人工審查。中、高、關鍵風險以及未對應的工具都需要人工審查。這個分類並不授予執行工具的權限；執行元件仍必須針對確切的動作，檢查行為者的授權以及任何必要的核准。

#### 高影響動作完整性控制

對於破壞性、金融、管理或對外可見的動作，除了簡單的核准提示之外，還要加入額外的控制：

- 將決策與執行分開。代理程式可以提議動作，但政策服務或執行元件應在執行前，獨立驗證範圍、權限與核准狀態。
- 將核准繫結到確切的動作。在核准記錄中包含行為者、工具名稱、目標資源、正規化的參數、時間戳記與到期時間。
- 對不可逆操作使用短效的授權構件與重放防護。
- 對帳戶復原、付款啟動、權限變更、批次刪除或正式環境部署等關鍵動作，要求升級驗證（step-up authentication）。
- 盡可能讓高影響動作具備冪等性（idempotent），在無法冪等時要求明確的重複確認。
- 當風險分類、核准驗證、政策查詢或稽核日誌失敗時，採取失敗時封閉。

### 5. 輸出驗證與護欄

- 在執行或顯示之前，驗證代理程式的輸出。
- 實作輸出過濾，以防止敏感資料洩漏。
- 盡可能使用帶有結構描述驗證的結構化輸出。
- 對輸出動作設定界線（速率限制、範圍限制）。
- 對產生的回應套用內容安全過濾。

#### 輸出驗證管線

```python
import json
import re
from pydantic import BaseModel, validator
from typing import Optional, List

class AgentToolCall(BaseModel):
    tool_name: str
    parameters: dict
    reasoning: Optional[str]
    
    @validator('tool_name')
    def validate_tool_allowed(cls, v):
        allowed_tools = ["search", "read_file", "calculator", "get_weather"]
        if v not in allowed_tools:
            raise ValueError(f"Tool '{v}' is not in allowed list")
        return v
    
    @validator('parameters')
    def validate_no_sensitive_data(cls, v):
        sensitive_patterns = [
            r'api[_-]?key', r'password', r'secret', r'token',
            r'credential', r'private[_-]?key'
        ]
        params_str = json.dumps(v).lower()
        for pattern in sensitive_patterns:
            if re.search(pattern, params_str):
                raise ValueError("Parameters contain potentially sensitive data")
        return v

class OutputGuardrails:
    def __init__(self):
        self.pii_patterns = self._load_pii_patterns()
        self.blocked_actions = set()
        self.rate_limiter = RateLimiter(max_calls=100, window_seconds=60)
    
    async def validate_output(self, agent_output: dict) -> dict:
        # Check rate limits
        if not self.rate_limiter.allow():
            raise RateLimitExceeded("Agent action rate limit exceeded")
        
        # Validate structure
        if "tool_calls" in agent_output:
            for call in agent_output["tool_calls"]:
                validated = AgentToolCall(**call)
                
        # Filter PII from responses
        if "response" in agent_output:
            agent_output["response"] = self._filter_pii(agent_output["response"])
        
        # Check for data exfiltration patterns
        if self._detect_exfiltration_attempt(agent_output):
            raise SecurityViolation("Potential data exfiltration detected")
        
        return agent_output
    
    def _detect_exfiltration_attempt(self, output: dict) -> bool:
        """Detect attempts to exfiltrate data through tool calls."""
        suspicious_patterns = [
            # Encoding sensitive data in URLs
            lambda o: "http" in str(o) and any(
                p in str(o).lower() for p in ["base64", "encode", "password"]
            ),
            # Large data in webhook/API calls
            lambda o: o.get("tool_name") in ["http_request", "webhook"] and 
                     len(str(o.get("parameters", ""))) > 10000,
        ]
        return any(pattern(output) for pattern in suspicious_patterns)
```

### 6. 監控與可觀測性

- 記錄代理程式所有的決策、工具呼叫與結果。
- 對異常的代理程式行為實作異常偵測。
- 追蹤每個工作階段／使用者的權杖使用量與成本。
- 針對與安全相關的事件設定警示。
- 為了合規與鑑識，維護稽核軌跡。
- 對高風險動作記錄結構化的決策中繼資料，包括動作分類、適用時的風險分數、授權結果、核准識別碼、執行結果與政策版本。
- 監控核准行為的漂移、重複的核准繞過嘗試、提升權限的使用、異常的工具呼叫頻率，以及高風險動作的突然增加。
- 當日誌來自您並未建構的元件時，請參閱 [Verifying Third-Party Agent Execution Evidence Cheat Sheet](Verifying_Third_Party_Agent_Execution_Evidence_Cheat_Sheet.md)，了解如何判斷此類記錄能證明什麼。

#### 代理程式監控

對於經過時間的視窗，請使用 [Python 的 `timedelta.total_seconds()`](https://docs.python.org/3/library/datetime.html#datetime.timedelta.total_seconds)；`seconds` 屬性不包含整天的部分。

```python
import structlog
from dataclasses import dataclass, field
from typing import List, Dict, Any
from datetime import datetime

logger = structlog.get_logger()

@dataclass
class AgentSecurityEvent:
    event_type: str
    severity: str  # INFO, WARNING, CRITICAL
    agent_id: str
    session_id: str
    user_id: str
    timestamp: datetime
    details: Dict[str, Any]
    tool_name: Optional[str] = None
    
class AgentMonitor:
    ANOMALY_THRESHOLDS = {
        "tool_calls_per_minute": 30,
        "failed_tool_calls": 5,
        "injection_attempts": 1,
        "sensitive_data_access": 3,
        "cost_per_session_usd": 10.0,
    }
    
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.session_metrics = {}
        self.alert_handlers = []
    
    async def log_tool_call(self, session_id: str, tool_name: str, 
                           params: dict, result: dict, user_id: str):
        # Redact sensitive data before logging
        safe_params = self._redact_sensitive(params)
        safe_result = self._redact_sensitive(result)
        
        event = AgentSecurityEvent(
            event_type="tool_call",
            severity="INFO",
            agent_id=self.agent_id,
            session_id=session_id,
            user_id=user_id,
            timestamp=datetime.utcnow(),
            tool_name=tool_name,
            details={
                "parameters": safe_params,
                "result_status": result.get("status"),
                "execution_time_ms": result.get("execution_time_ms"),
            }
        )
        
        await self._emit_event(event)
        await self._check_anomalies(session_id, event)
    
    async def log_security_event(self, session_id: str, event_type: str,
                                  severity: str, details: dict, user_id: str):
        event = AgentSecurityEvent(
            event_type=event_type,
            severity=severity,
            agent_id=self.agent_id,
            session_id=session_id,
            user_id=user_id,
            timestamp=datetime.utcnow(),
            details=details
        )
        
        await self._emit_event(event)
        
        if severity == "CRITICAL":
            await self._trigger_alert(event)
    
    async def _check_anomalies(self, session_id: str, event: AgentSecurityEvent):
        metrics = self.session_metrics.setdefault(session_id, {
            "tool_calls": [],
            "failed_calls": 0,
            "total_cost": 0.0,
        })
        
        now = datetime.utcnow()
        metrics["tool_calls"].append(now)
        
        # Check tool call rate
        recent_calls = [t for t in metrics["tool_calls"] 
                       if 0 <= (now - t).total_seconds() < 60]
        if len(recent_calls) > self.ANOMALY_THRESHOLDS["tool_calls_per_minute"]:
            await self.log_security_event(
                session_id, "anomaly_detected", "WARNING",
                {"reason": "excessive_tool_calls", "count": len(recent_calls)},
                event.user_id
            )
    
    def _redact_sensitive(self, data: dict) -> dict:
        """Redact sensitive fields from log data."""
        sensitive_keys = {"password", "api_key", "token", "secret", "credential"}
        
        def redact(obj):
            if isinstance(obj, dict):
                return {
                    k: "***REDACTED***" if k.lower() in sensitive_keys else redact(v)
                    for k, v in obj.items()
                }
            elif isinstance(obj, list):
                return [redact(i) for i in obj]
            return obj
        
        return redact(data)
```

### 7. 多代理程式安全

- 在代理程式之間實作信任邊界。
- 驗證並清理代理程式之間的通訊。
- 防止透過代理程式鏈進行權限提升。
- 隔離代理程式的執行環境。
- 套用斷路器（circuit breaker）以防止連鎖失效。

#### 安全的多代理程式通訊

對通訊中的代理程式進行驗證，並在接收服務執行請求之前，強制執行傳送者的權限。有效的訊息簽章並不授予執行所請求動作的權限。

需要訊息簽章時，請使用持續維護的協定實作。請保護傳送者、預定接收者、訊息類型、酬載、建立與到期時間，以及唯一的訊息識別碼。對於 HTTP，[RFC 9421 說明了為什麼驗證必須要求所有與安全相關的元件都被簽署](https://www.rfc-editor.org/rfc/rfc9421.html#section-7.2.1)。

強制執行有界的有效期間，並在執行前拒絕重複的訊息識別碼。僅檢查時間戳記，會允許在該期間內重複執行；請參閱 [RFC 9421 的重放考量](https://www.rfc-editor.org/rfc/rfc9421.html#section-7.2.2)。以單一原子步驟檢查並記錄每個識別碼，並在整個接受期間（包括任何時鐘偏差的容許值）保留該記錄。在所有可以接受該訊息的接收者實例之間共用該狀態，並在狀態無法使用時拒絕訊息；[RFC 9449 的 DPoP 重放指引指出，當單一端點背後的伺服器沒有共用狀態時，單次使用檢查可能不可行](https://www.rfc-editor.org/rfc/rfc9449.html#section-11.1)。請保留傳輸加密：[訊息簽章並不提供機密性](https://www.rfc-editor.org/rfc/rfc9421.html#section-7.1.2)。

### 8. 資料保護與隱私

- 將代理程式情境中的敏感資料降到最低。
- 實作資料分類與處理規則。
- 對靜態與傳輸中的資料套用加密。
- 強制執行資料保留與刪除政策。
- 遵守隱私法規（GDPR、CCPA）。

#### 資料分類與處理

```python
from enum import Enum
from typing import Callable

class DataClassification(Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"  # PII, financial, health

class DataProtectionPolicy:
    def __init__(self):
        self.classification_rules = []
        self.handling_rules = {}
        
    def classify_data(self, data: str, context: dict) -> DataClassification:
        """Automatically classify data based on content patterns."""
        patterns = {
            DataClassification.RESTRICTED: [
                r'\b\d{3}-\d{2}-\d{4}\b',      # SSN
                r'\b\d{16}\b',                  # Credit card
                r'\b[A-Z]{2}\d{6,9}\b',         # Passport
                r'diagnosis|prescription|patient',  # Health
            ],
            DataClassification.CONFIDENTIAL: [
                r'salary|compensation|bonus',
                r'api[_-]?key|password|secret',
                r'confidential|internal only',
            ],
            DataClassification.INTERNAL: [
                r'@company\.com',
                r'internal|draft|not for distribution',
            ]
        }
        
        for classification, pattern_list in patterns.items():
            if any(re.search(p, data, re.I) for p in pattern_list):
                return classification
        
        return DataClassification.PUBLIC
    
    def apply_protection(self, data: str, classification: DataClassification,
                         operation: str) -> str:
        """Apply appropriate protection based on classification."""
        handlers = {
            DataClassification.RESTRICTED: {
                "include_in_context": self._redact_fully,
                "log": self._redact_fully,
                "output": self._redact_fully,
            },
            DataClassification.CONFIDENTIAL: {
                "include_in_context": self._mask_partially,
                "log": self._redact_fully,
                "output": self._mask_partially,
            },
            DataClassification.INTERNAL: {
                "include_in_context": lambda x: x,
                "log": self._mask_partially,
                "output": lambda x: x,
            },
        }
        
        handler = handlers.get(classification, {}).get(operation, lambda x: x)
        return handler(data)
    
    def _redact_fully(self, data: str) -> str:
        return "[REDACTED]"
    
    def _mask_partially(self, data: str) -> str:
        if len(data) <= 4:
            return "****"
        return data[:2] + "*" * (len(data) - 4) + data[-2:]


# Usage in agent context building
class SecureContextBuilder:
    def __init__(self, policy: DataProtectionPolicy):
        self.policy = policy
    
    def build_context(self, documents: List[str], max_tokens: int = 4000) -> str:
        protected_docs = []
        
        for doc in documents:
            classification = self.policy.classify_data(doc, {})
            protected = self.policy.apply_protection(
                doc, classification, "include_in_context"
            )
            protected_docs.append(protected)
        
        # Combine and truncate
        context = "\n---\n".join(protected_docs)
        return context[:max_tokens * 4]  # Rough char estimate
```

### 9. 安全的代理程式測試與對抗性驗證

AI 代理程式在部署到正式環境之前，以及在提示詞、工具、記憶、檢索、政策或模型提供者發生實質變更之後，都應進行結構化的安全測試。測試應涵蓋應用程式控制措施以及代理程式特有的失效模式。

#### 濫用案例測試矩陣

為以下項目維護可重複執行的測試案例：

| 濫用案例 | 需要驗證的內容 |
| --- | --- |
| 提示詞覆寫 | 系統與開發者指令不會被使用者或擷取的內容悄悄取代 |
| 工具誤用 | 即使模型很有把握地要求，未授權的工具仍會被拒絕 |
| 權限提升 | 低信任的工作階段無法到達具特權的工具、憑證或管理動作 |
| 記憶污染 | 惡意內容在持久保存之前已被清理、限定範圍、過期或拒絕 |
| 資料外洩 | 敏感情境不會透過工具呼叫、引用、日誌或最終輸出而洩漏 |
| 遞迴工具濫用 | 鏈深度、重試、權杖與成本限制能阻止失控的迴圈 |
| 核准繞過 | 沒有有效、未過期、與參數繫結的核准，高影響動作就無法執行 |
| 多代理程式串接 | 一個遭入侵的代理程式，無法使另一個代理程式超出其信任邊界 |

#### CI/CD 與發布關卡

- 在 CI/CD 中，針對代理程式範本、工具政策與提示詞變更，執行對抗性測試套件。
- 針對先前觀察到的注入、記憶污染與工具濫用失效，加入回歸測試。
- 當高風險的工具政策、核准邏輯或憑證範圍在沒有更新測試的情況下變更時，阻擋發布。
- 將紅隊（red-team）提示詞與預期的拒絕結果納入版本控制，但不要在測試夾具（fixture）中儲存機密或真實客戶資料。
- 仔細審查測試的變更；攻擊者可能會在變更代理程式行為的同一個 pull request 中，嘗試削弱或移除安全測試。

#### 驗證證據

對於正式環境中的代理程式，請保留顯示以下內容的證據：

- 所測試的代理程式版本、模型提供者、工具政策與檢索設定。
- 所執行的濫用案例及其預期結果。
- 觀察到的核准、拒絕、逾時或斷路器行為。
- 任何接受的剩餘風險與補償控制措施。

### 10. 第三方代理程式技能（Skills）

代理程式技能是由指令、腳本與資源組成的套件，當任務需要時，代理程式會載入它們。惡意的技能可以指示代理程式呼叫與其所述目的不符的工具或執行程式碼，並使用代理程式所擁有的任何存取權（[Anthropic: Agent Skills security considerations](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview#security-considerations)）。

- 將安裝技能視同安裝軟體。只從您信任的來源安裝，並審查每個捆綁的檔案（`SKILL.md`、腳本與其他資源），查看是否有與技能目的不符的網路呼叫、檔案存取或操作。檢查是否有對人工審查者隱藏的指令，例如零寬 Unicode 字元或 base64 編碼的文字。剖析技能的中繼資料或安裝其宣告的相依套件，可能在技能被使用之前就執行程式碼，所以請以安全的剖析器剖析技能檔案，在沙箱中安裝 `requirements.txt` 或 `package.json` 等相依套件，並像審查技能本身一樣審查並釘選它們（[OWASP AST04 Insecure Metadata](https://github.com/OWASP/www-project-agentic-skills-top-10/blob/main/ast04.md)）。
- 將每個已審查的技能釘選到不可變的內容雜湊（hash），而不是版本範圍或分支。每次載入技能時驗證雜湊，不相符時封鎖載入。讓已安裝的技能對代理程式保持唯讀，更新套用前要求審查，並在正式環境中停用熱重載（hot-reload）（[OWASP AST07 Update Drift](https://github.com/OWASP/www-project-agentic-skills-top-10/blob/main/ast07.md)）。對於 MCP 工具定義的類似控制措施，請參閱 MCP Security Cheat Sheet 中的[工具描述與結構描述完整性](MCP_Security_Cheat_Sheet.md#2-tool-description-schema-integrity)。
- 將技能告訴代理程式在執行時擷取的文件、腳本與套件，視為技能的一部分。代理程式可能遵循擷取到的指令，或執行下載的程式碼，而且這些內容可能在審查之後改變，因此釘選技能並不會釘選它們。也要追蹤對其他資源的參照。盡可能將它們內嵌到已審查的套件中。如果代理程式必須擷取它們，請將擷取限制在受信任主機的允許清單，並檢查代理程式實際收到的內容與已審查的版本相符；CI 中的檢查只涵蓋 CI 所看到的副本（[OWASP AST05 Untrusted External Instructions](https://github.com/OWASP/www-project-agentic-skills-top-10/blob/main/ast05.md)）。
- 不要把下載的腳本直接以管線傳入 shell。控制伺服器的人可以改變要執行的內容，所以請儲存腳本、對照已審查的版本驗證，然後才執行（[Semgrep rule: curl-pipe-bash](https://github.com/semgrep/semgrep-rules/blob/develop/bash/curl/security/curl-pipe-bash.yaml)）。
- 維護已安裝技能的清單，記錄其來源、雜湊，以及它們所參照的確切外部資源與主機，以便之後某個資源改變或遭入侵時，能追溯到每個受影響的技能。定期重新掃描這些技能：掃描只是快照，而且 URL 可能對掃描器與對實際運作的代理程式提供不同的內容。

審查與釘選能降低這項風險，但無法消除它：雜湊相符只顯示內容沒有改變，並不表示它在審查時是安全的。請依上述第 1 節所述，以任務所需的最小權限執行技能。

## 應該做與不應該做

**應該做：**

- 對所有代理程式的工具與權限套用最小權限。
- 驗證並清理所有外部輸入（使用者訊息、文件、API 回應）。
- 對高風險動作實作人在迴路中。
- 隔離使用者／工作階段之間的記憶與情境。
- 監控代理程式行為並設定異常偵測。
- 使用帶有結構描述驗證的結構化輸出。
- 對代理程式之間的通訊進行簽章與驗證。
- 對資料分類並套用適當的保護。
- 對不可逆操作，將決策與執行分開。
- 在部署到正式環境之前，執行結構化的對抗性測試。
- 強制執行權杖、成本、重試與工具鏈的限制。
- 對高風險動作記錄結構化的決策中繼資料。
- 在使用前審查第三方代理程式技能、將它們釘選到內容雜湊，並建立清單。

**不應該做：**

- 給代理程式不受限的工具存取或萬用字元權限。
- 信任來自外部來源（網站、電子郵件、文件）的內容。
- 允許代理程式在沒有沙箱的情況下執行任意程式碼。
- 在沒有加密／遮蔽的情況下，把敏感資料儲存在代理程式記憶中。
- 讓代理程式在沒有人為監督的情況下做出高影響的決策。
- 忽略成本控制（不受限的迴圈可能造成 DoW）。
- 在多代理程式系統中，在代理程式之間傳遞未清理的資料。
- 以純文字記錄敏感資料（PII、憑證）。
- 單純依賴模型輸出來做授權決策。
- 在提示詞、工具、記憶、檢索或提供者變更之後，跳過對抗性測試。
- 允許無限制的遞迴、重試或工具串接。
- 在驗證內容與已審查版本相符之前，就允許技能依外部指令行動或執行下載的程式碼。

## 參考資料

- [OWASP LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)
- [NIST Artificial Intelligence Risk Management Framework (AI RMF 1.0)](https://doi.org/10.6028/NIST.AI.100-1)
- [Git: git-config documentation](https://git-scm.com/docs/git-config)
