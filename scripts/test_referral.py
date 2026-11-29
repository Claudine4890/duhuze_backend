from app.ai.conversation import ConversationManager

duhuze = ConversationManager()

duhuze.service = "Irrigation Services"
duhuze.answers = {
    "sector": "Kabarore"
}

response = duhuze._find_providers()

print("\nDUHUZE RESPONSE:")
print(response)

print("\nWAITING FOR REFERRAL CONSENT:")
print(duhuze.waiting_for_referral_consent)
print("\nFARMER SAYS YES:")
print(duhuze.process_message("Yego")) 