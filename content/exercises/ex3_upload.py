"""練習三參考答案：修好的「上傳大頭貼」。

依據：File Upload、Secrets Management、Logging、Secure Coding with AI Cheat Sheet
只用 Python 內建模組，不需要安裝套件。
"""
import os
import secrets
from pathlib import Path

UPLOAD_DIR = Path("uploads")       # 實務上應放在網站根目錄之外
ALLOWED = {".jpg", ".jpeg", ".png"}  # 允許清單：只收業務真正需要的副檔名
MAX_BYTES = 2 * 1024 * 1024          # 檔案大小上限 2 MB
MAX_NAME = 100                       # 檔名長度上限

# 檔頭檢查：副檔名可以亂改，內容開頭的「魔術位元組」比較難偽造（仍不是萬無一失）
SIGNATURES = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}


def get_storage_key() -> str:
    # 金鑰不寫在程式碼裡。練習中從環境變數讀取；
    # 正式環境建議改用機密管理服務（環境變數仍可能出現在日誌或錯誤傾印中）。
    key = os.environ.get("STORAGE_API_KEY")
    if not key:
        raise RuntimeError("尚未設定 STORAGE_API_KEY")
    return key


def save_avatar(filename: str, data: bytes) -> Path:
    if len(filename) > MAX_NAME or ":" in filename or "\x00" in filename:
        raise ValueError("檔名不合法")
    ext = Path(filename).suffix.lower()          # 只看最後一個副檔名：a.php.jpg -> .jpg
    if ext not in ALLOWED:
        raise ValueError("只接受 JPG 或 PNG")
    if len(data) > MAX_BYTES:
        raise ValueError("檔案太大")
    if not data.startswith(SIGNATURES[ext]):
        raise ValueError("檔案內容和副檔名不符")

    UPLOAD_DIR.mkdir(exist_ok=True)
    # 檔名由程式自己產生，使用者給的名字（含 ../）完全不會用來組路徑
    path = UPLOAD_DIR / f"{secrets.token_hex(16)}{ext}"
    path.write_bytes(data)
    print(f"已上傳 {path.name}")  # 日誌裡不印金鑰
    return path


if __name__ == "__main__":
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 10
    print(save_avatar("me.png", png))
    print("路徑穿越嘗試 ../../etc/passwd.png 實際存到：", save_avatar("../../etc/passwd.png", png))
    for bad_name, bad_data in [("shell.php", png),
                               ("fake.png", b"<?php echo 1; ?>"), ("big.png", png + b"0" * MAX_BYTES)]:
        try:
            save_avatar(bad_name, bad_data)
        except ValueError as e:
            print(f"擋下 {bad_name}：{e}")
