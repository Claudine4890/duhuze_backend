import sqlite3

conn = sqlite3.connect("data/duhuze.db")

tables = conn.execute(
    "SELECT name FROM sqlite_master WHERE type = 'table'"
).fetchall()

print("DATABASE TABLES AND COLUMNS")

for table in tables:
    name = table[0]
    print("\nTABLE:", name)

    columns = conn.execute(
        f"PRAGMA table_info({name})"
    ).fetchall()

    for column in columns:
        print("-", column[1])

conn.close()