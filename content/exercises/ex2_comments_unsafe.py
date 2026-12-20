# 「沒有安全要求」時，AI 常給出的寫法（示範用，請勿使用）
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE comments (author TEXT, body TEXT, hidden INTEGER DEFAULT 0)")


def add_comment(author, body):
    db.execute(f"INSERT INTO comments (author, body) VALUES ('{author}', '{body}')")


def search(keyword):
    sql = f"SELECT author, body FROM comments WHERE hidden = 0 AND body LIKE '%{keyword}%'"
    return db.execute(sql).fetchall()


def render(rows):
    return "\n".join(f"<p><b>{a}</b>：{b}</p>" for a, b in rows)
