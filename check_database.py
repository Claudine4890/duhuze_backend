from app.db import get_conn

conn = get_conn()

tables = conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
).fetchall()

print("\nDATABASE TABLES:")

for table in tables:
    table_name = table["name"]
    columns = conn.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    print(f"\n{table_name}")
    for column in columns:
        print(dict(column))

conn.close()