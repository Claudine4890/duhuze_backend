
import sqlite3
from app.db import DB_PATH

conn = sqlite3.connect(DB_PATH)

try:
    conn.execute("BEGIN")

    conn.execute("""
        CREATE TABLE subsidy_prices_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            input_name TEXT NOT NULL,
            season TEXT NOT NULL,
            total_price_per_kg REAL NOT NULL,
            subsidy_per_kg REAL NOT NULL,
            farmer_price_per_kg REAL,
            farmer_price_per_50kg REAL,
            source TEXT,
            verified INTEGER DEFAULT 0,
            last_confirmed TEXT,
            UNIQUE (input_name, season)
        )
    """)

    conn.execute("""
        INSERT INTO subsidy_prices_new (
            id, input_name, season,
            total_price_per_kg, subsidy_per_kg,
            farmer_price_per_kg, farmer_price_per_50kg,
            source, verified, last_confirmed
        )
        SELECT
            id, input_name, season,
            total_price_per_kg, subsidy_per_kg,
            farmer_price_per_kg, farmer_price_per_50kg,
            source, verified, last_confirmed
        FROM subsidy_prices
    """)

    conn.execute("DROP TABLE subsidy_prices")
    conn.execute(
        "ALTER TABLE subsidy_prices_new RENAME TO subsidy_prices"
    )

    conn.commit()
    print("Subsidy table updated successfully.")

except Exception as error:
    conn.rollback()
    print("Update failed:", error)

finally:
    conn.close()
