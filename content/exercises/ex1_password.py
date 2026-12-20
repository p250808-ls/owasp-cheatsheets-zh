"""練習一參考答案：安全地註冊與登入（只示範密碼處理，資料先放在記憶體裡）。

依據：Password Storage Cheat Sheet、Authentication Cheat Sheet
安裝套件：pip install argon2-cffi
"""
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# argon2-cffi 預設使用 Argon2id，預設參數高於 OWASP 建議的最低值（19 MiB、迭代 2 次）
ph = PasswordHasher()

MIN_LENGTH = 8    # 短於 8 個字元視為太弱
MAX_LENGTH = 64   # 上限至少要允許 64 個字元，方便使用者用長的密碼片語

users: dict[str, str] = {}  # 帳號 -> 密碼雜湊（絕不存明文）

# 帳號不存在時也做一次雜湊比對，讓回應時間和「密碼錯」差不多，避免被猜出哪些帳號存在
_DUMMY_HASH = ph.hash("dummy-password-for-timing")

GENERIC_ERROR = "帳號或密碼錯誤"


def register(username: str, password: str) -> str:
    if not (MIN_LENGTH <= len(password) <= MAX_LENGTH):
        return f"密碼長度需介於 {MIN_LENGTH} 到 {MAX_LENGTH} 個字元"
    if username in users:
        # 不明說「帳號已存在」，避免被拿來確認誰有註冊（實務上可改寄信通知本人）
        return "如果資料正確，註冊流程會繼續"
    users[username] = ph.hash(password)  # 自動產生隨機鹽
    return "如果資料正確，註冊流程會繼續"


def login(username: str, password: str) -> str:
    stored = users.get(username)
    try:
        ph.verify(stored or _DUMMY_HASH, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return GENERIC_ERROR  # 帳號不存在、密碼錯誤，都回一樣的訊息
    if stored is None:
        return GENERIC_ERROR
    if ph.check_needs_rehash(stored):  # 參數調高後，趁登入時自動升級
        users[username] = ph.hash(password)
    return "登入成功"


if __name__ == "__main__":
    print(register("alice", "correct horse battery staple"))
    print("資料庫裡存的是：", users["alice"][:40], "...")
    print(login("alice", "correct horse battery staple"))
    print(login("alice", "wrong-password"))
    print(login("nobody", "whatever-password"))
