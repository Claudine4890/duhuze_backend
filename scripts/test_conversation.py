
from app.ai.conversation import ConversationManager

duhuze = ConversationManager()

print("Duhuze:", duhuze.start())

while True:
    farmer_message = input("Farmer: ")

    if farmer_message.lower() == "exit":
        break

    response = duhuze.process_message(farmer_message)

    print("Duhuze:", response)
