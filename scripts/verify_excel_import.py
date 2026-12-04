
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
    # 1. Count records in each table
    print("\n========== DATABASE RECORD COUNTS ==========")

    for table in tables:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table}: {count} records")

    # 2. Display all database table structures
    print("\n========== TABLE STRUCTURES ==========")

    for table in tables:
        print(f"\n--- {table.upper()} COLUMNS ---")

        columns = conn.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()

        for column in columns:
            print(dict(column))

    # 3. Display providers
    print("\n========== PROVIDERS ==========")

    for row in conn.execute("""
        SELECT *
        FROM providers
        ORDER BY id
    """):
        print(dict(row))

    # 4. Display fertilizer subsidy prices
    print("\n========== FERTILIZER PRICES ==========")

    for row in conn.execute("""
        SELECT *
        FROM subsidy_prices
    """):
        print(dict(row))

    # 5. Display Smart Nkunganire services
    print("\n========== SMART NKUNGANIRE SERVICES ==========")

    for row in conn.execute("""
        SELECT *
        FROM program_services
    """):
        print(dict(row))

    # 6. Display provider services
    print("\n========== PROVIDER SERVICES ==========")

    for row in conn.execute("""
        SELECT *
        FROM provider_services
    """):
        print(dict(row))

finally:
    conn.close()
    print("\nDatabase inspection completed.")
