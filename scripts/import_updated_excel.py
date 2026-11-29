
from pathlib import Path
from openpyxl import load_workbook

from app.db import get_conn


# ==========================================
# 1. SETTINGS
# ==========================================

EXCEL_FILE = Path(
    "data/Duhuze_Provider_Information_Gatsibo_Kabarore_Updated.xlsx"
)

DISTRICT = "Gatsibo"
SECTOR = "Kabarore"

# True = test only; database will not be permanently changed.
# Change to False only when you are ready for the real import.
DRY_RUN = False


# ==========================================
# 2. DATABASE FUNCTIONS
# ==========================================

def get_location_id(conn, sector, district):
    row = conn.execute(
        """
        SELECT id
        FROM locations
        WHERE sector = ? AND district = ?
        """,
        (sector, district)
    ).fetchone()

    if row:
        return row["id"]

    cursor = conn.execute(
        """
        INSERT INTO locations (sector, district)
        VALUES (?, ?)
        """,
        (sector, district)
    )

    return cursor.lastrowid


def get_or_create_provider(
    conn,
    name,
    phone,
    location_id,
    contact_person=None,
    notes=None
):
    row = conn.execute(
        "SELECT id FROM providers WHERE name = ?",
        (name,)
    ).fetchone()

    if row:
        provider_id = row["id"]

        conn.execute(
            """
            UPDATE providers
            SET phone = COALESCE(?, phone),
                location_id = COALESCE(?, location_id),
                contact_person = COALESCE(?, contact_person),
                notes = COALESCE(?, notes)
            WHERE id = ?
            """,
            (
                phone,
                location_id,
                contact_person,
                notes,
                provider_id
            )
        )

    else:
        cursor = conn.execute(
            """
            INSERT INTO providers (
                name,
                phone,
                location_id,
                contact_person,
                notes,
                source,
                verified,
                is_active
            )
            VALUES (?, ?, ?, ?, ?, 'Updated Excel', 0, 1)
            """,
            (
                name,
                phone,
                location_id,
                contact_person,
                notes
            )
        )

        provider_id = cursor.lastrowid

    conn.execute(
        """
        INSERT OR IGNORE INTO provider_areas (
            provider_id,
            location_id
        )
        VALUES (?, ?)
        """,
        (provider_id, location_id)
    )

    return provider_id


def link_provider_to_service(
    conn,
    provider_id,
    service_id,
    price=None,
    price_unit=None,
    price_notes=None
):
    conn.execute(
        """
        INSERT INTO provider_services (
            provider_id,
            service_id,
            price,
            price_unit,
            price_notes
        )
        VALUES (?, ?, ?, ?, ?)

        ON CONFLICT(provider_id, service_id)
        DO UPDATE SET
            price = COALESCE(
                excluded.price,
                provider_services.price
            ),
            price_unit = COALESCE(
                excluded.price_unit,
                provider_services.price_unit
            ),
            price_notes = COALESCE(
                excluded.price_notes,
                provider_services.price_notes
            )
        """,
        (
            provider_id,
            service_id,
            price,
            price_unit,
            price_notes
        )
    )


# ==========================================
# 3. IMPORT PROVIDERS
# ==========================================

def import_providers(conn):
    location_id = get_location_id(
        conn,
        SECTOR,
        DISTRICT
    )

    imported = []

    # --------------------------------------
    # SEED SUPPLIERS
    # --------------------------------------

    seed_suppliers = [
        {
            "name": "HARAKA Holdings Company Ltd",
            "phone": "0788400048",
            "products": "Maize, bean and soybean seeds."
        },
        {
            "name": "EMFAGM Ltd",
            "phone": "0788307609",
            "products": "Improved and certified seeds."
        },
        {
            "name": "Eastern Seed Solution Company Ltd",
            "phone": "0788486454 / 0788758246",
            "products": (
                "Maize, soybean, Irish potato, cassava, "
                "rice and bean seeds."
            )
        }
    ]

    for supplier in seed_suppliers:
        provider_id = get_or_create_provider(
            conn,
            supplier["name"],
            supplier["phone"],
            location_id
        )

        link_provider_to_service(
            conn,
            provider_id,
            service_id=2,
            price_notes=(
                "Products: "
                + supplier["products"]
                + " Listed on MINAGRI/RAB approved list "
                "for 2026A/2026B seasons. "
                "Confirm current authorization and availability."
            )
        )

        imported.append(supplier["name"])

    # --------------------------------------
    # ONE ACRE FUND / TUBURA
    # --------------------------------------

    tubura_id = get_or_create_provider(
        conn,
        "One Acre Fund / Tubura",
        "0781711101",
        location_id
    )

    link_provider_to_service(
        conn,
        tubura_id,
        service_id=2,
        price=1900,
        price_unit="RWF per kg",
        price_notes=(
            "Improved maize seeds: HW 301 and HW 300. "
            "Standard price: 1900 RWF/kg. "
            "Reported discounted price: 1050 RWF/kg "
            "for farmers with limited financial capacity. "
            "Land certificate required for subsidy eligibility. "
            "Payment after harvest. Confirm eligibility and price."
        )
    )

    link_provider_to_service(
        conn,
        tubura_id,
        service_id=7,
        price_notes=(
            "Buys maize harvest. Buying price depends on "
            "maize quality and market price. "
            "Confirm current buying price with provider."
        )
    )

    imported.append("One Acre Fund / Tubura")

    # --------------------------------------
    # LAND PREPARATION
    # --------------------------------------

    land_provider_id = get_or_create_provider(
        conn,
        "MINAGRI / TFI&M Village Mechanization Service Centre",
        "0788517405",
        location_id,
        contact_person="HABINEZA Eliezer",
        notes=(
            "Kabarore Village Mechanization Service Centre. "
            "Confirm current availability before matching."
        )
    )

    link_provider_to_service(
        conn,
        land_provider_id,
        service_id=1,
        price=50000,
        price_unit="RWF per hectare",
        price_notes=(
            "Ordinary land: ploughing + harrowing "
            "50,000 RWF/ha. Ploughing only: 40,000 RWF/ha. "
            "Harrowing only: 25,000 RWF/ha. "
            "Planting: 20,000 RWF/ha. "
            "Rough/virgin land: ploughing + harrowing "
            "100,000 RWF/ha. Farmer supplies diesel. "
            "Confirm requested work, availability and final quote."
        )
    )

    imported.append(
        "MINAGRI / TFI&M Village Mechanization Service Centre"
    )

    # --------------------------------------
    # IRRIGATION SUPPORT CONTACT
    # --------------------------------------

    get_or_create_provider(
        conn,
        "SAIP II / RAB - Gatsibo Irrigation Support",
        "0788512496",
        location_id,
        notes=(
            "Irrigation subsidy and referral contact. "
            "NOT a confirmed irrigation installer. "
            "Can help identify an approved supplier/installer. "
            "Reported support: 50% farmer contribution and "
            "50% project subsidy for eligible equipment on "
            "0.5 to 10 hectares. Confirm eligibility and "
            "current programme availability."
        )
    )

    imported.append(
        "SAIP II / RAB irrigation support contact"
    )

    return imported


# ==========================================
# 4. CHECK EXCEL
# ==========================================

def validate_excel():
    if not EXCEL_FILE.exists():
        raise FileNotFoundError(
            f"Excel file not found: {EXCEL_FILE}"
        )

    workbook = load_workbook(
        EXCEL_FILE,
        read_only=True,
        data_only=True
    )

    required_sheets = [
        "1. Seed & Input Suppliers",
        "5. Contacts (Kabarore)",
        "6. One Acre Fund (Tubura)",
        "7. Agri Service Providers",
        "8. Verification & Sources"
    ]

    missing = [
        name for name in required_sheets
        if name not in workbook.sheetnames
    ]

    workbook.close()

    if missing:
        raise ValueError(
            f"Missing Excel sheets: {missing}"
        )

    print("Excel validation successful.")


# ==========================================
# 5. MAIN IMPORT
# ==========================================

def main():
    conn = None

    try:
        validate_excel()

        conn = get_conn()
        conn.execute("BEGIN")

        imported = import_providers(conn)

        print("\nProviders processed:")

        for name in imported:
            print("-", name)

        if DRY_RUN:
            conn.rollback()
            print("\nDRY RUN completed successfully.")
            print("Database was NOT permanently changed.")

        else:
            conn.commit()
            print("\nDatabase import completed successfully!")

        print("Total provider records processed:", len(imported))

    except Exception as error:
        if conn:
            conn.rollback()

        print("\nIMPORT FAILED:")
        print(error)
        print("Database changes have been rolled back.")

    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    main()
