# 「沒有安全要求」時，AI 常給出的寫法（示範用，請勿使用）
import hashlib

users = {}


def register(username, password):
    users[username] = hashlib.md5(password.encode()).hexdigest()


def login(username, password):
    if username not in users:
        return "查無此帳號"
    if users[username] != hashlib.md5(password.encode()).hexdigest():
        return "密碼錯誤"
    return "登入成功"
