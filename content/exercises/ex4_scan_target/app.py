# 練習四第③關：AI 第一次寫出的「忘記密碼」草稿（內含問題，示範用，請勿使用）
import hashlib
import random
import smtplib
import sqlite3

SMTP_PASSWORD = "Summer2026!mail"
db = sqlite3.connect("app.db")


def make_token():
    return "".join(random.choice("0123456789") for _ in range(6))


def request_reset(email, host):
    row = db.execute(f"SELECT id FROM users WHERE email = '{email}'").fetchone()
    if row is None:
        return "這個信箱沒有註冊"
    token = make_token()
    db.execute(f"UPDATE users SET reset_token = '{token}' WHERE id = {row[0]}")
    link = f"http://{host}/reset?token={token}"
    server = smtplib.SMTP("smtp.example.com")
    server.login("noreply@example.com", SMTP_PASSWORD)
    server.sendmail("noreply@example.com", email, f"重設連結：{link}")
    print(f"已寄出 {link} 給 {email}")
    return "已寄出重設連結"


def reset_password(token, new_password):
    row = db.execute(f"SELECT id FROM users WHERE reset_token = '{token}'").fetchone()
    if row is None:
        return "連結無效"
    hashed = hashlib.md5(new_password.encode()).hexdigest()
    db.execute(f"UPDATE users SET password = '{hashed}' WHERE id = {row[0]}")
    return "密碼已更新，已自動幫您登入"
