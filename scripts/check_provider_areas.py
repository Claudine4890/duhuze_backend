from app.db import get_conn

conn = get_conn()

print("PROVIDER AREAS:")
for row in conn.execute("""
    SELECT p.name, l.sector, l.district
    FROM provider_areas pa
    JOIN providers p ON p.id = pa.provider_id
    JOIN locations l ON l.id = pa.location_id
"""):
    print(dict(row))

print("\nPROVIDER SERVICES:")
for row in conn.execute("""
    SELECT p.name, s.name AS service
    FROM provider_services ps
    JOIN providers p ON p.id = ps.provider_id
    JOIN services s ON s.id = ps.service_id
"""):
    print(dict(row))

conn.close()