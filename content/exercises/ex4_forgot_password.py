"""練習四參考答案：安全的「忘記密碼」（資料放在記憶體裡、寄信用 outbox 模擬）。

依據：Forgot Password、Password Storage、Authentication、Logging、Logging Vocabulary Cheat Sheet
安裝套件：pip install argon2-cffi
"""
import hashlib
import secrets
import time

from argon2 import PasswordHasher

ph = PasswordHasher()

BASE_URL = "https://example.com"  # 重設連結的網址寫死，不用請求中的 Host 標頭組（防 Host 標頭注入）
TOKEN_TTL = 15 * 60               # 連結 15 分鐘後失效（文件要求「適當期限」，15 分鐘是本練習的選擇）
MAX_REQUESTS_PER_HOUR = 3         # 每個帳號每小時最多寄 3 封，避免信箱被灌爆
MAX_FAILS_PER_HOUR = 10           # 每個來源每小時最多猜錯 10 次連結
MIN_LEN, MAX_LEN = 8, 64

SAME_MESSAGE = "如果這個信箱有註冊，我們已寄出重設密碼的連結。"

users: dict[str, dict] = {}         # email -> {"id", "password_hash", "sessions"}
reset_tokens: dict[str, dict] = {}  # 權杖的雜湊 -> {"email", "expires"}；不存權杖本身
requests_log: dict[str, list] = {}  # email -> 申請時間
fails_log: dict[str, list] = {}     # 來源 -> 猜錯時間
outbox: list[tuple[str, str]] = []  # 模擬寄出的信
audit_log: list[dict] = []          # 安全事件紀錄


def _digest(token: str) -> str:
    # 權杖是 256 位元的隨機值，猜不到，所以用 SHA-256 存即可；
    # 重點是資料庫外洩時，攻擊者拿不到可以直接使用的連結。
    return hashlib.sha256(token.encode()).hexdigest()


def _log(event: str, user_id: str = "-") -> None:
    # 只記事件名稱與使用者編號，絕不記錄權杖或密碼
    audit_log.append({"time": time.time(), "event": f"{event}:{user_id}"})


def _recent(times: list, now: float) -> list:
    return [t for t in times if now - t < 3600]


def request_reset(email: str, now: float | None = None) -> str:
    now = time.time() if now is None else now
    email = email.strip().lower()[:254]
    recent = _recent(requests_log.get(email, []), now)
    requests_log[email] = recent + [now]

    # 不論帳號存不存在都產生權杖、走一樣的流程，讓回應時間一致
    token = secrets.token_urlsafe(32)
    user = users.get(email)
    if user and len(recent) < MAX_REQUESTS_PER_HOUR:
        reset_tokens[_digest(token)] = {"email": email, "expires": now + TOKEN_TTL}
        outbox.append((email, f"{BASE_URL}/reset?token={token}"))
        _log("authn_token_created", user["id"])
    return SAME_MESSAGE  # 帳號存不存在，訊息都一樣


def reset_password(token: str, new_password: str, confirm: str,
                   client: str = "unknown", now: float | None = None) -> str:
    now = time.time() if now is None else now
    if len(_recent(fails_log.get(client, []), now)) >= MAX_FAILS_PER_HOUR:
        return "嘗試次數過多，請稍後再試"

    record = reset_tokens.get(_digest(token))
    if record is None or record["expires"] < now:
        reset_tokens.pop(_digest(token), None)
        fails_log[client] = _recent(fails_log.get(client, []), now) + [now]
        return "連結無效或已過期，請重新申請"
    if new_password != confirm:
        return "兩次輸入的密碼不一致"
    if not (MIN_LEN <= len(new_password) <= MAX_LEN):
        return f"密碼長度需介於 {MIN_LEN} 到 {MAX_LEN} 個字元"

    email = record["email"]
    user = users[email]
    user["password_hash"] = ph.hash(new_password)
    # 單次使用：這個使用者的所有重設連結一併作廢
    for digest in [d for d, r in reset_tokens.items() if r["email"] == email]:
        del reset_tokens[digest]
    user["sessions"].clear()  # 登出所有裝置，避免攻擊者還留在裡面
    outbox.append((email, "您的密碼剛剛被重設。如果不是您本人操作，請立即聯絡我們。"))  # 不附密碼
    _log("authn_password_change", user["id"])
    return "密碼已更新，請用新密碼重新登入"  # 不自動登入


if __name__ == "__main__":
    users["alice@example.com"] = {"id": "u001", "password_hash": ph.hash("old-password-123"),
                                  "sessions": {"phone", "laptop"}}
    print(request_reset("alice@example.com"))
    print(request_reset("nobody@example.com"))
    link = outbox[-1][1]
    print("寄出的連結：", link)
    token = link.split("token=")[1]
    print("資料庫存的是雜湊：", list(reset_tokens)[0][:16], "...")
    print(reset_password(token, "new-password-456", "new-password-456"))
    print("同一連結再用一次：", reset_password(token, "again-password", "again-password"))
    print("安全事件紀錄：", [e["event"] for e in audit_log])
