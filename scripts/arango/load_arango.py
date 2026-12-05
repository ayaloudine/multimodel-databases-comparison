
import json
import os
from pathlib import Path

from arango import ArangoClient
from dotenv import load_dotenv


# ==========================================
# 1. CHEMINS ET CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"

load_dotenv(BASE_DIR / ".env")

ARANGO_ROOT_PASSWORD = os.getenv("ARANGO_ROOT_PASSWORD")

if not ARANGO_ROOT_PASSWORD:
    raise RuntimeError(
        "ARANGO_ROOT_PASSWORD est absente du fichier .env"
    )


# ==========================================
# 2. CONNEXION A ARANGODB
# ==========================================

client = ArangoClient(hosts="http://localhost:8529")

db = client.db(
    "univ",
    username="root",
    password=ARANGO_ROOT_PASSWORD
)


# ==========================================
# 3. LECTURE DES FICHIERS JSONL
# ==========================================

def read_jsonl(filename):
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


# ==========================================
# 4. VERIFICATION DU MANIFESTE
# ==========================================

def verify_manifest(data_to_load):

    manifest_path = DATA_DIR / "manifest.json"

    if not manifest_path.exists():
        raise FileNotFoundError(
            "manifest.json introuvable"
        )

    with manifest_path.open("r", encoding="utf-8") as file:
        manifest = json.load(file)

    expected = manifest["lignes"]

    files = {
        "etudiants.jsonl": "etudiants",
        "professeurs.jsonl": "professeurs",
        "formations.jsonl": "formations",
        "sessions.jsonl": "sessions",
        "inscriptions.jsonl": "inscrit_a",
        "enseigne.jsonl": "enseigne"
    }

    for filename, collection in files.items():

        actual = len(data_to_load[collection])
        expected_count = expected[filename]

        if actual != expected_count:
            raise ValueError(
                f"{filename} : {actual} lignes au lieu de "
                f"{expected_count}"
            )

    print("Manifest vérifié : OK")


# ==========================================
# 5. PREPARATION DES DOCUMENTS
# ==========================================

def prepare_documents(filename, key_field):

    records = read_jsonl(filename)

    documents = []
    keys = set()

    for record in records:

        key = record[key_field]

        if not isinstance(key, str) or not key:
            raise ValueError(
                f"Identifiant invalide dans {filename}"
            )

        if key in keys:
            raise ValueError(
                f"Identifiant en double : {key}"
            )

        keys.add(key)

        document = dict(record)
        document["_key"] = key

        documents.append(document)

    return documents, keys


# ==========================================
# 6. PREPARATION DES RELATIONS (EDGES)
# ==========================================

def prepare_edges(
    filename,
    from_field,
    from_collection,
    from_keys,
    to_field,
    to_collection,
    to_keys,
    extra_fields=None
):

    records = read_jsonl(filename)

    edges = []

    for record in records:

        from_id = record[from_field]
        to_id = record[to_field]

        if from_id not in from_keys:
            raise ValueError(
                f"Référence inconnue : {from_id} dans {filename}"
            )

        if to_id not in to_keys:
            raise ValueError(
                f"Référence inconnue : {to_id} dans {filename}"
            )

        edge = {
            "_from": f"{from_collection}/{from_id}",
            "_to": f"{to_collection}/{to_id}"
        }

        for field in (extra_fields or []):
            edge[field] = record[field]

        edges.append(edge)

    return edges


# ==========================================
# 7. FONCTION PRINCIPALE
# ==========================================

def main():

    # --------------------------------------
    # 7.1 Preparation des documents
    # --------------------------------------

    etudiants, etudiant_keys = prepare_documents(
        "etudiants.jsonl", "id"
    )

    professeurs, professeur_keys = prepare_documents(
        "professeurs.jsonl", "id"
    )

    formations, formation_keys = prepare_documents(
        "formations.jsonl", "id"
    )

    sessions, session_keys = prepare_documents(
        "sessions.jsonl", "token"
    )

    # --------------------------------------
    # 7.2 Preparation des relations
    # --------------------------------------

    inscrit_a = prepare_edges(
        "inscriptions.jsonl",
        "etudiant_id",
        "etudiants",
        etudiant_keys,
        "formation_id",
        "formations",
        formation_keys,
        ["date_inscription", "statut"]
    )

    enseigne = prepare_edges(
        "enseigne.jsonl",
        "professeur_id",
        "professeurs",
        professeur_keys,
        "formation_id",
        "formations",
        formation_keys
    )

    # --------------------------------------
    # 7.3 Verification des collections
    # --------------------------------------

    collections = {
        "etudiants": 2,
        "professeurs": 2,
        "formations": 2,
        "sessions": 2,
        "inscrit_a": 3,
        "enseigne": 3
    }

    for name, expected_type in collections.items():

        if not db.has_collection(name):
            raise RuntimeError(
                f"La collection {name} est absente de la base univ."
            )

        collection = db.collection(name)

        actual_type = collection.properties()["type"]

        if actual_type != expected_type:
            raise RuntimeError(
                f"Type incorrect pour {name}. "
                f"Attendu : {expected_type}, trouvé : {actual_type}"
            )

    # --------------------------------------
    # 7.4 Preparation des donnees
    # --------------------------------------

    data_to_load = {
        "etudiants": etudiants,
        "professeurs": professeurs,
        "formations": formations,
        "sessions": sessions,
        "inscrit_a": inscrit_a,
        "enseigne": enseigne
    }

    # Verification du manifeste
    verify_manifest(data_to_load)

    print("\nPréparation terminée :")

    for name, documents in data_to_load.items():
        print(f"{name} : {len(documents)} éléments")

    # --------------------------------------
    # 7.5 Verification de securite
    # --------------------------------------

    print("\nVérification de l'état des collections...")

    for name in collections:

        count = db.collection(name).count()

        if count != 0:
            raise RuntimeError(
                f"Importation annulée : {name} contient "
                f"déjà {count} éléments. "
                "Aucune donnée n'a été supprimée."
            )

    print("Toutes les collections sont vides.")

    # --------------------------------------
    # 7.6 Importation
    # --------------------------------------

    print("\nDébut de l'importation...")

    for name, documents in data_to_load.items():

        if documents:
            db.collection(name).insert_many(documents)

        print(f"{name} : importation terminée")

    # --------------------------------------
    # 7.7 Verification finale
    # --------------------------------------

    print("\nVérification des nombres d'éléments :")

    total = 0

    for name, documents in data_to_load.items():

        actual_count = db.collection(name).count()
        expected_count = len(documents)

        print(
            f"{name} : {actual_count} / {expected_count}"
        )

        if actual_count != expected_count:
            raise RuntimeError(
                f"Erreur de comptage dans {name}"
            )

        total += actual_count

    print(f"\nTOTAL : {total} documents")

    if total != 5136:
        raise RuntimeError(
            f"Total incorrect : {total} au lieu de 5136"
        )

    print("\nImportation et vérification réussies !")


# ==========================================
# 8. EXECUTION
# ==========================================

if __name__ == "__main__":
    main()
