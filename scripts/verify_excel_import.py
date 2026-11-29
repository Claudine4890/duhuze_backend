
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

for table in tables:
    count = conn.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"\n{table}: {count} records")

print("\n--- PROVIDERS ---")
for row in conn.execute("""
    SELECT name, phone, location_id,
           verified, covers_whole_district
    FROM providers
    ORDER BY id
"""):
    print(dict(row))

print("\n--- FERTILIZER PRICES ---")
for row in conn.execute("""
    SELECT input_name, season, total_price_per_kg,
           subsidy_per_kg, farmer_price_per_kg,
           farmer_price_per_50kg
    FROM subsidy_prices
"""):
    print(dict(row))

print("\n--- SMART NKUNGANIRE SERVICES ---")
for row in conn.execute("""
    SELECT name, how_to_access, ussd_code
    FROM program_services
"""):
    print(dict(row))

conn.close()
