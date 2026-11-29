from app.db import get_conn

conn = get_conn()

conn.execute("""
    INSERT OR IGNORE INTO provider_areas (provider_id, location_id)
    SELECT p.id, l.id
    FROM providers p
    CROSS JOIN locations l
    WHERE p.covers_whole_district = 1
      AND l.district = 'Gatsibo'
""")

conn.commit()

print("Provider areas updated.")

for row in conn.execute("""
    SELECT p.name, l.sector, l.district
    FROM provider_areas pa
    JOIN providers p ON p.id = pa.provider_id
    JOIN locations l ON l.id = pa.location_id
"""):
    print(dict(row))

conn.close()