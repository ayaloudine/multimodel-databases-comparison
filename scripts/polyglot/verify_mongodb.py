
import json
from pathlib import Path
from pymongo import MongoClient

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

KEY_FIELDS = {
    "formations": ["id"],
    "professeurs": ["id"],
    "etudiants": ["id"],
    "inscriptions": ["etudiant_id", "formation_id"],
    "enseigne": ["professeur_id", "formation_id"],
    "sessions": ["token"],
}


def read_jsonl(filename):
    with (DATA_DIR / filename).open(
        "r", encoding="utf-8"
    ) as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def make_key(document, fields):
    return tuple(document[field] for field in fields)


def verify_collection(db, collection_name, filename):
    source_documents = read_jsonl(filename)
    collection = db[collection_name]

    fields = KEY_FIELDS[collection_name]

    source_by_key = {
        make_key(document, fields): document
        for document in source_documents
    }

    database_documents = list(
        collection.find({}, {"_id": 0})
    )

    database_by_key = {
        make_key(document, fields): document
        for document in database_documents
    }

    source_keys = set(source_by_key)
    database_keys = set(database_by_key)

    missing = source_keys - database_keys
    extra = database_keys - source_keys

    incorrect = []

    for key in source_keys & database_keys:
        if source_by_key[key] != database_by_key[key]:
            incorrect.append(key)

    expected_count = len(source_documents)
    actual_count = len(database_documents)

    duplicates = expected_count - len(source_by_key)

    print(f"\nCollection : {collection_name}")
    print(f"Documents attendus : {expected_count}")
    print(f"Documents trouves : {actual_count}")
    print(f"Documents manquants : {len(missing)}")
    print(f"Documents supplementaires : {len(extra)}")
    print(f"Valeurs incorrectes : {len(incorrect)}")
    print(f"Doublons dans la source : {duplicates}")

    if (
        not missing
        and not extra
        and not incorrect
        and duplicates == 0
        and expected_count == actual_count
    ):
        print("Resultat : CONFORME")
        return True

    print("Resultat : NON CONFORME")
    return False


def verify_indexes(db):
    print("\n========== VERIFICATION DES INDEX ==========")

    all_ok = True

    for collection_name, fields in KEY_FIELDS.items():
        indexes = db[collection_name].index_information()

        expected_key = [(field, 1) for field in fields]

        found = any(
            index.get("key") == expected_key
            and index.get("unique") is True
            for index in indexes.values()
        )

        print(f"{collection_name} : ", end="")

        if found:
            print("index unique conforme")
        else:
            print("index unique manquant ou incorrect")
            all_ok = False

    return all_ok


def main():
    client = MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=5000
    )

    try:
        client.admin.command("ping")
        print("Connexion MongoDB reussie !")

        db = client[DB_NAME]

        all_ok = True

        print("\n========== VERIFICATION DES DONNEES ==========")

        for collection_name, filename in COLLECTIONS.items():
            result = verify_collection(
                db,
                collection_name,
                filename
            )

            if not result:
                all_ok = False

        if not verify_indexes(db):
            all_ok = False

        print("\n==============================================")

        if all_ok:
            print("VERIFICATION MONGODB : TOUT EST CONFORME")
        else:
            print("VERIFICATION MONGODB : DES ECARTS ONT ETE TROUVES")

    finally:
        client.close()


if __name__ == "__main__":
    main()
