
import sqlite3

conn = sqlite3.connect("data/duhuze.db")

tables = conn.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
""").fetchall()

print("EXISTING DATABASE TABLES:")

for table in tables:
    print(f"\nTable: {table[0]}")

    columns = conn.execute(
        f"PRAGMA table_info('{table[0]}')"
    ).fetchall()

    for column in columns:
        print(" -", column[1], ":", column[2])

conn.close()
