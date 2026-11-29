
from app.ai.gemini_engine import understand_farmer_message

conversation_history = """
Duhuze: Ni iyihe serivisi y'ubuhinzi mukeneye?
Umuhinzi: Ndashaka kubona amazi yo kuhira umurima wanjye.
"""

farmer_message = "Umurima wanjye uri i Kabarore."

result = understand_farmer_message(
    conversation_history,
    farmer_message
)

print("GEMINI UNDERSTANDING:")
print(result)
