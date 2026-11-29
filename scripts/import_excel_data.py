
from pathlib import Path
from shutil import copy2

from openpyxl import load_workbook
from app.db import get_conn, DB_PATH


DATA_DIR = Path("data")

PROVIDER_FILE = DATA_DIR / "Duhuze_Provider_Information_Simple.xlsx"
SMART_FILE = DATA_DIR / "Gatsibo_Smart_Nkunganire_Information_EN.xlsx"

SEASON = "2027A"
PROGRAM = "Smart Nkunganire"


def clean(value):
    if value is None:
        return None
    value = str(value).strip()
    return value if value else None


def get_service_id(conn, service_name):
    row = conn.execute(
        "SELECT id FROM services WHERE name = ?",
        (service_name,)
    ).fetchone()

    if not row:
        raise ValueError(f"Service not found: {service_name}")

    return row["id"]


def get_location_id(conn, sector, district):
    if not sector:
        return None

    row = conn.execute(
        "SELECT id FROM locations WHERE sector = ?",
        (sector,)
    ).fetchone()

    if row:
        return row["id"]

    conn.execute(
        "INSERT OR IGNORE INTO locations (sector, district) VALUES (?, ?)",
        (sector, district or "Gatsibo")
    )

    row = conn.execute(
        "SELECT id FROM locations WHERE sector = ?",
        (sector,)
    ).fetchone()

    return row["id"]


def get_or_create_provider(
    conn, name, phone=None, location_id=None,
    notes=None, verified=0, covers_district=0
):
    row = conn.execute(
        "SELECT * FROM providers WHERE name = ? ORDER BY id LIMIT 1",
        (name,)
    ).fetchone()

    if row:
        updates = []
        values = []

        if not row["phone"] and phone:
            updates.append("phone = ?")
            values.append(phone)

        if not row["location_id"] and location_id:
            updates.append("location_id = ?")
            values.append(location_id)

        if covers_district and not row["covers_whole_district"]:
            updates.append("covers_whole_district = 1")

        if notes:
            old_notes = row["notes"] or ""
            if notes not in old_notes:
                updates.append("notes = ?")
                values.append(
                    f"{old_notes} | {notes}" if old_notes else notes
                )

        if updates:
            values.append(row["id"])
            conn.execute(
                f"UPDATE providers SET {', '.join(updates)} WHERE id = ?",
                values
            )

        return row["id"]

    cursor = conn.execute("""
        INSERT INTO providers (
            name, phone, location_id, notes,
            source, verified, is_test, is_active,
            covers_whole_district
        )
        VALUES (?, ?, ?, ?, ?, ?, 0, 1, ?)
    """, (
        name,
        phone,
        location_id,
        notes,
        "Excel import",
        verified,
        covers_district
    ))

    return cursor.lastrowid


def add_provider_service(
    conn, provider_id, service_name, price=None,
    price_unit=None, price_notes=None
):
    service_id = get_service_id(conn, service_name)

    conn.execute("""
        INSERT OR IGNORE INTO provider_services (
            provider_id, service_id, price,
            price_unit, price_notes, available
        )
        VALUES (?, ?, ?, ?, ?, 1)
    """, (
        provider_id,
        service_id,
        price,
        price_unit,
        price_notes
    ))


def import_provider_information(conn):
    workbook = load_workbook(
        PROVIDER_FILE, read_only=True, data_only=True
    )

    sheet = workbook["Provider Information"]
    imported = 0

    for row in sheet.iter_rows(min_row=2, values_only=True):
        (
            name, district, sector, phone, product,
            crop, variety, standard_price, discounted_price,
            buying_price, ussd, notes
        ) = row[:12]

        name = clean(name)
        if not name:
            continue

        location_id = get_location_id(
            conn, clean(sector), clean(district)
        )

        provider_notes = f"USSD: {clean(ussd)}" if clean(ussd) else None

        provider_id = get_or_create_provider(
            conn,
            name,
            clean(phone),
            location_id,
            provider_notes,
            verified=1
        )

        details = [
            clean(product),
            f"Crop: {clean(crop)}" if clean(crop) else None,
            f"Variety: {clean(variety)}" if clean(variety) else None,
            f"Standard price: {standard_price} RWF/kg"
            if standard_price is not None else None,
            f"Discounted price: {discounted_price} RWF/kg"
            if discounted_price is not None else None,
            f"Buying price: {clean(buying_price)}"
            if clean(buying_price) else None,
            clean(notes)
        ]

        price_notes = " | ".join(
            item for item in details if item
        )

        product_text = (clean(product) or "").lower()

        if "seed" in product_text:
            add_provider_service(
                conn,
                provider_id,
                "Seeds and Fertilizers",
                float(standard_price) if standard_price is not None else None,
                "RWF per kg" if standard_price is not None else None,
                price_notes
            )

        elif "buying maize" in product_text:
            add_provider_service(
                conn,
                provider_id,
                "Transportation and Market Services",
                None,
                None,
                price_notes
            )

        imported += 1

    workbook.close()
    print(f"Provider information processed: {imported}")


def import_seed_suppliers(conn):
    workbook = load_workbook(
        SMART_FILE, read_only=True, data_only=True
    )

    sheet = workbook["1_Seed_Suppliers"]
    imported = 0

    for row in sheet.iter_rows(min_row=5, values_only=True):
        number, name, phone, location, products, approval = row[:6]

        name = clean(name)
        if not name:
            continue

        provider_id = get_or_create_provider(
            conn,
            name,
            clean(phone),
            notes=(
                f"Products: {clean(products)}. "
                f"Approval information: {clean(approval)}. "
                "Confirm current approval status before relying on it."
            ),
            verified=0,
            covers_district=1
        )

        add_provider_service(
            conn,
            provider_id,
            "Seeds and Fertilizers",
            None,
            None,
            f"Products: {clean(products)}. Approval information: {clean(approval)}"
        )

        imported += 1

    workbook.close()
    print(f"Seed suppliers processed: {imported}")


def import_fertilizer_prices(conn):
    workbook = load_workbook(
        SMART_FILE, read_only=True, data_only=True
    )

    sheet = workbook["2_Fertilizer_Prices"]
    imported = 0

    for row in sheet.iter_rows(min_row=5, values_only=True):
        (
            number, fertilizer, total, subsidy,
            farmer_price, bag_price
        ) = row[:6]

        fertilizer = clean(fertilizer)
        if not fertilizer:
            continue

        conn.execute("""
            INSERT OR IGNORE INTO subsidy_prices (
                input_name, season,
                total_price_per_kg, subsidy_per_kg,
                farmer_price_per_kg, farmer_price_per_50kg,
                source, verified
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
        """, (
            fertilizer,
            SEASON,
            total,
            subsidy,
            farmer_price,
            bag_price,
            "Muhazi Yacu (source reference in Excel workbook)"
        ))

        imported += 1

    workbook.close()
    print(f"Fertilizer prices processed: {imported}")


def import_program_services(conn):
    workbook = load_workbook(
        SMART_FILE, read_only=True, data_only=True
    )

    sheet = workbook["3_Smart_Nkunganire_Services"]
    imported = 0

    for row in sheet.iter_rows(min_row=5, values_only=True):
        number, name, help_text, provider, access = row[:5]

        name = clean(name)
        if not name:
            continue

        ussd = "*774#" if name == "Registration in Smart Nkunganire" else None

        service_id = None
        if name == "Purchasing Subsidized Fertilizer":
            service_id = get_service_id(conn, "Seeds and Fertilizers")
        elif name == "Purchasing Subsidized Improved Seeds":
            service_id = get_service_id(conn, "Seeds and Fertilizers")

        conn.execute("""
            INSERT OR IGNORE INTO program_services (
                program, name, how_it_helps,
                provided_by, how_to_access,
                ussd_code, service_id, source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            PROGRAM,
            name,
            clean(help_text),
            clean(provider),
            clean(access),
            ussd,
            service_id,
            SMART_FILE.name
        ))

        imported += 1

    workbook.close()
    print(f"Smart Nkunganire services processed: {imported}")


def import_gatsibo_contacts(conn):
    workbook = load_workbook(
        SMART_FILE, read_only=True, data_only=True
    )

    sheet = workbook["4_Gatsibo_Contacts"]
    imported = 0

    for row in sheet.iter_rows(min_row=5, values_only=True):
        number, service, provider, area, phone = row[:5]

        provider = clean(provider)
        if not provider:
            continue

        phone = clean(phone)
        if phone and "unavailable" in phone.lower():
            phone = None
        elif phone and "not provided" in phone.lower():
            phone = None

        get_or_create_provider(
            conn,
            provider,
            phone,
            notes=(
                f"Contact information: {clean(service)}. "
                f"Area: {clean(area)}. "
                f"Phone: {phone or 'Not provided in source'}."
            ),
            verified=0,
            covers_district=1
        )

        imported += 1

    workbook.close()
    print(f"Gatsibo contacts processed: {imported}")


def main():
    for file in [PROVIDER_FILE, SMART_FILE]:
        if not file.exists():
            raise FileNotFoundError(f"Excel file not found: {file}")

    backup_path = DB_PATH.with_name(
        "duhuze_before_excel_import.db"
    )

    if not backup_path.exists():
        copy2(DB_PATH, backup_path)
        print(f"Database backup created: {backup_path}")

    conn = get_conn()

    try:
        conn.execute("BEGIN")

        import_provider_information(conn)
        import_seed_suppliers(conn)
        import_fertilizer_prices(conn)
        import_program_services(conn)
        import_gatsibo_contacts(conn)

        conn.commit()

        print("\nExcel import completed.")
        print("Existing database records were preserved.")

    except Exception as error:
        conn.rollback()
        print("\nImport failed. Changes were rolled back.")
        print("Reason:", error)
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
