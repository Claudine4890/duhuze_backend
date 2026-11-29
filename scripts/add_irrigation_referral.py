
from app.db import get_conn


def main():
    conn = get_conn()

    try:
        conn.execute(
            """
            INSERT INTO referral_contacts (
                name,
                phone,
                service_category,
                district,
                sector,
                role_description,
                source,
                verified,
                is_active
            )
            SELECT ?, ?, ?, ?, ?, ?, ?, ?, ?
            WHERE NOT EXISTS (
                SELECT 1
                FROM referral_contacts
                WHERE name = ?
                  AND service_category = ?
                  AND district = ?
            )
            """,
            (
                "SAIP II / RAB - Gatsibo Irrigation Support",
                "0788512496",
                "Irrigation Services",
                "Gatsibo",
                None,
                (
                    "Irrigation support/referral contact. "
                    "May help identify an approved supplier "
                    "or installer. Not a confirmed installer."
                ),
                "Duhuze provider workbook: Contacts (Kabarore) "
                "and Agri Service Providers sheets",
                0,
                1,
                "SAIP II / RAB - Gatsibo Irrigation Support",
                "Irrigation Services",
                "Gatsibo",
            ),
        )

        conn.commit()
        print("Irrigation referral contact saved successfully.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
