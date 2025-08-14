import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
db_path = ROOT / "authz.db"
sql_path = ROOT / "scripts" / "seed_db.sql"

print(f"Creating/Resetting database at {db_path} ...")
with sqlite3.connect(db_path) as conn:
    with open(sql_path, "r", encoding="utf-8") as f:
        sql = f.read()
    conn.executescript(sql)
    conn.commit()
print("Done.")
