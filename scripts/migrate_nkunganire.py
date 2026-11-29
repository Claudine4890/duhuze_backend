from app.db import get_conn

NEW_TABLES = """
CREATE TABLE IF NOT EXISTS subsidy_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    input_name TEXT NOT NULL,
    season TEXT NOT NULL,
    total_price_per_kg REAL NOT NULL,
    subsidy_per_kg REAL NOT NULL,
    farmer_price_per_kg REAL NOT NULL,
    farmer_price_per_50kg REAL NOT NULL,
    source TEXT,
    verified INTEGER DEFAULT 0,
    last_confirmed TEXT,
    UNIQUE (input_name, season)
);

CREATE TABLE IF NOT EXISTS program_services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    program TEXT NOT NULL,
    name TEXT NOT NULL,
    how_it_helps TEXT,
    provided_by TEXT,
    how_to_access TEXT,
    ussd_code TEXT,
    service_id INTEGER,
    contact_note TEXT,
    source TEXT,
    UNIQUE (program, name),
    FOREIGN KEY (service_id) REFERENCES services(id)
);
"""


def add_column_if_missing(conn, table, column, definition):
    cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})")]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        print(f"Added column {table}.{column}")


def main():
    conn = get_conn()
    conn.executescript(NEW_TABLES)
    add_column_if_missing(conn, "providers", "covers_whole_district", "INTEGER DEFAULT 0")
    conn.commit()

    tables = [r["name"] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    print("Tables:", tables)
    conn.close()


if __name__ == "__main__":
    main()