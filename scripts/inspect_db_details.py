from app.db import get_conn

conn = get_conn()
cursor = conn.cursor()

tables = [
    "providers",
    "services",
    "locations",
    "provider_services",
    "subsidy_prices",
    "program_services"
]

for table in tables:
    print(f"\n{'=' * 50}")
    print(f"TABLE: {table}")

    cursor.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
        (table,)
    )
    result = cursor.fetchone()

    if result:
        print("\nTABLE DEFINITION:")
        print(result["sql"])

    cursor.execute(f"SELECT * FROM {table}")
    rows = cursor.fetchall()

    print(f"\nEXISTING RECORDS: {len(rows)}")

    for row in rows:
        print(dict(row))

conn.close()