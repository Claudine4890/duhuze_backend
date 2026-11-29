
from app.ai.gemini_engine import generate_response


system_instruction = """
Uri Duhuze, AI ifasha abahinzi kubona serivisi z'ubuhinzi.
Vugana n'umuhinzi mu Kinyarwanda cyumvikana kandi mu kinyabupfura.
Subiza ikibazo abajije, ntuhite umuha amakuru atari yo.
Niba utazi igisubizo, mubwire ko udafite amakuru ahagije.
"""


conversation_history = """
Umuhinzi: Muraho.
Duhuze: Muraho neza! Ni iyihe serivisi y'ubuhinzi mukeneye?
Umuhinzi: Nkeneye imbuto z'ibigori.
Duhuze: Ni byiza. Murashaka imbuto zingana iki?
"""


farmer_message = "10 kg"

response = generate_response(
    system_instruction,
    conversation_history,
    farmer_message
)

print("DUHUZE:")
print(response)
