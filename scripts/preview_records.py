
from app.db import get_conn

conn = get_conn()

tables = [
    "providers",
    "services",
    "locations",
    "provider_services",
    "subsidy_prices",
    "program_services"
]

try:
    for table in tables:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"\n{table}: {count} records")

    print("\n--- EXISTING PROVIDERS ---")
    rows = conn.execute(
        "SELECT id, name, phone, source FROM providers"
    ).fetchall()

    for row in rows:
        print(dict(row))

    print("\n--- EXISTING SERVICES ---")
    rows = conn.execute(
        "SELECT * FROM services"
    ).fetchall()

    for row in rows:
        print(dict(row))

finally:
    conn.close()
