import re

from app.db import get_conn
from app.matching import match_providers
from app.ai.understanding import understand_request
from app.ai.text_utils import clean, matches, parse_number


SERVICE_QUESTIONS = {
    "Land Preparation": [
        ("sector", "Muri akahe karere n'umurenge muherereyemo?"),
        ("farm_size", "Ufite ubuso bungana na hegitari zingahe?"),
        ("land_type", "Ukeneye guhingisha imashini cyangwa ubundi buryo?"),
        ("date", "Ni ryari wifuza ko umurima wawe utegurwa?")
    ],

    "Seeds and Fertilizers": [
        ("crop", "Ni ikihe gihingwa ushaka guhinga?"),
        ("sector", "Muri akahe karere n'umurenge muherereyemo?"),
        ("season", "Ni ikihe gihembwe cy'ihinga uteganya?"),
        ("nkunganire", "Urashaka ibicuruzwa bya Nkunganire cyangwa ibisanzwe?"),
        ("quantity", "Ukeneye imbuto cyangwa ifumbire bingana iki?")
    ],

    "Irrigation Services": [
        ("sector", "Muri akahe karere n'umurenge muherereyemo?"),
        ("farm_size", "Ufite ubuso bungana na hegitari zingahe?"),
        ("water_source", "Amazi yo kuhira uyakura he?"),
        ("irrigation_type", "Ukeneye gushyirirwaho irrigation system cyangwa kuyisana?")
    ],

    "Pest and Disease Control": [
        ("crop", "Ni ikihe gihingwa gifite ikibazo?"),
        ("problem", "Ni ibihe bimenyetso cyangwa indwara wabonye ku gihingwa?"),
        ("sector", "Muri akahe karere n'umurenge muherereyemo?"),
        ("extent", "Ikibazo cyageze ku buso bungana iki?")
    ],

    "Harvesting Services": [
        ("crop", "Ni ikihe gihingwa ushaka gusarura?"),
        ("sector", "Muri akahe karere n'umurenge muherereyemo?"),
        ("farm_size", "Ufite ubuso bungana na hegitari zingahe?"),
        ("quantity", "Uteganya gusarura umusaruro ungana iki?"),
        ("date", "Uzifuza gusarura ryari?")
    ],

    "Post-Harvest Services": [
        ("crop", "Ni ikihe gihingwa wasaruye?"),
        ("quantity", "Umusaruro wawe ungana iki?"),
        ("post_harvest_type", "Ukeneye kumisha, kubika, gutunganya cyangwa gupakira umusaruro?"),
        ("sector", "Umusaruro wawe uri mu wuhe murenge?")
    ],

    "Transportation and Market Services": [
        ("crop", "Ni uwuhe musaruro ushaka gutwara?"),
        ("quantity", "Umusaruro ungana iki?"),
        ("origin", "Umusaruro uri hehe ubu?"),
        ("destination", "Urashaka ko ujyanwa hehe?"),
        ("date", "Urashaka ko utwarwa ryari?")
    ]
}


class ConversationManager:

    def __init__(self):

        self.service = None
        self.answers = {}
        self.questions = []
        self.current_question = 0
        self.started = False

        self.matched_providers = []
        self.selected_provider = None

        self.waiting_for_provider_choice = False
        self.waiting_for_connection_consent = False
        self.waiting_for_referral_consent = False
        self.waiting_for_service_completion = False
        self.waiting_for_followup = False

        self.referral_contact = None

        self.review_step = None
        self.review_data = {}

        # This flag can later be used by the telephone integration.
        self.end_requested = False

    def start(self):

        self.started = True
        self.end_requested = False

        return (
            "Muraho neza! Murakaza neza kuri Duhuze. "
            "Ni iyihe serivise y'ubuhinzi mwifuza?"
        )

    # --------------------------------------------------
    # GENERAL CONVERSATION HELPERS
    # --------------------------------------------------

    def _is_end_request(self, message):

        answer = message.lower().strip()

        end_phrases = [
            "murabeho",
            "murabeho neza",
            "ndarangije ikiganiro",
            "ndarangije",
            "ndashaka guhagarika ikiganiro",
            "ndashaka guhagarika",
            "ndahagaritse",
            "ndagiye",
            "turarangije",
            "byarangiye",
            "ndashaka gusoza"
        ]

        return matches(message, end_phrases)

    def _prompt_followup(self):

        self.waiting_for_followup = True

        return (
            "Ese hari ikindi twabafasha? "
            "Mushobora kutubwira indi service mukeneye "
            "cyangwa mukatubaza ibindi bijyanye n'ubuhinzi."
        )

    def _reset_request(self):

        self.service = None
        self.answers = {}
        self.questions = []
        self.current_question = 0

        self.matched_providers = []
        self.selected_provider = None

        self.waiting_for_provider_choice = False
        self.waiting_for_connection_consent = False
        self.waiting_for_referral_consent = False
        self.waiting_for_service_completion = False

        self.referral_contact = None

        self.review_step = None
        self.review_data = {}

        self.waiting_for_followup = False

    def _is_courtesy_message(self, message):

        answer = message.lower().strip()

        courtesy_phrases = [
            "murakoze",
            "namwe murakoze",
            "murakoze cyane",
            "urakoze",
            "namwe",
            "oya",
            "oya murakoze",
            "ntakindi",
            "nta kindi",
            "ntacyo",
            "oya nta kindi",
            "no",
            "thanks"
        ]

        return matches(message, courtesy_phrases)

    # --------------------------------------------------
    # MAIN MESSAGE PROCESSING
    # --------------------------------------------------

    def process_message(self, message):

        message = message.strip()

        if not message:
            return "Mbabarira, mwongere mutubwire."

        # 1. Farmer clearly requests to end the conversation.
        if self._is_end_request(message):

            self.end_requested = True
            self.waiting_for_followup = False

            return (
                "Murakoze gukoresha Duhuze. "
                "Twishimiye ko twabashije kubafasha. "
                "Mugire umunsi mwiza!"
            )

        self.end_requested = False

        # 2. Continue after a completed request.
        if self.waiting_for_followup:

            if self._is_courtesy_message(message):

                return (
                    "Nta kibazo. Murakoze namwe. "
                    "Duhuze iracyahari kugira ngo ibafashe. "
                    "Niba hari indi service mukeneye, "
                    "mushobora kuyitubwira."
                )

            if matches(message, [
                "yego",
                "yes",
                "ego",
                "ndifuza",
                "ndabishaka"
            ]):

                self.waiting_for_followup = False
                self._reset_request()

                return (
                    "Ni byiza. Tubwire service nshya "
                    "y'ubuhinzi mukeneye."
                )

            # A new request starts a fresh search.
            self._reset_request()

        # 3. Handle referral consent.
        if self.waiting_for_referral_consent:
            return self._handle_referral_consent(message)

        # 4. Receive farmer's budget.
        if self.answers.get("waiting_for_budget"):

            amount = parse_number(message)

            if amount is None:
                return (
                    "Mbabarira, sinabonye umubare wa budget. "
                    "Mwambwira amafaranga mwateganyije muri RWF?"
                )

            self.answers["budget"] = message
            self.answers["budget_amount"] = int(amount)
            self.answers.pop("waiting_for_budget")

            return self._find_providers()

        # 5. Farmer chooses a provider.
        if self.waiting_for_provider_choice:
            return self._choose_provider(message)

        # 6. Farmer confirms whether they want to contact provider.
        if self.waiting_for_connection_consent:
            return self._handle_connection_consent(message)

        # 7. Check whether farmer received the service.
        if self.waiting_for_service_completion:
            return self._check_service_completion(message)

        # 8. Collect provider review.
        if self.review_step:
            return self._collect_review(message)

        # 9. Identify requested service.
        if self.service is None:

            detected = understand_request(message)
            self.service = detected["service"]

            if self.service is None:
                return (
                    "Mbabarira, sinasobanukiwe service mukeneye. "
                    "Ese mukeneye imbuto, kuhira, gutegura umurima "
                    "cyangwa indi service y'ubuhinzi?"
                )

            self.answers.update({
                key: value
                for key, value in detected.items()
                if value is not None and key != "service"
            })

            self.questions = SERVICE_QUESTIONS[self.service]

            return self._next_question()

        # 10. Protect against accessing questions outside the list.
        if self.current_question >= len(self.questions):
            return self._finish_conversation()

        # 11. Save answer to previous question.
        previous_key = self.questions[self.current_question][0]
        self.answers[previous_key] = message

        self.current_question += 1

        return self._next_question()

    # --------------------------------------------------
    # QUESTIONS AND REQUEST COMPLETION
    # --------------------------------------------------

    def _next_question(self):

        while self.current_question < len(self.questions):

            key, question = self.questions[self.current_question]

            if self.answers.get(key):
                self.current_question += 1
                continue

            return question

        return self._finish_conversation()

    def _finish_conversation(self):

        if not self.answers.get("budget"):

            self.answers["waiting_for_budget"] = True

            return (
                "Murakoze kuduha ayo makuru. "
                "Mbere yo gushaka abatanga service, "
                "twifuza kumenya amafaranga mwateganyije. "
                "Budget yanyu ni angahe mu mafaranga y'u Rwanda?"
            )

        return self._find_providers()

    def _get_quantity(self):

        return parse_number(self.answers.get("quantity", ""))

    # --------------------------------------------------
    # REFERRAL SEARCH
    # --------------------------------------------------

    def _find_referral_contact(self, conn, sector, district):

        referral = conn.execute(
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
            (
                self.service,
                district,
                sector,
                sector,
                district
            )
        ).fetchone()

        return dict(referral) if referral else None

    def _handle_referral_consent(self, message):

        answer = message.lower().strip()

        yes_answers = [
            "yego",
            "yes",
            "ndabyemeye",
            "ndemeye",
            "ego",
            "ndabishaka"
        ]

        no_answers = [
            "oya",
            "no",
            "simbishaka",
            "oya rwose",
            "sinemeye"
        ]

        if matches(message, yes_answers):

            self.waiting_for_referral_consent = False

            contact = self.referral_contact

            if not contact:

                self.referral_contact = None

                return (
                    "Mbabarira, nta makuru ya contact "
                    "dushobora kubaha ubu. "
                    + self._prompt_followup()
                )

            if not contact.get("phone"):

                self.referral_contact = None

                return (
                    "Mbabarira, nta nimero ya telefoni dufite "
                    "kuri iyo contact. "
                    + self._prompt_followup()
                )

            contact_name = contact["name"]
            contact_phone = contact["phone"]

            self.referral_contact = None

            return (
                "Murakoze. Dore amakuru y'abo mushobora "
                "kubaza ubufasha:\n\n"
                f"Izina: {contact_name}\n"
                f"Nimero ya telefoni: {contact_phone}\n\n"
                "Iyi nimero ni iyo kubaza ubufasha no kumenya "
                "aho mwabona serivisi mukeneye. "
                "Ntabwo bivuze ko aba ari bo ubwabo batanga "
                "cyangwa bashyiraho iyo service.\n\n"
                "Mushobora kubahamagara mukabasobanurira "
                "ibyo mukeneye.\n\n"
                + self._prompt_followup()
            )

        if matches(message, no_answers):

            self.waiting_for_referral_consent = False
            self.referral_contact = None

            return (
                "Nta kibazo. Turubaha icyemezo cyanyu. "
                + self._prompt_followup()
            )

        return "Musubize Yego cyangwa Oya."

    # --------------------------------------------------
    # PROVIDER SEARCH
    # --------------------------------------------------

    def _find_providers(self):

        sector_input = self.answers.get("sector")

        if not sector_input:
            return (
                "Tubwire umurenge muherereyemo kugira ngo "
                "dushake providers."
            )

        conn = get_conn()

        try:

            locations = conn.execute(
                """
                SELECT DISTINCT sector, district
                FROM locations
                """
            ).fetchall()

            normalized_input = re.sub(
                r"[^a-z0-9]+",
                " ",
                str(sector_input).lower()
            ).strip()

            matched_location = None

            # Match both sector and district.
            for location in locations:

                db_sector = re.sub(
                    r"[^a-z0-9]+",
                    " ",
                    location["sector"].lower()
                ).strip()

                db_district = re.sub(
                    r"[^a-z0-9]+",
                    " ",
                    location["district"].lower()
                ).strip()

                if (
                    db_sector in normalized_input
                    and db_district in normalized_input
                ):
                    matched_location = location
                    break

            # If district was not included, match sector alone.
            if matched_location is None:

                for location in locations:

                    db_sector = re.sub(
                        r"[^a-z0-9]+",
                        " ",
                        location["sector"].lower()
                    ).strip()

                    if db_sector in normalized_input:
                        matched_location = location
                        break

            if matched_location is None:

                return (
                    f"Ntitwashoboye kumenya umurenge muri "
                    f"'{sector_input}'. Mwongera mukatubwira "
                    "izina ry'umurenge n'akarere murimo."
                )

            sector = matched_location["sector"]
            district = matched_location["district"]

            self.answers["sector"] = sector
            self.answers["district"] = district

            result = match_providers(
                conn,
                self.service,
                sector,
                limit=None,
                crop=self.answers.get("crop")
            )

            # No provider found: search referral contacts.
            if not result["found"]:

                referral = self._find_referral_contact(
                    conn,
                    sector,
                    district
                )

                if referral:

                    self.referral_contact = referral

                    if referral.get("phone"):

                        self.waiting_for_referral_consent = True

                        return (
                            f"Mbabarira, nta provider twabonye utanga "
                            f"{self.service} muri {sector}, {district}.\n\n"
                            "Ariko dufite nimero y'abo mushobora "
                            "kubaza ubufasha kugira ngo bamenye "
                            "aho mwabona iyi service.\n\n"
                            "Iyi nimero si iy'umuntu twemeje ko "
                            "ashyiraho cyangwa atanga iyi service.\n\n"
                            "Ese murifuza ko tubaha nimero yabo? "
                            "Musubize Yego cyangwa Oya."
                        )

                    self.referral_contact = None

                    return (
                        f"Mbabarira, nta provider twabonye utanga "
                        f"{self.service} muri {sector}, {district}.\n\n"
                        "Hari contact y'ubufasha muri system yacu, "
                        "ariko nta nimero yayo dufite ubu.\n\n"
                        + self._prompt_followup()
                    )

                return (
                    f"Mbabarira, nta provider cyangwa contact "
                    f"y'ubufasha twabonye kuri {self.service} "
                    f"muri {sector}, {district}.\n\n"
                    + self._prompt_followup()
                )

            self.matched_providers = result["providers"]

            budget = self.answers.get("budget_amount")
            quantity = self._get_quantity()

            response = [
                f"Twabonye providers {result['count']} batanga "
                f"{self.service} muri {sector}, {district}."
            ]

            affordable = []
            over_budget = []
            unknown_price = []

            response.append("\nDore amakuru yabo:")

            for index, provider in enumerate(
                self.matched_providers,
                start=1
            ):

                name = provider["name"]
                price = provider["price"]
                unit = provider.get("price_unit") or ""

                response.append(f"\n{index}. {name}")

                price_applies = (
                    not self.answers.get("crop")
                    or provider.get("crop_match") is True
                )

                if price is not None and price_applies:

                    response.append(
                        f"Igiciro kizwi: {price:,.0f} {unit}"
                    )

                    if (
                        quantity is not None
                        and "kg" in unit.lower()
                    ):

                        total = price * quantity

                        response.append(
                            f"Igiciro cyose kuri {quantity:g} kg: "
                            f"{total:,.0f} RWF"
                        )

                        if budget is not None and total <= budget:

                            affordable.append((name, total))

                            response.append(
                                "Iki giciro kiri muri budget mwatubwiye."
                            )

                        elif budget is not None:

                            over_budget.append((name, total))

                            response.append(
                                f"Iki giciro kirenze budget ho "
                                f"{total - budget:,.0f} RWF."
                            )

                    else:

                        response.append(
                            "Ntiturashobora kubara igiciro cyose "
                            "kuko ingano cyangwa igipimo cy'igiciro "
                            "bitazwi neza."
                        )

                else:

                    unknown_price.append(name)

                    response.append(
                        "Igiciro ntikiramenyekana kuri iki gihingwa. "
                        "Muzakibaze provider."
                    )

                # Phone number.
                if provider.get("phone"):

                    response.append(
                        f"Nimero ya telefoni: {provider['phone']}"
                    )

                else:

                    response.append(
                        "Nta nimero ya telefoni dufite."
                    )

                # Verification status.
                if provider.get("verified"):

                    response.append(
                        "Amakuru y'uyu provider yaragenzuwe."
                    )

                else:

                    response.append(
                        "Amakuru y'uyu provider ntaragenzurwa."
                    )

                # Other information stored in the database.
                if provider.get("qualifications"):

                    response.append(
                        f"Ubumenyi n'ibyangombwa: "
                        f"{provider['qualifications']}"
                    )

                if provider.get("equipment"):

                    response.append(
                        f"Ibikoresho afite: {provider['equipment']}"
                    )

                if provider.get("capacity"):

                    response.append(
                        f"Ubushobozi afite: {provider['capacity']}"
                    )

                if provider.get("price_notes"):

                    response.append(
                        f"Andi makuru ku giciro: "
                        f"{provider['price_notes']}"
                    )

                # Verified farmer reviews.
                review = conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total_reviews,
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

                if review["total_reviews"] > 0:

                    response.append(
                        f"Ibitekerezo by'abahinzi byagenzuwe: "
                        f"{review['total_reviews']}"
                    )

                    response.append(
                        f"Impuzandengo y'amanota: "
                        f"{review['average_rating']:.1f}/5"
                    )

                else:

                    response.append(
                        "Nta bitekerezo by'abahinzi byagenzuwe biraboneka."
                    )

            # Recommendation based on known prices.
            response.append("\nInama ya Duhuze:")

            if affordable:

                best_name, best_total = min(
                    affordable,
                    key=lambda item: item[1]
                )

                response.append(
                    f"{best_name} ni we twagira inama yo kubanza "
                    f"kugenzura kuko igiciro kizwi kingana na "
                    f"{best_total:,.0f} RWF kiri muri budget yanyu."
                )

            elif over_budget:

                response.append(
                    "Ibiciro bizwi birenze budget mwatubwiye. "
                    "Mushobora kubanza kubaza niba hari igiciro "
                    "cyagabanyijwe."
                )

            else:

                response.append(
                    "Nta giciro gihagije kizwi cyo kugereranya "
                    "na budget yanyu. Muzabanze mwemeze ibiciro "
                    "kuri providers."
                )

            if unknown_price:

                response.append(
                    "Abafite ibiciro bitazwi: "
                    + ", ".join(unknown_price)
                )

            response.append(
                "\nHitamo provider ukoresheje nimero ye iri ku rutonde. "
                "Urugero: 1."
            )

            self.waiting_for_provider_choice = True

            return "\n".join(response)

        finally:
            conn.close()

    # --------------------------------------------------
    # CHOOSE PROVIDER
    # --------------------------------------------------

    def _choose_provider(self, message):

        choice = parse_number(message)

        if choice is None and "mbere" in clean(message).split():
            choice = 1

        if choice is None:

            return (
                "Hitamo provider ukoresheje nimero ye iri "
                "ku rutonde, urugero: 1."
            )

        index = int(choice) - 1

        if index < 0 or index >= len(self.matched_providers):

            return (
                "Iyo nimero ntiri ku rutonde. "
                "Ongera uhitemo nimero ya provider."
            )

        self.selected_provider = self.matched_providers[index]
        self.waiting_for_provider_choice = False

        provider = self.selected_provider

        if provider.get("phone"):

            self.waiting_for_connection_consent = True

            return (
                f"Muhisemo {provider['name']}. "
                f"Nimero ye ni {provider['phone']}. "
                "Ese muremera ko muyihamagara kugira ngo "
                "muvugane kuri iyo service? "
                "Musubize Yego cyangwa Oya."
            )

        return (
            f"Muhisemo {provider['name']}, ariko nta nimero "
            "ye ya telefoni dufite ubu.\n\n"
            + self._offer_other_providers()
        )

    # --------------------------------------------------
    # OFFER ANOTHER PROVIDER
    # --------------------------------------------------

    def _offer_other_providers(self):

        selected_id = (
            self.selected_provider.get("id")
            if self.selected_provider else None
        )

        remaining = [
            provider
            for provider in self.matched_providers
            if provider.get("id") != selected_id
        ]

        self.matched_providers = remaining
        self.selected_provider = None

        if not remaining:

            self.waiting_for_provider_choice = False

            return self._prompt_followup()

        self.waiting_for_provider_choice = True

        response = [
            "Dore abandi providers twabonye mushobora guhitamo:"
        ]

        for index, provider in enumerate(remaining, start=1):

            line = f"{index}. {provider['name']}"

            if provider.get("phone"):
                line += f" - {provider['phone']}"
            else:
                line += " - Nta nimero dufite."

            response.append(line)

        response.append(
            "\nHitamo undi provider ukoresheje nimero ye."
        )

        return "\n".join(response)

    # --------------------------------------------------
    # CONNECTION CONSENT
    # --------------------------------------------------

    def _handle_connection_consent(self, message):

        answer = message.lower().strip()

        yes_answers = [
            "yego",
            "yes",
            "ndabyemeye",
            "ndemeye",
            "ego"
        ]

        no_answers = [
            "oya",
            "no",
            "simbishaka",
            "oya rwose"
        ]

        if matches(message, yes_answers):

            self.waiting_for_connection_consent = False
            self.waiting_for_service_completion = True

            return (
                f"Murakoze. Nimero ya provider "
                f"{self.selected_provider['name']} ni "
                f"{self.selected_provider['phone']}. "
                "Mushobora kuyihamagara mukamusobanurira service "
                "mukeneye mukumvikana ku buryo muzayihabwa "
                "n'ibiciro byayo.\n\n"
                "Nyuma yo kuvugana na provider, mwatubwira "
                "niba mwarabonye service kugira ngo dukomeze kubafasha."
            )

        if matches(message, no_answers):

            self.waiting_for_connection_consent = False

            return self._offer_other_providers()

        return "Musubize Yego cyangwa Oya."

    # --------------------------------------------------
    # CHECK SERVICE COMPLETION
    # --------------------------------------------------

    def _check_service_completion(self, message):

        answer = message.lower().strip()

        yes_answers = [
            "yego",
            "yes",
            "narayibonye",
            "narahawe",
            "ego"
        ]

        no_answers = [
            "oya",
            "no",
            "sindayibona",
            "sindahabwa"
        ]

        if matches(message, yes_answers):

            self.waiting_for_service_completion = False
            self.review_step = "quality"

            return (
                "Ni byiza cyane! Twishimiye ko mwabonye service "
                "mukeneye. Turifuza kumenya uko mwakiriye "
                "service mwahawe.\n\n"
                "Mwayihaye amanota angahe kuva kuri 1 kugeza kuri 5? "
                "1 ni nabi cyane, 5 ni byiza cyane."
            )

        if matches(message, no_answers):

            self.waiting_for_service_completion = False

            return (
                "Murakoze kutumenyesha. Ntimugire ikibazo. "
                "Reka turebe niba hari abandi providers twabonye "
                "bashobora kubafasha.\n\n"
                + self._offer_other_providers()
            )

        return (
            "Ese mwamaze guhabwa service? "
            "Musubize Yego cyangwa Oya."
        )

    # --------------------------------------------------
    # COLLECT PROVIDER REVIEW
    # --------------------------------------------------

    def _collect_review(self, message):

        rating_value = parse_number(message)
        rating_match = (
            rating_value
            if rating_value in (1, 2, 3, 4, 5)
            else None
        )

        if self.review_step in [
            "quality",
            "reliability",
            "communication"
        ]:

            if not rating_match:

                return (
                    "Mwatanga amanota ari hagati ya 1 na 5. "
                    "Urugero: 4."
                )

            rating = int(rating_match)

            if self.review_step == "quality":

                self.review_data["quality_rating"] = rating
                self.review_step = "reliability"

                return (
                    "Murakoze. Provider yubahirije ibyo "
                    "yabasezeranyije ku gihe no ku byo mwumvikanyeho? "
                    "Mumuha amanota angahe kuva kuri 1 kugeza kuri 5?"
                )

            if self.review_step == "reliability":

                self.review_data["reliability_rating"] = rating
                self.review_step = "communication"

                return (
                    "Murakoze. Uko provider yabavugishije "
                    "n'uko yabasobanuriye serivisi byari bimeze gute? "
                    "Mumuha amanota angahe kuva kuri 1 kugeza kuri 5?"
                )

            if self.review_step == "communication":

                self.review_data["communication_rating"] = rating
                self.review_step = "comment"

                return (
                    "Murakoze. Hari ikindi gitekerezo mwifuza "
                    "kuduha kuri service mwahawe? "
                    "Mushobora no gusubiza ngo Nta kindi."
                )

        if self.review_step == "comment":

            comment = None if matches(message, [
                "nta kindi",
                "oya",
                "ntacyo",
                "no"
            ]) else message

            self.review_data["comment"] = comment

            return self._save_review()

        return "Mbabarira, ongera utubwire."

    # --------------------------------------------------
    # SAVE PROVIDER REVIEW
    # --------------------------------------------------

    def _save_review(self):

        provider = self.selected_provider

        conn = get_conn()

        try:

            service_row = conn.execute(
                "SELECT id FROM services WHERE name = ?",
                (self.service,)
            ).fetchone()

            service_id = service_row["id"] if service_row else None

            conn.execute(
                """
                INSERT INTO provider_reviews (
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
                    provider["id"],
                    service_id,
                    self.review_data["quality_rating"],
                    self.review_data["reliability_rating"],
                    self.review_data["communication_rating"],
                    self.review_data.get("comment")
                )
            )

            conn.commit()

        finally:
            conn.close()

        average = (
            self.review_data["quality_rating"]
            + self.review_data["reliability_rating"]
            + self.review_data["communication_rating"]
        ) / 3

        self.review_step = None

        return (
            "Murakoze cyane kuduha igitekerezo cyanyu. "
            f"Amanota mwahaye {provider['name']} yabitswe neza. "
            f"Impuzandengo y'amanota ni {average:.1f}/5. "
            "Aya manota azabanza kugenzurwa mbere yo gukoreshwa "
            "mu gutanga amanota yizewe kuri provider.\n\n"
            + self._prompt_followup()
        )