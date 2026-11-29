
from app.ai.understanding import understand_request

test_messages = [
    "Nkeneye imbuto z'ibigori",
    "Nkeneye serivisi yo kuhira umurima",
    "Nkeneye umuntu untegurira umurima",
    "Ibihingwa byanjye birwaye, nkeneye imiti",
    "Nkeneye abakozi bansarurira ibigori",
    "Nkeneye aho nakumishiriza umusaruro",
    "Nkeneye imodoka intwarira umusaruro ku isoko"
]

for message in test_messages:
    result = understand_request(message)

    print("Farmer:", message)
    print("Duhuze detected:", result["service"])
    print("-" * 50)
