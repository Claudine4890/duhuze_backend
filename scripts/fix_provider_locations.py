
from app.db import get_conn

conn = get_conn()

try:
    conn.execute("BEGIN")

    kabarore = conn.execute("""
        SELECT id
        FROM locations
        WHERE sector = 'Kabarore'
          AND district = 'Gatsibo'
    """).fetchone()

    if not kabarore:
        raise ValueError("Kabarore location not found.")

    conn.execute("""
        UPDATE providers
        SET location_id = ?
        WHERE id IN (1, 2, 3, 4, 5)
    """, (kabarore["id"],))

    conn.commit()

    print("Provider locations updated successfully.")

except Exception as error:
    conn.rollback()
    print("Update failed:", error)
    raise

finally:
    conn.close()
