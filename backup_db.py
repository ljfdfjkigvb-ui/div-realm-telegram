import os
import sqlite3
import time

src_path = os.environ.get("DB_PATH", "/data/div_realm.sqlite3")
stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
dst_path = f"/data/div_realm_backup_{stamp}.sqlite3"

if not os.path.exists(src_path):
    raise SystemExit(f"خطا: دیتابیس پیدا نشد: {src_path}")

src = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True, timeout=30)
dst = sqlite3.connect(dst_path, timeout=30)

try:
    src.backup(dst, pages=256, sleep=0.1)
    check = dst.execute("PRAGMA integrity_check").fetchone()[0]
    if check != "ok":
        raise RuntimeError(f"بررسی سلامت ناموفق: {check}")

    tables = [
        row[0] for row in
        dst.execute("SELECT name FROM sqlite_master WHERE type='table'")
    ]
    if "players" not in tables:
        raise RuntimeError("جدول بازیکنان در نسخه پشتیبان پیدا نشد")

    count = dst.execute("SELECT COUNT(*) FROM players").fetchone()[0]
    print("BACKUP_CREATED:", dst_path)
    print("INTEGRITY:", check)
    print("PLAYERS:", count)
finally:
    dst.close()
    src.close()
