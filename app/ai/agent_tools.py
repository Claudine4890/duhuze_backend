
"""
Tools the Duhuze agent can use to read the Duhuze backend.

Everything here is READ-ONLY except save_provider_review (which only adds
an UNVERIFIED review). The language model never writes SQL: it can only
call these functions, so it can only see what they return.

Phone numbers are never returned by the search tools. They are returned
only by get_provider_contact / get_referral_contact, and only when the
farmer has agreed (farmer_agreed=True).
"""

import functools
import re
import sqlite3

from app.db import get_conn
from app.matching import CROP_KEYWORDS, _normalize, match_providers

# ----------------------------------
# HELPERS
# ----------------------------------

def _safe(function):
    """Never let a tool crash the conversation: return the error instead."""

    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except Exception as error:
            return {"error": f"{type(error).__name__}: {error}"}

    return wrapper

def _norm(text):
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()

def _resolve_service(conn, text):
    names = [
        row["name"]
        for row in conn.execute(
            "SELECT name FROM services ORDER BY id"
        )
    ]

    wanted = _norm(text)

    for name in names:
        if _norm(name) == wanted:
            return name

    for name in names:
        if wanted and (
            wanted in _norm(name)
            or _norm(name) in wanted
        ):
            return name

    return None

def _resolve_sector(conn, text):
    locations = conn.execute(
        "SELECT DISTINCT sector, district FROM locations"
    ).fetchall()

    wanted = _norm(text)

    for location in locations:
        if (
            _norm(location["sector"]) in wanted
            and _norm(location["district"]) in wanted
        ):
            return dict(location)

    for location in locations:
        if (
            _norm(location["sector"])
            and _norm(location["sector"]) in wanted
        ):
            return dict(location)

    return None

def _canonical_crop(text):
    """Accept English or Kinyarwanda crop names; return the English key."""

    wanted = _normalize(text)

    if not wanted:
        return None

    for crop, keywords in CROP_KEYWORDS.items():
        if (
            wanted == _normalize(crop)
            or wanted in [_normalize(k) for k in keywords]
        ):
            return crop

    return str(text).strip()

def _review_summary(conn, provider_id):
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            AVG(
                (
                    quality_rating
                    + reliability_rating
                    + communication_rating
                ) / 3.0
            ) AS average
        FROM provider_reviews
        WHERE provider_id = ?
          AND is_verified = 1
        """,
        (provider_id,),
    ).fetchone()

    return {
        "verified_review_count": row["total"],
        "verified_average_rating": (
            round(row["average"], 1)
            if row["average"] is not None
            else None
        ),
    }

def _referral(conn, service_name, sector, district):
    row = conn.execute(
        """
        SELECT *
        FROM referral_contacts
        WHERE service_category = ?
          AND is_active = 1
          AND (district = ? OR district IS NULL)
          AND (sector = ? OR sector IS NULL)
        ORDER BY
            CASE WHEN sector = ? THEN 0 ELSE 1 END,
            CASE WHEN district = ? THEN 0 ELSE 1 END
        LIMIT 1
        """,
        (service_name, district, sector, sector, district),
    ).fetchone()

    return dict(row) if row else None

# ----------------------------------
# TOOLS THE AGENT CAN CALL
# ----------------------------------

@_safe
def list_services() -> dict:
    """List the agricultural service categories Duhuze connects farmers to."""

    conn = get_conn()
    try:
        return {
            "services": [
                r["name"]
                for r in conn.execute(
                    "SELECT name FROM services ORDER BY id"
                )
            ]
        }
    finally:
        conn.close()

@_safe
def list_sectors() -> dict:
    """List the sectors and districts Duhuze currently has data for."""

    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT sector, district
            FROM locations
            ORDER BY district, sector
            """
        ).fetchall()

        return {
            "sectors": [dict(r) for r in rows]
        }
    finally:
        conn.close()

@_safe
def find_providers(
    service: str,
    sector: str,
    crop: str = "",
    limit: int = 5
) -> dict:
    """
    Find agricultural service providers for a sector.

    Returns:
    - Provider information
    - Crop compatibility
    - Recorded price
    - Price verification status
    - Price last confirmation date
    - Provider verification status
    - Verified farmer reviews

    Phone numbers are NOT returned.

    Args:
        service: Agricultural service category.
        sector: Farmer's sector, e.g. Kabarore.
        crop: Optional crop, e.g. Maize, Beans, Rice.
        limit: Number of providers to return (1 to 10).
    """

    conn = get_conn()

    try:
        service_name = _resolve_service(conn, service)

        if not service_name:
            return {
                "error": f"Unknown service '{service}'.",
                "valid_services": [
                    r["name"]
                    for r in conn.execute(
                        "SELECT name FROM services ORDER BY id"
                    )
                ],
            }

        location = _resolve_sector(conn, sector)

        if not location:
            return {
                "error": (
                    f"Duhuze has no data for the sector '{sector}'."
                ),
                "known_sectors": [
                    dict(r)
                    for r in conn.execute(
                        """
                        SELECT DISTINCT sector, district
                        FROM locations
                        """
                    )
                ],
            }

        crop_name = _canonical_crop(crop) if crop else None

        result = match_providers(
            conn,
            service_name,
            location["sector"],
            limit=max(1, min(int(limit), 10)),
            crop=crop_name,
        )

        if not result["found"]:

            referral = _referral(
                conn,
                service_name,
                location["sector"],
                location["district"]
            )

            return {
                "found": False,
                "service": service_name,
                "sector": location["sector"],
                "district": location["district"],
                "message": (
                    "No provider found for this service in this sector."
                ),
                "referral_contact_available": bool(
                    referral and referral.get("phone")
                ),
                "referral_name": (
                    referral["name"] if referral else None
                ),
                "referral_role": (
                    referral.get("role_description")
                    if referral else None
                ),
            }

        providers = []

        for p in result["providers"]:

            price_applies = (
                not crop_name
                or p.get("crop_match") is True
            )

            providers.append({

                "provider_id": p["id"],
                "name": p["name"],

                # Location
                "home_sector": p.get("home_sector"),
                "covers_whole_district": bool(
                    p.get("covers_whole_district")
                ),

                # Price information
                "price": (
                    p.get("price")
                    if price_applies else None
                ),

                "price_unit": (
                    p.get("price_unit")
                    if price_applies else None
                ),

                "price_notes": (
                    p.get("price_notes")
                    if price_applies else None
                ),

                "price_verified": (
                    bool(p.get("price_verified"))
                    if price_applies else False
                ),

                "price_last_confirmed": (
                    p.get("price_last_confirmed")
                    if price_applies else None
                ),

                # Crop compatibility
                "crop_match": p.get("crop_match"),

                # Provider capabilities
                "equipment": p.get("equipment"),
                "capacity": p.get("capacity"),
                "working_hours": p.get("working_hours"),
                "qualifications": p.get("qualifications"),
                "notes": p.get("notes"),

                # Provider verification
                "details_verified": bool(
                    p.get("verified")
                ),

                "details_last_confirmed": (
                    p.get("last_confirmed")
                ),

                # Verified farmer reviews
                "verified_review_count": (
                    p.get("verified_review_count")
                ),

                "verified_average_rating": (
                    round(p["verified_average_rating"], 1)
                    if p.get("verified_average_rating") is not None
                    else None
                ),

                # Contact permission remains separate
                "has_phone_number": bool(p.get("phone")),
            })

        return {
            "found": True,
            "service": service_name,
            "sector": location["sector"],
            "district": location["district"],
            "count": result["count"],
            "providers": providers,
        }

    finally:
        conn.close()

@_safe
def list_providers(
    service: str = "",
    sector: str = ""
) -> dict:
    """
    List providers in the Duhuze database with their services.

    Args:
        service: Optional service category.
        sector: Optional sector.
    """

    conn = get_conn()

    try:
        service_name = (
            _resolve_service(conn, service)
            if service else None
        )

        location = (
            _resolve_sector(conn, sector)
            if sector else None
        )

        rows = conn.execute(
            """
            SELECT DISTINCT
                p.id,
                p.name,
                s.name AS service
            FROM providers p
            JOIN provider_services ps
                ON ps.provider_id = p.id
            JOIN services s
                ON s.id = ps.service_id
            LEFT JOIN provider_areas pa
                ON pa.provider_id = p.id
            LEFT JOIN locations al
                ON al.id = pa.location_id
            WHERE p.is_active = 1
              AND ps.available = 1
              AND (? IS NULL OR s.name = ?)
              AND (? IS NULL OR al.sector = ?)
            ORDER BY p.name
            """,
            (
                service_name,
                service_name,
                location["sector"] if location else None,
                location["sector"] if location else None,
            ),
        ).fetchall()

        grouped = {}

        for row in rows:
            entry = grouped.setdefault(
                row["id"],
                {
                    "provider_id": row["id"],
                    "name": row["name"],
                    "services": [],
                }
            )

            entry["services"].append(row["service"])

        return {
            "count": len(grouped),
            "providers": list(grouped.values())[:20],
        }

    finally:
        conn.close()

@_safe
def get_provider_details(provider_id: int) -> dict:
    """
    Full information about one provider.

    Includes:
    - Services and prices
    - Price verification status
    - Price last confirmation date
    - Areas served
    - Equipment and capacity
    - Working hours and qualifications
    - Verified farmer ratings

    Does not include the phone number.

    Args:
        provider_id: Provider ID returned by find_providers or list_providers.
    """

    conn = get_conn()

    try:
        provider = conn.execute(
            """
            SELECT *
            FROM providers
            WHERE id = ?
              AND is_active = 1
            """,
            (provider_id,)
        ).fetchone()

        if not provider:
            return {
                "error": "Provider not found."
            }

        services = conn.execute(
            """
            SELECT
                s.name AS service,
                ps.price,
                ps.price_unit,
                ps.price_notes,
                ps.available,
                ps.price_verified,
                ps.price_last_confirmed
            FROM provider_services ps
            JOIN services s
                ON s.id = ps.service_id
            WHERE ps.provider_id = ?
            """,
            (provider_id,),
        ).fetchall()

        service_information = []

        for row in services:
            item = dict(row)

            item["price_verified"] = bool(
                item.get("price_verified")
            )

            service_information.append(item)

        areas = conn.execute(
            """
            SELECT
                l.sector,
                l.district
            FROM provider_areas pa
            JOIN locations l
                ON l.id = pa.location_id
            WHERE pa.provider_id = ?
            """,
            (provider_id,),
        ).fetchall()

        comments = conn.execute(
            """
            SELECT comment
            FROM provider_reviews
            WHERE provider_id = ?
              AND is_verified = 1
              AND comment IS NOT NULL
            ORDER BY created_at DESC
            LIMIT 3
            """,
            (provider_id,),
        ).fetchall()

        return {
            "provider_id": provider_id,
            "name": provider["name"],
            "equipment": provider["equipment"],
            "capacity": provider["capacity"],
            "working_hours": provider["working_hours"],
            "qualifications": provider["qualifications"],
            "notes": provider["notes"],

            # Provider verification
            "details_verified": bool(provider["verified"]),
            "last_confirmed": provider["last_confirmed"],

            # Services and their price verification
            "services": service_information,

            # Areas served
            "areas": [dict(r) for r in areas],

            # Verified comments only
            "recent_verified_comments": [
                r["comment"] for r in comments
            ],

            "has_phone_number": bool(provider["phone"]),

            **_review_summary(conn, provider_id),
        }

    finally:
        conn.close()

@_safe
def get_provider_contact(
    provider_id: int,
    farmer_agreed: bool
) -> dict:
    """
    Get a provider's phone number.

    ONLY call after the farmer clearly agrees.

    Args:
        provider_id: Provider ID from find_providers.
        farmer_agreed: True only after explicit farmer consent.
    """

    if not farmer_agreed:
        return {
            "error": (
                "The farmer has not agreed yet. Ask for permission first."
            )
        }

    conn = get_conn()

    try:
        provider = conn.execute(
            """
            SELECT name, contact_person, phone
            FROM providers
            WHERE id = ?
              AND is_active = 1
            """,
            (provider_id,),
        ).fetchone()

        if not provider:
            return {
                "error": "Provider not found."
            }

        if not provider["phone"]:
            return {
                "name": provider["name"],
                "phone": None,
                "message": (
                    "Duhuze has no phone number for this provider."
                ),
            }

        return {
            "name": provider["name"],
            "contact_person": provider["contact_person"],
            "phone": provider["phone"],
        }

    finally:
        conn.close()

@_safe
def get_referral_contact(
    service: str,
    sector: str,
    farmer_agreed: bool
) -> dict:
    """
    Get a help contact when no provider exists.

    This contact is NOT necessarily the provider.

    ONLY call after explicit farmer agreement.

    Args:
        service: Service category.
        sector: Farmer's sector.
        farmer_agreed: True only after explicit consent.
    """

    if not farmer_agreed:
        return {
            "error": (
                "The farmer has not agreed yet. Ask for permission first."
            )
        }

    conn = get_conn()

    try:
        service_name = _resolve_service(conn, service)
        location = _resolve_sector(conn, sector)

        if not service_name or not location:
            return {
                "error": "Unknown service or sector."
            }

        referral = _referral(
            conn,
            service_name,
            location["sector"],
            location["district"]
        )

        if not referral or not referral.get("phone"):
            return {
                "found": False
            }

        return {
            "found": True,
            "name": referral["name"],
            "phone": referral["phone"],
            "role": referral.get("role_description"),
            "note": (
                "This contact helps farmers find the service. "
                "It is not necessarily the provider."
            ),
        }

    finally:
        conn.close()

@_safe
def get_subsidy_prices(
    input_name: str = "",
    season: str = ""
) -> dict:
    """
    Nkunganire subsidised prices for seeds and fertilizers.

    Returns total price, subsidy, farmer price and verification status.

    Args:
        input_name: Optional product name, e.g. DAP or Urea.
        season: Optional season, e.g. A or B.
    """

    conn = get_conn()

    try:
        try:
            rows = conn.execute(
                """
                SELECT
                    input_name,
                    season,
                    total_price_per_kg,
                    subsidy_per_kg,
                    farmer_price_per_kg,
                    farmer_price_per_50kg,
                    verified,
                    last_confirmed
                FROM subsidy_prices
                WHERE (
                    ? = ''
                    OR LOWER(input_name) LIKE '%' || LOWER(?) || '%'
                )
                AND (
                    ? = ''
                    OR LOWER(season) LIKE '%' || LOWER(?) || '%'
                )
                ORDER BY input_name, season
                LIMIT 30
                """,
                (input_name, input_name, season, season),
            ).fetchall()

        except sqlite3.OperationalError:
            return {
                "found": False,
                "message": (
                    "No subsidy price table in the database."
                ),
            }

        return {
            "found": bool(rows),
            "prices": [dict(r) for r in rows],
        }

    finally:
        conn.close()

@_safe
def get_programs(program: str = "") -> dict:
    """
    Government or partner programs/services for farmers.

    Examples include Nkunganire.

    Args:
        program: Optional program name filter.
    """

    conn = get_conn()

    try:
        try:
            rows = conn.execute(
                """
                SELECT
                    program,
                    name,
                    how_it_helps,
                    provided_by,
                    how_to_access,
                    ussd_code,
                    contact_note
                FROM program_services
                WHERE (
                    ? = ''
                    OR LOWER(program) LIKE '%' || LOWER(?) || '%'
                )
                ORDER BY program, name
                LIMIT 30
                """,
                (program, program),
            ).fetchall()

        except sqlite3.OperationalError:
            return {
                "found": False,
                "message": (
                    "No programs table in the database."
                ),
            }

        return {
            "found": bool(rows),
            "programs": [dict(r) for r in rows],
        }

    finally:
        conn.close()

@_safe
def get_weather_forecast(sector: str) -> dict:
    """
    Current weather, last 7 days and next 7 days forecast.

    Args:
        sector: Farmer's sector, e.g. Kabarore.
    """

    from app.services.weather import get_weather

    conn = get_conn()

    try:
        location = _resolve_sector(conn, sector)

        if not location:
            return {
                "error": (
                    f"Duhuze has no data for the sector '{sector}'."
                )
            }

        return get_weather(conn, location["sector"])

    finally:
        conn.close()

@_safe
def get_soil_information(sector: str) -> dict:
    """
    Soil properties for a sector.

    Args:
        sector: Farmer's sector, e.g. Kabarore.
    """

    from app.services.soil import get_soil

    conn = get_conn()

    try:
        location = _resolve_sector(conn, sector)

        if not location:
            return {
                "error": (
                    f"Duhuze has no data for the sector '{sector}'."
                )
            }

        return get_soil(conn, location["sector"])

    finally:
        conn.close()

@_safe
def save_provider_review(
    provider_id: int,
    service: str,
    quality: int,
    reliability: int,
    communication: int,
    comment: str = "",
) -> dict:
    """
    Save a farmer's review of a provider.

    The review remains unverified until checked.

    Only call after the farmer has received the service
    and provided all three ratings.

    Args:
        provider_id: Provider being reviewed.
        service: Service received.
        quality: Rating from 1 to 5.
        reliability: Rating from 1 to 5.
        communication: Rating from 1 to 5.
        comment: Optional farmer comment.
    """

    for value in (quality, reliability, communication):
        if int(value) not in (1, 2, 3, 4, 5):
            return {
                "error": (
                    "Ratings must be whole numbers from 1 to 5."
                )
            }

    conn = get_conn()

    try:
        if not conn.execute(
            "SELECT 1 FROM providers WHERE id = ?",
            (provider_id,)
        ).fetchone():
            return {
                "error": "Provider not found."
            }

        service_name = _resolve_service(conn, service)

        service_row = (
            conn.execute(
                "SELECT id FROM services WHERE name = ?",
                (service_name,)
            ).fetchone()
            if service_name else None
        )

        conn.execute(
            """
            INSERT INTO provider_reviews
                (
                    provider_id,
                    service_id,
                    quality_rating,
                    reliability_rating,
                    communication_rating,
                    comment,
                    is_verified
                )
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (
                provider_id,
                service_row["id"] if service_row else None,
                int(quality),
                int(reliability),
                int(communication),
                comment.strip() or None,
            ),
        )

        conn.commit()

        return {
            "saved": True,
            "note": (
                "The review will be checked before it is used."
            ),
        }

    finally:
        conn.close()

# ----------------------------------
# REGISTERED AGENT TOOLS
# ----------------------------------

TOOLS = [
    list_services,
    list_sectors,
    find_providers,
    list_providers,
    get_provider_details,
    get_provider_contact,
    get_referral_contact,
    get_subsidy_prices,
    get_programs,
    get_weather_forecast,
    get_soil_information,
    save_provider_review,
]