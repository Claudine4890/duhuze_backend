
import os
import time
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


# ==========================================
# 1. LOAD API KEY
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE)

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found. Check your project .env file."
    )


# ==========================================
# 2. CONNECT TO GEMINI
# ==========================================

MODEL_NAME = "gemini-3.5-flash-lite"

client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(
        timeout=30000,
        retry_options=types.HttpRetryOptions(
            attempts=1
        )
    )
)


# ==========================================
# 3. UNDERSTAND FARMER MESSAGE
# ==========================================

def understand_farmer_message(
    conversation_history,
    farmer_message
):
    """
    Understand the farmer's intention and extract
    agricultural information in structured JSON.
    """

    prompt = f"""
You are the understanding engine of Duhuze,
an AI-powered agricultural services connection platform in Rwanda.

Your task is to understand the farmer's latest message
using the conversation history.

Return ONLY valid JSON.
Do not include Markdown or explanations.

Use this exact structure:

{{
    "service": null,
    "crop": null,
    "sector": null,
    "intent": "unknown",
    "confidence": 0.0
}}

RULES:

1. Understand Kinyarwanda and English.
2. Recognize the meaning, not only individual keywords.
3. Use conversation history to understand short answers.
4. Do not invent information the farmer did not provide.
5. Use only these service categories:

- Land Preparation
- Seeds and Fertilizers
- Irrigation Services
- Pest and Disease Control
- Harvesting Services
- Post-Harvest Services
- Transportation and Market Services

6. Use these intent categories where appropriate:

- request_service
- answer_question
- ask_question
- choose_provider
- request_another_provider
- give_thanks
- refuse
- end_conversation
- provide_feedback
- unknown

7. If the farmer mentions a crop, return its English name
   where possible, for example Maize, Beans, Rice or Cassava.
8. If a field is not known, return null.
9. Confidence must be a number between 0 and 1.
10. Do not treat a thank-you message as proof that
    the farmer has received the service.

CONVERSATION HISTORY:
{conversation_history}

LATEST FARMER MESSAGE:
{farmer_message}

JSON:
"""

    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    max_output_tokens=250,
                    response_mime_type="application/json"
                )
            )

            if not response.text:
                return None

            result = json.loads(response.text)

            if not isinstance(result, dict):
                return None

            return result

        except Exception as error:
            print(
                f"Gemini understanding attempt {attempt + 1} failed:",
                error
            )

            if attempt == 0:
                time.sleep(2)

    return None


# ==========================================
# 4. GENERATE NATURAL DUHUZE RESPONSE
# ==========================================

def generate_response(
    system_instruction,
    conversation_history,
    farmer_message
):
    """
    Generate a natural and polite response in Kinyarwanda.
    """

    prompt = f"""
{system_instruction}

RULES:

- Understand what the farmer really means.
- Consider the previous conversation.
- Answer the actual question asked.
- Speak naturally and politely in Kinyarwanda.
- Ask for clarification when necessary.
- Never invent providers, prices, phone numbers or ratings.
- Use only information supported by the available data.
- If information is unknown, say so honestly.
- Do not assume that saying thank you means the farmer
  has already received the service.
- Keep answers short and suitable for telephone conversations.

CONVERSATION HISTORY:
{conversation_history}

FARMER'S MESSAGE:
{farmer_message}

DUHUZE RESPONSE:
"""

    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=150
                )
            )

            if response.text:
                return response.text.strip()

            return None

        except Exception as error:
            print(
                f"Gemini response attempt {attempt + 1} failed:",
                error
            )

            if attempt == 0:
                time.sleep(2)

    return None
