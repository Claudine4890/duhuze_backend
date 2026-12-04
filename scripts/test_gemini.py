
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: Gemini API key not found.")
    raise SystemExit

print("Testing Gemini API...")

try:
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=60000)
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Reply with exactly: Muraho, ndi Duhuze."
    )

    print("SUCCESS!")
    print(response.text)

except Exception as error:
    print("FAILED:")
    print(type(error).__name__)
    print(error)
