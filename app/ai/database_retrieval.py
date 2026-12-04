
import json
import re

from app.db import get_conn


# Words that do not add much meaning to an agricultural search.
STOP_WORDS = {
    "ni", "na", "ko", "ku", "mu", "i", "ya", "ye", "ayo",
    "iki", "ikihe", "gute", "ese", "eseho", "none", "ubwo",
    "ndashaka", "nkeneye", "mfite", "mbwira", "nsobanurira",
    "please", "the", "and", "for", "what", "how", "where",
    "can", "i", "need", "want", "is", "are", "do", "does"
}


# Kinyarwanda and English agricultural vocabulary.
SYNONYMS = {
    "ifumbire": [
        "fertilizer", "fertiliser", "dap", "urea", "npk",
        "compost", "manure"
    ],
    "fertilizer": ["ifumbire", "dap", "urea", "npk"],
    "imbuto": ["seed", "seeds", "maize seed", "improved seeds"],
    "ibigori": ["maize", "corn", "ibigori"],
    "maize": ["ibigori", "corn"],
    "nkunganire": [
        "smart nkunganire", "subsidy", "subsidized",
        "subsidised", "government support"
    ],
    "subsidy": ["nkunganire", "smart nkunganire"],
    "kuhira": ["irrigation", "amazi", "watering"],
    "irrigation": ["kuhira", "amazi"],
    "udukoko": ["pest", "insects", "pests"],
    "indwara": ["disease", "plant disease"],
    "isarura": ["harvesting", "harvest", "gusarura"],
    "gutegura": ["land preparation", "ploughing", "plowing"],
    "kabarore": ["kabarore"],
    "gatsibo": ["gatsibo"],
    "igihembwe": ["season"],
    "season": ["igihembwe"],
}


def _tokens(message):
    """Extract useful words from a farmer's message."""
    text = message.lower()
    words = re.findall(r"[a-zA-Z0-9]+|[^\W\d_]+", text, re.UNICODE)

    result = []

    for word in words:
        if len(word) < 2 or word in STOP_WORDS:
            continue

        if word not in result:
            result.append(word)

        for synonym in SYNONYMS.get(word, []):
            if synonym not in result:
                result.append(synonym.lower())

    return result


def _search_rows(conn, table, columns, tokens, extra_condition="", extra_params=()):
    """
    Search multiple columns using individual keywords.
    Returns database rows and a simple relevance score.
    """
    if not tokens:
        return []

    conditions = []
    params = []

    for token in tokens:
        for column in columns:
            conditions.append(f"LOWER(COALESCE({column}, '')) LIKE ?")
            params.append(f"%{token}%")

    where = "(" + " OR ".join(conditions) + ")"

    if extra_condition:
        where = f"{where} AND ({extra_condition})"
        params.extend(extra_params)

    rows = conn.execute(
        f"SELECT * FROM {table} WHERE {where} LIMIT 100",
        params
    ).fetchall()

    results = []

    for row in rows:
        data = dict(row)
        searchable_text = " ".join(
            str(value).lower()
            for value in data.values()
            if value is not None
        )

        score = sum(
            1 for token in tokens
            if token in searchable_text
        )

        if score:
            results.append((score, data))

    results.sort(key=lambda item: item[0], reverse=True)

    return results


def search_database(message, limit=20):
    """
    Search Duhuze's agricultural database using meaningful keywords.

    Searches:
    - Agricultural services
    - Smart Nkunganire information
    - Subsidy prices
    - Providers and their services
    - Provider locations and availability
    - Referral contacts
    - Farmer reviews
    - Cached soil and weather information

    Only returns information stored in the database.
    It does not invent missing information.
    """

    if not message or not message.strip():
        return []

    tokens = _tokens(message)

    if not tokens:
        return []

    conn = get_conn()
    results = []

    try:
        # 1. Agricultural services
        matches = _search_rows(
            conn,
            "services",
            ["name"],
            tokens
        )

        for score, data in matches:
            results.append({
                "type": "service",
                "score": score,
                "data": data
            })

        # 2. Smart Nkunganire and other agricultural programs
        matches = _search_rows(
            conn,
            "program_services",
            [
                "program",
                "name",
                "how_it_helps",
                "provided_by",
                "how_to_access",
                "ussd_code",
                "contact_note",
                "source"
            ],
            tokens
        )

        for score, data in matches:
            results.append({
                "type": "program_service",
                "score": score,
                "data": data
            })

        # 3. Subsidy and agricultural input prices
        matches = _search_rows(
            conn,
            "subsidy_prices",
            [
                "input_name",
                "season",
                "source"
            ],
            tokens
        )

        for score, data in matches:
            results.append({
                "type": "subsidy_price",
                "score": score,
                "data": data
            })

        # 4. Providers and the services they offer
        provider_rows = conn.execute("""
            SELECT
                p.id,
                p.name,
                p.contact_person,
                p.phone,
                p.equipment,
                p.capacity,
                p.working_hours,
                p.qualifications,
                p.notes,
                p.source,
                p.verified,
                p.is_test,
                p.is_active,
                p.last_confirmed,
                p.covers_whole_district,
                l.sector,
                l.district,
                s.name AS service_name,
                ps.price,
                ps.price_unit,
                ps.price_notes,
                ps.available,
                ps.price_verified,
                ps.price_last_confirmed
            FROM providers p
            LEFT JOIN locations l
                ON p.location_id = l.id
            LEFT JOIN provider_services ps
                ON p.id = ps.provider_id
            LEFT JOIN services s
                ON ps.service_id = s.id
            WHERE p.is_active = 1
            LIMIT 500
        """).fetchall()

        for row in provider_rows:
            data = dict(row)

            searchable_text = " ".join(
                str(value).lower()
                for value in data.values()
                if value is not None
            )

            score = sum(
                1 for token in tokens
                if token in searchable_text
            )

            if score:
                results.append({
                    "type": "provider",
                    "score": score,
                    "data": data
                })

        # 5. Provider referral contacts
        matches = _search_rows(
            conn,
            "referral_contacts",
            [
                "name",
                "service_category",
                "district",
                "sector",
                "role_description",
                "source"
            ],
            tokens,
            extra_condition="is_active = 1"
        )

        for score, data in matches:
            results.append({
                "type": "referral_contact",
                "score": score,
                "data": data
            })

        # 6. Farmer reviews
        review_rows = conn.execute("""
            SELECT
                r.id,
                r.provider_id,
                p.name AS provider_name,
                s.name AS service_name,
                r.quality_rating,
                r.reliability_rating,
                r.communication_rating,
                r.comment,
                r.created_at,
                r.is_verified
            FROM provider_reviews r
            LEFT JOIN providers p
                ON r.provider_id = p.id
            LEFT JOIN services s
                ON r.service_id = s.id
            LIMIT 500
        """).fetchall()

        for row in review_rows:
            data = dict(row)

            searchable_text = " ".join(
                str(value).lower()
                for value in data.values()
                if value is not None
            )

            score = sum(
                1 for token in tokens
                if token in searchable_text
            )

            if score:
                results.append({
                    "type": "provider_review",
                    "score": score,
                    "data": data
                })

        # 7. Cached soil and weather information
        cache_rows = conn.execute("""
            SELECT key, fetched_at, payload
            FROM api_cache
            LIMIT 500
        """).fetchall()

        for row in cache_rows:
            data = dict(row)

            searchable_text = str(data["key"]).lower()

            score = sum(
                1 for token in tokens
                if token in searchable_text
            )

            if score:
                try:
                    payload = json.loads(data["payload"])
                except (json.JSONDecodeError, TypeError):
                    payload = None

                results.append({
                    "type": "cached_information",
                    "score": score,
                    "key": data["key"],
                    "fetched_at": data["fetched_at"],
                    "data": payload
                })

        # Return the most relevant information first.
        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return results[:limit]

    finally:
        conn.close()
