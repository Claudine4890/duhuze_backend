
from app.ai.database_retrieval import search_database

questions = [
    "Ni gute nabona ifumbire ya Nkunganire?",
    "Ni ibihe biciro bya DAP muri 2027A?",
    "Ni bande batanga imbuto z'ibigori muri Kabarore?",
    "Ni ayahe makuru mufite kuri Smart Nkunganire?",
    "Ni nde wamfasha mu kuhira umurima muri Gatsibo?"
]

for question in questions:
    print("\n" + "=" * 70)
    print("UMUHINZI:", question)

    results = search_database(question)

    if not results:
        print("DUHUZE: Nta makuru abonetse muri database.")
        continue

    for item in results:
        print("\nUBWOKO:", item["type"])
        print("AMANOTA:", item["score"])
        print("AMAKURU:", item.get("data", item))
