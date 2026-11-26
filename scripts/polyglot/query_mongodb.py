
from pymongo import MongoClient
import json

# Connexion a MongoDB
client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=5000)

try:
    client.admin.command("ping")
    print("Connexion MongoDB reussie !")

    # Selection de la base et de la collection
    db = client["multimodel_db"]
    collection = db["etudiants"]

    # Parametre de la requete Q1
    etudiant_id = "E000001"

    # Execution de Q1
    resultat = collection.find_one(
        {"id": etudiant_id},
        {"_id": 0}
    )

    print("\n========== RESULTAT Q1 ==========")

    if resultat:
        print(json.dumps(resultat, ensure_ascii=False, indent=4))
        print("\nQ1 : ETUDIANT TROUVE")
    else:
        print("Etudiant introuvable.")
        print("\nQ1 : AUCUN RESULTAT")

finally:
    client.close()
