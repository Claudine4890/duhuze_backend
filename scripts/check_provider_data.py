from app.db import get_conn

conn = get_conn()

print("LOCATIONS:")
rows = conn.execute(
    "SELECT id, district, sector FROM locations"
).fetchall()

for row in rows:
    print(dict(row))

print("\nPROVIDER AREAS:")
rows = conn.execute("""
    SELECT p.name, l.district, l.sector
    FROM provider_areas pa
    JOIN providers p ON p.id = pa.provider_id
    JOIN locations l ON l.id = pa.location_id
""").fetchall()

for row in rows:
    print(dict(row))

print("\nPROVIDER SERVICES:")
rows = conn.execute("""
    SELECT p.name, s.name AS service, ps.available,
           ps.price, ps.price_unit
    FROM provider_services ps
    JOIN providers p ON p.id = ps.provider_id
    JOIN services s ON s.id = ps.service_id
""").fetchall()

for row in rows:
    print(dict(row))

conn.close()