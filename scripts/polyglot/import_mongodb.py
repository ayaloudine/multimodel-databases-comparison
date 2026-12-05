
import json
from pathlib import Path
from pymongo import MongoClient, ASCENDING

DATA_DIR = Path("data")
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "multimodel_db"

COLLECTIONS = {
    "formations": "formations.jsonl",
    "professeurs": "professeurs.jsonl",
    "etudiants": "etudiants.jsonl",
    "inscriptions": "inscriptions.jsonl",
    "enseigne": "enseigne.jsonl",
    "sessions": "sessions.jsonl",
}

# Identifiants uniques de chaque collection
KEY_FIELDS = {
    "formations": ["id"],
    "professeurs": ["id"],
    "etudiants": ["id"],
    "inscriptions": ["etudiant_id", "formation_id"],
    "enseigne": ["professeur_id", "formation_id"],
    "sessions": ["token"],
}


def read_jsonl(file_path):
    documents = []

    with file_path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                documents.append(json.loads(line))

    return documents


def main():
    client = MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=5000
    )

    try:
        client.admin.command("ping")
        print("Connexion MongoDB reussie !")

        db = client[DB_NAME]
        total = 0

        for collection_name, filename in COLLECTIONS.items():
            documents = read_jsonl(DATA_DIR / filename)
            collection = db[collection_name]

            fields = KEY_FIELDS[collection_name]

            # Index unique simple ou compose
            index_fields = [(field, ASCENDING) for field in fields]
            collection.create_index(index_fields, unique=True)

            # Importation sans doublons
            for document in documents:
                key = {field: document[field] for field in fields}

                collection.replace_one(
                    key,
                    document,
                    upsert=True
                )

            count = collection.count_documents({})
            total += count

            print(
                f"{collection_name}: "
                f"{count} documents importes"
            )

        print("--------------------------------")
        print(f"Total MongoDB : {total} documents")
        print("Importation terminee avec succes !")

    finally:
        client.close()


if __name__ == "__main__":
    main()
