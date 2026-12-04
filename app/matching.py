
import re

def _normalize(text):
    """Normalize text for crop and product matching."""
    if not text:
        return ""

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        str(text).lower()
    ).strip()

CROP_KEYWORDS = {
    "Maize": ["maize", "ibigori"],
    "Beans": ["bean", "beans", "ibishyimbo"],
    "Soybean": ["soybean", "soybeans", "soya"],
    "Irish potato": ["irish potato", "potato", "ibirayi"],
    "Cassava": ["cassava", "imyumbati"],
    "Rice": ["rice", "umuceri"],
    "Wheat": ["wheat", "ingano"],
}

def _contains_keyword(information, keyword):
    """Check for a whole keyword or phrase."""
    normalized_keyword = _normalize(keyword)

    if not normalized_keyword:
        return False

    return bool(
        re.search(
            r"\b" + re.escape(normalized_keyword) + r"\b",
            information
        )
    )

def _crop_match(crop, product_information):
    """
    True  = requested crop is explicitly mentioned.
    False = a specific crop list excludes the requested crop.
    None  = available information is insufficient.
    """

    if not crop:
        return None

    information = _normalize(product_information)

    if not information:
        return None

    keywords = CROP_KEYWORDS.get(
        crop,
        [_normalize(crop)]
    )

    # Check whether the requested crop is mentioned.
    if any(
        _contains_keyword(information, keyword)
        for keyword in keywords
    ):
        return True

    # Generic descriptions do not prove crop availability.
    generic_terms = [
        "improved seeds",
        "certified seeds",
        "improved",
        "certified",
        "imbuto zindobanure",
        "imbuto nziza",
        "seeds",
    ]

    if any(
        _contains_keyword(information, term)
        for term in generic_terms
    ):
        return None

    # Check whether other specific crops are listed.
    all_crop_keywords = [
        keyword
        for crop_keywords in CROP_KEYWORDS.values()
        for keyword in crop_keywords
    ]

    has_specific_crop = any(
        _contains_keyword(information, keyword)
        for keyword in all_crop_keywords
    )

    if has_specific_crop:
        return False

    return None

def match_providers(conn, service, sector, limit=None, crop=None):
    """
    Match providers using:
    - Requested agricultural service
    - Crop compatibility
    - Location
    - Verified price information
    - Provider verification
    - Verified farmer reviews
    """

    rows = conn.execute(
        """
        SELECT DISTINCT
            p.id,
            p.name,
            p.contact_person,
            p.phone,
            p.notes,
            p.equipment,
            p.capacity,
            p.working_hours,
            p.verified,
            p.last_confirmed,
            p.qualifications,
            p.covers_whole_district,
            hl.sector AS home_sector,
            hl.district AS home_district,
            ps.price,
            ps.price_unit,
            ps.price_notes,
            ps.available,
            ps.price_verified,
            ps.price_last_confirmed
        FROM providers p
        JOIN provider_services ps
            ON ps.provider_id = p.id
        JOIN services s
            ON s.id = ps.service_id
        JOIN provider_areas pa
            ON pa.provider_id = p.id
        JOIN locations al
            ON al.id = pa.location_id
        LEFT JOIN locations hl
            ON hl.id = p.location_id
        WHERE s.name = ?
          AND al.sector = ?
          AND p.is_active = 1
          AND ps.available = 1
        """,
        (service, sector),
    ).fetchall()

    providers = []

    for row in rows:

        provider = dict(row)

        product_information = " ".join([
            provider.get("notes") or "",
            provider.get("price_notes") or "",
        ])

        crop_match = _crop_match(
            crop,
            product_information
        )

        score = 0
        reasons = []

        # 1. Crop compatibility
        if crop:

            if crop_match is True:
                score += 100

                reasons.append(
                    f"Amakuru agaragaza ko atanga imbuto za {crop}."
                )

            elif crop_match is False:
                score -= 50

                reasons.append(
                    f"Nta makuru agaragaza ko atanga imbuto za {crop}."
                )

            else:
                reasons.append(
                    "Amakuru ku gihingwa atanga ntarahagije."
                )

        # 2. Location
        if provider.get("home_sector") == sector:

            score += 20

            reasons.append(
                f"Aherereye muri {sector}."
            )

        elif provider.get("covers_whole_district"):

            score += 10

            reasons.append(
                "Yagaragajwe ko akorera mu karere kose."
            )

        # 3. Price verification
        provider["price_verified"] = bool(
            provider.get("price_verified")
        )

        if provider.get("price") is not None:

            if provider["price_verified"]:

                score += 5

                reasons.append(
                    "Igiciro kiri muri database kandi cyaragenzuwe."
                )

            else:

                reasons.append(
                    "Igiciro kiri muri database ariko ntikiragenzurwa. "
                    "Umuhinzi agomba kubanza kukyemeza kuri provider."
                )

        else:

            reasons.append(
                "Igiciro ntikiramenyekana; kigomba kubazwa provider."
            )

        # 4. Provider verification
        if provider.get("verified"):

            score += 3

            reasons.append(
                "Amakuru ya provider yaragenzuwe."
            )

        else:

            reasons.append(
                "Amakuru ya provider ntaragenzurwa."
            )

        # 5. Verified farmer reviews only
        review = conn.execute(
            """
            SELECT
                COUNT(*) AS review_count,
                AVG(
                    (
                        quality_rating +
                        reliability_rating +
                        communication_rating
                    ) / 3.0
                ) AS average_rating
            FROM provider_reviews
            WHERE provider_id = ?
              AND is_verified = 1
            """,
            (provider["id"],)
        ).fetchone()

        provider["verified_review_count"] = (
            review["review_count"]
        )

        provider["verified_average_rating"] = (
            review["average_rating"]
        )

        if (
            review["review_count"] > 0
            and review["average_rating"] is not None
        ):

            score += min(review["average_rating"], 5) * 2

            reasons.append(
                "Afite ibitekerezo by'abahinzi byagenzuwe."
            )

        else:

            reasons.append(
                "Nta bitekerezo by'abahinzi byagenzuwe biraboneka."
            )

        # 6. Matching information
        provider["crop_match"] = crop_match
        provider["match_score"] = round(score, 2)
        provider["match_reasons"] = reasons

        providers.append(provider)

    # 7. Ranking
    providers.sort(
        key=lambda item: (
            0 if item["crop_match"] is True else
            1 if item["crop_match"] is None else 2,
            -item["match_score"],
            item["name"].lower()
        )
    )

    if limit is not None:
        providers = providers[:limit]

    if not providers:

        return {
            "found": False,
            "count": 0,
            "message": (
                f"No provider found for {service} in {sector}."
            ),
            "providers": []
        }

    return {
        "found": True,
        "count": len(providers),
        "message": "Providers matched successfully.",
        "providers": providers
    }