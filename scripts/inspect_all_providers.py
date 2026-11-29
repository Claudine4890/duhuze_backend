from app.db import get_conn

conn = get_conn()

query = """
SELECT
    p.id,
    p.name,
    p.phone,
    p.verified,
    p.is_active,
    s.name AS service,
    al.district,
    al.sector,
    ps.price,
    ps.price_unit,
    ps.available,
    COUNT(DISTINCT pr.id) AS review_count,
    AVG(pr.quality_rating) AS quality,
    AVG(pr.reliability_rating) AS reliability,
    AVG(pr.communication_rating) AS communication
FROM providers p
LEFT JOIN provider_services ps ON ps.provider_id = p.id
LEFT JOIN services s ON s.id = ps.service_id
LEFT JOIN provider_areas pa ON pa.provider_id = p.id
LEFT JOIN locations al ON al.id = pa.location_id
LEFT JOIN provider_reviews pr
    ON pr.provider_id = p.id
    AND pr.is_verified = 1
GROUP BY
    p.id, p.name, p.phone, p.verified, p.is_active,
    s.name, al.district, al.sector,
    ps.price, ps.price_unit, ps.available
ORDER BY p.name
"""

rows = conn.execute(query).fetchall()

print("\n========== ALL DUHUZE PROVIDERS ==========\n")

for row in rows:
    print(dict(row))
    print("-" * 60)

print(f"\nTotal records: {len(rows)}")

conn.close()