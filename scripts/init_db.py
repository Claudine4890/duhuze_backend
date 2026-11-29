
from app.db import get_conn

SCHEMA = """
CREATE TABLE IF NOT EXISTS services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sector TEXT NOT NULL UNIQUE,
    district TEXT NOT NULL DEFAULT 'Gatsibo',
    latitude REAL,
    longitude REAL
);

CREATE TABLE IF NOT EXISTS providers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    contact_person TEXT,
    phone TEXT,
    location_id INTEGER,
    equipment TEXT,
    capacity TEXT,
    working_hours TEXT,
    qualifications TEXT,
    notes TEXT,
    source TEXT DEFAULT 'manual',
    verified INTEGER DEFAULT 0,
    is_test INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1,
    last_confirmed TEXT,
    FOREIGN KEY (location_id) REFERENCES locations(id)
);

CREATE TABLE IF NOT EXISTS provider_services (
    provider_id INTEGER NOT NULL,
    service_id INTEGER NOT NULL,
    price REAL,
    price_unit TEXT,
    price_notes TEXT,
    available INTEGER DEFAULT 1,
    PRIMARY KEY (provider_id, service_id),
    FOREIGN KEY (provider_id) REFERENCES providers(id),
    FOREIGN KEY (service_id) REFERENCES services(id)
);

CREATE TABLE IF NOT EXISTS provider_areas (
    provider_id INTEGER NOT NULL,
    location_id INTEGER NOT NULL,
    PRIMARY KEY (provider_id, location_id),
    FOREIGN KEY (provider_id) REFERENCES providers(id),
    FOREIGN KEY (location_id) REFERENCES locations(id)
);

CREATE TABLE IF NOT EXISTS api_cache (
    key TEXT PRIMARY KEY,
    fetched_at TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS provider_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_id INTEGER NOT NULL,
    service_id INTEGER,
    quality_rating INTEGER NOT NULL
        CHECK (quality_rating BETWEEN 1 AND 5),
    reliability_rating INTEGER NOT NULL
        CHECK (reliability_rating BETWEEN 1 AND 5),
    communication_rating INTEGER NOT NULL
        CHECK (communication_rating BETWEEN 1 AND 5),
    comment TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_verified INTEGER DEFAULT 0,
    FOREIGN KEY (provider_id) REFERENCES providers(id),
    FOREIGN KEY (service_id) REFERENCES services(id)
);

CREATE TABLE IF NOT EXISTS referral_contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT,
    service_category TEXT NOT NULL,
    district TEXT,
    sector TEXT,
    role_description TEXT,
    source TEXT,
    verified INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1
);
"""

SERVICES = [
    "Land Preparation",
    "Seeds and Fertilizers",
    "Irrigation Services",
    "Pest and Disease Control",
    "Harvesting Services",
    "Post-Harvest Services",
    "Transportation and Market Services",
]


def main():
    conn = get_conn()

    try:
        conn.executescript(SCHEMA)

        conn.executemany(
            "INSERT OR IGNORE INTO services (name) VALUES (?)",
            [(service,) for service in SERVICES],
        )

        conn.commit()

        tables = [
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' ORDER BY name"
            )
        ]

        print("Database initialized successfully!")
        print("Tables:", tables)

        review_columns = conn.execute(
            "PRAGMA table_info(provider_reviews)"
        ).fetchall()

        print(
            "Provider reviews columns:",
            [column["name"] for column in review_columns]
        )

        print(
            "Services:",
            conn.execute(
                "SELECT COUNT(*) FROM services"
            ).fetchone()[0]
        )

        print(
            "Providers:",
            conn.execute(
                "SELECT COUNT(*) FROM providers"
            ).fetchone()[0]
        )

    finally:
        conn.close()


if __name__ == "__main__":
    main()
