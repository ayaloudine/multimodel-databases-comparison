
import json
from pathlib import Path
from arango import ArangoClient


# ==========================================
# 1. CHEMIN DES DONNEES
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"


# ==========================================
# 2. CONNEXION A ARANGODB
# ==========================================

client = ArangoClient(hosts="http://localhost:8529")

db = client.db(
    "univ",
    username="root",
    password="motdepasse"
)


# ==========================================
# 3. LECTURE DES FICHIERS JSONL
# ==========================================

def read_jsonl(filename):
    path = DATA_DIR / filename

    with path.open("r", encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


# ==========================================
# 4. PREPARATION DES DOCUMENTS
# ==========================================

def prepare_documents(filename, key_field):
    records = read_jsonl(filename)
    documents = []
    keys = set()

    for record in records:
        key = record[key_field]

        if not isinstance(key, str) or not key:
            raise ValueError(f"Identifiant invalide dans {filename}")

        if key in keys:
            raise ValueError(f"Identifiant en double : {key}")

        keys.add(key)

        document = dict(record)
        document["_key"] = key

        documents.append(document)

    return documents, keys


# ==========================================
# 5. PREPARATION DES RELATIONS (EDGES)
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
# 6. PREPARATION DE TOUTES LES DONNEES
# ==========================================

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


inscrit_a = prepare_edges(
    "inscriptions.jsonl",
    "etudiant_id", "etudiants", etudiant_keys,
    "formation_id", "formations", formation_keys,
    ["date_inscription", "statut"]
)

# Relation dans le même sens que la binôme :
# Professeur -> Formation

enseigne = prepare_edges(
    "enseigne.jsonl",
    "professeur_id", "professeurs", professeur_keys,
    "formation_id", "formations", formation_keys
)


# ==========================================
# 7. VERIFICATION DES COLLECTIONS
# ==========================================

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
        raise Exception(
            f"La collection {name} est absente de la base univ."
        )

    actual_type = db.collection(name).properties()["type"]

    if actual_type != expected_type:
        raise Exception(
            f"Type incorrect pour {name}. "
            f"Type attendu : {expected_type}, "
            f"type trouvé : {actual_type}."
        )


# ==========================================
# 8. CHARGEMENT DES DONNEES
# ==========================================

data_to_load = {
    "etudiants": etudiants,
    "professeurs": professeurs,
    "formations": formations,
    "sessions": sessions,
    "inscrit_a": inscrit_a,
    "enseigne": enseigne
}

print("\nPréparation terminée. Données vérifiées :")

for name, documents in data_to_load.items():
    print(f"{name} : {len(documents)} éléments")


# Vider les collections avant le nouvel import
for name in collections:
    db.collection(name).truncate()


# Insérer les données
for name, documents in data_to_load.items():

    if documents:
        db.collection(name).insert_many(documents)

    print(f"{name} : importation terminée")


# ==========================================
# 9. VERIFICATION FINALE
# ==========================================

print("\nNombre d'éléments dans ArangoDB :")

for name, documents in data_to_load.items():

    actual_count = db.collection(name).count()
    expected_count = len(documents)

    print(f"{name} : {actual_count}")

    if actual_count != expected_count:
        raise Exception(
            f"Erreur de comptage dans la collection {name}"
        )

print("\nImportation et vérification réussies !")
