"""驗證練習的參考答案真的安全、示範用的不安全版本真的有漏洞。

用法：python scripts/verify_exercises.py
任何一項不符合就以非 0 結束，讓自動部署停下來。
"""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
EX = Path(__file__).resolve().parent.parent / "content" / "exercises"
results: list[tuple[bool, str]] = []


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, EX / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(ok: bool, desc: str) -> None:
    results.append((bool(ok), desc))


def raises(fn, *args) -> bool:
    try:
        fn(*args)
    except (ValueError, RuntimeError):
        return True
    return False


# ── 練習一 ──
bad = load("ex1_password_unsafe")
bad.register("alice", "123")
check(len(bad.users["alice"]) == 32, "練習一 不安全版：密碼用 MD5 存（32 個十六進位字元）")
check(bad.login("nobody", "x") != bad.login("alice", "x"), "練習一 不安全版：錯誤訊息會洩漏帳號是否存在")

ex1 = load("ex1_password")
ex1.register("alice", "correct horse battery staple")
stored = ex1.users["alice"]
check(stored.startswith("$argon2id$"), "練習一 答案：密碼以 Argon2id 雜湊儲存")
check("correct horse" not in stored, "練習一 答案：資料庫看不到明文密碼")
ex1.register("bob", "correct horse battery staple")
check(ex1.users["bob"] != stored, "練習一 答案：同樣的密碼雜湊結果不同（有隨機鹽）")
check(ex1.login("alice", "correct horse battery staple") == "登入成功", "練習一 答案：正確密碼可以登入")
check(ex1.login("alice", "wrong-password") == ex1.login("nobody", "wrong-password") == ex1.GENERIC_ERROR,
      "練習一 答案：密碼錯誤與帳號不存在回傳相同訊息")
check(ex1.register("alice", "another-password-123") == ex1.register("newuser", "another-password-123"),
      "練習一 答案：重複註冊與新註冊回應相同，不洩漏帳號是否存在")
check(ex1.register("carol", "short") != ex1.register("dave", "long-enough-password"), "練習一 答案：太短的密碼被拒絕")
check("dave" in ex1.users and "carol" not in ex1.users, "練習一 答案：只有符合長度的帳號被建立")
ex1.register("frank", "x" * 64)
check("frank" in ex1.users, "練習一 答案：允許 64 字元的長密碼")
ex1.register("grace", "x" * 65)
check("grace" not in ex1.users, "練習一 答案：超過上限的密碼被拒絕")

# ── 練習二 ──
bad2 = load("ex2_comments_unsafe")
bad2.add_comment("小明", "你好")
bad2.db.execute("INSERT INTO comments (author, body, hidden) VALUES ('管理員', '機密', 1)")
check(any(b == "機密" for _, b in bad2.search("' OR 1=1 --")), "練習二 不安全版：SQL 注入撈出隱藏留言")
check("<script>" in bad2.render([("x", "<script>alert(1)</script>")]), "練習二 不安全版：<script> 原樣輸出（XSS）")

ex2 = load("ex2_comments")
ex2.add_comment("小明", "這篇寫得很好！")
ex2.add_comment("攻擊者", "<script>alert(1)</script>")
ex2.db.execute("INSERT INTO comments (author, body, hidden) VALUES ('管理員', '機密', 1)")
check(ex2.search("' OR 1=1 --") == [], "練習二 答案：SQL 注入輸入撈不到任何資料")
check(all(b != "機密" for _, b in ex2.search("")), "練習二 答案：隱藏留言不會被搜尋到")
check(ex2.search("很好") == [("小明", "這篇寫得很好！")], "練習二 答案：正常搜尋正常運作")
out = ex2.render(ex2.search("script"))
check("<script>" not in out and "&lt;script&gt;" in out, "練習二 答案：<script> 被編碼成純文字")
check(raises(ex2.add_comment, "x" * 31, "hi"), "練習二 答案：名稱過長被拒絕")
check(raises(ex2.add_comment, "小明", "x" * 501), "練習二 答案：留言過長被拒絕")
check(raises(ex2.add_comment, "小明", "   "), "練習二 答案：空白留言被拒絕")

# ── 練習三 ──
review = (EX / "ex3_upload_review.py").read_text(encoding="utf-8")
check("STORAGE_API_KEY = \"" in review and "os.path.join(UPLOAD_DIR, filename)" in review,
      "練習三 題目：含寫死金鑰與路徑穿越問題")

ex3 = load("ex3_upload")
png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 10
with tempfile.TemporaryDirectory() as tmp:
    ex3.UPLOAD_DIR = Path(tmp) / "uploads"
    saved = ex3.save_avatar("me.png", png)
    check(saved.parent == ex3.UPLOAD_DIR and saved.name != "me.png" and saved.suffix == ".png",
          "練習三 答案：檔案存在上傳資料夾內，且檔名由程式隨機產生")
    p = ex3.save_avatar("../../evil.png", png)
    check(p.parent == ex3.UPLOAD_DIR, "練習三 答案：../ 無法跳出上傳資料夾")
    check(raises(ex3.save_avatar, "shell.php", png), "練習三 答案：不允許的副檔名被拒絕")
    check(raises(ex3.save_avatar, "shell.php.jpg", png), "練習三 答案：雙副檔名且內容不符被拒絕")
    check(raises(ex3.save_avatar, "fake.png", b"<?php echo 1; ?>"), "練習三 答案：內容與副檔名不符被拒絕")
    check(raises(ex3.save_avatar, "big.png", png + b"0" * ex3.MAX_BYTES), "練習三 答案：超過大小上限被拒絕")
    check(raises(ex3.save_avatar, "a:b.png", png), "練習三 答案：含冒號的檔名被拒絕")
src3 = (EX / "ex3_upload.py").read_text(encoding="utf-8")
check("sk-" not in src3, "練習三 答案：程式碼中沒有寫死的金鑰")
os.environ.pop("STORAGE_API_KEY", None)
check(raises(ex3.get_storage_key), "練習三 答案：沒設定金鑰時明確報錯，而不是用預設值")

# ── 練習四 ──
draft = (EX / "ex4_scan_target" / "app.py").read_text(encoding="utf-8")
check("這個信箱沒有註冊" in draft and "random.choice" in draft and "http://{host}" in draft,
      "練習四 草稿：含帳號列舉、可預測代碼、用 Host 組連結等問題")

ex4 = load("ex4_forgot_password")
ex4.users["alice@example.com"] = {"id": "u001", "password_hash": ex4.ph.hash("old-password-123"),
                                  "sessions": {"phone", "laptop"}}
t0 = 1_000_000.0
check(ex4.request_reset("alice@example.com", now=t0) == ex4.request_reset("nobody@example.com", now=t0),
      "練習四 A1：有註冊與沒註冊的信箱回應相同")
check(len(ex4.outbox) == 1, "練習四 A1：沒註冊的信箱不會寄信")
link = ex4.outbox[-1][1]
token = link.split("token=")[1]
check(link.startswith("https://example.com/reset?token="), "練習四 A3：連結網址寫死且使用 HTTPS")
check(len(token) >= 43, "練習四 A2：代碼至少 32 位元組（256 位元）")
check(token not in ex4.reset_tokens and all(token not in k for k in ex4.reset_tokens),
      "練習四 A3：資料庫存的是代碼雜湊，不是代碼本身")
check(all(token not in str(e) for e in ex4.audit_log), "練習四 A3：安全事件紀錄裡沒有代碼")
check(ex4.reset_password(token, "new-password-456", "different-456", now=t0) == "兩次輸入的密碼不一致",
      "練習四：新密碼要輸入兩次且一致")
check(ex4.reset_password(token, "short", "short", now=t0).startswith("密碼長度"), "練習四：新密碼太短被拒絕")
msg = ex4.reset_password(token, "new-password-456", "new-password-456", now=t0)
check("重新登入" in msg, "練習四 A6：重設成功後不自動登入")
check(ex4.users["alice@example.com"]["password_hash"].startswith("$argon2id$"), "練習四：新密碼以 Argon2id 儲存")
check(ex4.users["alice@example.com"]["sessions"] == set(), "練習四 A6：重設後登出所有裝置")
check("密碼剛剛被重設" in ex4.outbox[-1][1] and "new-password-456" not in ex4.outbox[-1][1],
      "練習四 A7：寄出通知信，且信裡沒有密碼")
check(ex4.reset_password(token, "again-password", "again-password", now=t0) == "連結無效或已過期，請重新申請",
      "練習四 A4：同一個連結不能用第二次")
ex4.request_reset("alice@example.com", now=t0 + 10)
old = ex4.outbox[-1][1].split("token=")[1]
check(ex4.reset_password(old, "new-password-789", "new-password-789", now=t0 + 10 + ex4.TOKEN_TTL + 1)
      == "連結無效或已過期，請重新申請", "練習四 A4：超過期限的連結失效")
before = len(ex4.outbox)
for i in range(10):
    ex4.request_reset("alice@example.com", now=t0 + 100 + i)
check(len(ex4.outbox) - before <= ex4.MAX_REQUESTS_PER_HOUR, "練習四 A5：同一信箱每小時申請次數有上限")
for i in range(ex4.MAX_FAILS_PER_HOUR):
    ex4.reset_password(f"guess-{i}", "whatever-123", "whatever-123", client="attacker", now=t0 + 200)
check(ex4.reset_password("guess-x", "whatever-123", "whatever-123", client="attacker", now=t0 + 200)
      == "嘗試次數過多，請稍後再試", "練習四 A5：猜錯代碼次數有上限")
check(any(e["event"].startswith("authn_password_change") for e in ex4.audit_log), "練習四 ⑤：密碼變更有記錄安全事件")

failed = [d for ok, d in results if not ok]
for ok, d in results:
    print(("  ✓ " if ok else "  ✗ ") + d)
print(f"練習驗證：{len(results)} 項，失敗 {len(failed)} 項")
sys.exit(1 if failed else 0)
