"""練習二參考答案：留言板的新增、搜尋與顯示。

依據：Query Parameterization、SQL Injection Prevention、Input Validation、
      Cross Site Scripting Prevention Cheat Sheet
只用 Python 內建模組，不需要安裝套件。
"""
import html
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE comments (author TEXT, body TEXT, hidden INTEGER DEFAULT 0)")

MAX_AUTHOR = 30
MAX_BODY = 500


def add_comment(author: str, body: str) -> None:
    # 1. 輸入驗證：檢查長度與內容是否合理（允許清單思維：只收我們預期的東西）
    author, body = author.strip(), body.strip()
    if not (1 <= len(author) <= MAX_AUTHOR):
        raise ValueError("名稱長度需介於 1 到 30 字")
    if not (1 <= len(body) <= MAX_BODY):
        raise ValueError("留言長度需介於 1 到 500 字")
    # 2. 參數化查詢：資料用 ? 傳入，永遠不會被當成 SQL 指令
    db.execute("INSERT INTO comments (author, body) VALUES (?, ?)", (author, body))


def search(keyword: str) -> list[tuple[str, str]]:
    keyword = keyword[:50]
    return db.execute(
        "SELECT author, body FROM comments WHERE hidden = 0 AND body LIKE ?",
        (f"%{keyword}%",),
    ).fetchall()


def render(rows: list[tuple[str, str]]) -> str:
    # 3. 輸出編碼：放進 HTML 之前把 < > & " ' 轉成安全的字元
    return "\n".join(f"<p><b>{html.escape(a)}</b>：{html.escape(b)}</p>" for a, b in rows)


if __name__ == "__main__":
    add_comment("小明", "這篇寫得很好！")
    add_comment("攻擊者", "<script>alert('偷你的 cookie')</script>")
    db.execute("INSERT INTO comments (author, body, hidden) VALUES ('管理員', '內部備註：不要公開', 1)")

    print("一般搜尋：", search("很好"))
    print("SQL 注入嘗試：", search("' OR 1=1 --"))
    print("顯示到網頁：")
    print(render(search("")))
