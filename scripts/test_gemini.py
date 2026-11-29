
import os
from dotenv import load_dotenv
from google import genai

# 1. Load environment variables from .env
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

# 2. Check whether the API key exists
if not api_key:
    print("ERROR: Gemini API key not found. Check your .env file.")

else:
    try:
        # 3. Connect to Gemini
        client = genai.Client(api_key=api_key)

        # 4. Send a test message
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents="Subiza mu Kinyarwanda uti: Muraho, ndi Duhuze. Nishimiye kuganira n'abahinzi."
        )

        # 5. Display Gemini's response
        print("\nGemini response:")
        print(response.text)

    except Exception as error:
        print("\nGemini connection failed:")
        print(error)
