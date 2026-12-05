
import json
from pathlib import Path
from neo4j import GraphDatabase

DATA_DIR = Path("data")
URI = "bolt://localhost:7687"
import os as _config_os
from pathlib import Path as _ConfigPath
from dotenv import load_dotenv as _load_config

_load_config(
    _ConfigPath(__file__).resolve().parents[2] / ".env"
)

_neo4j_auth = _config_os.getenv("NEO4J_AUTH", "")

if "/" not in _neo4j_auth:
    raise RuntimeError("NEO4J_AUTH invalide ou absent")

_neo4j_user, _neo4j_password = _neo4j_auth.split("/", 1)

if not _neo4j_user or not _neo4j_password:
    raise RuntimeError("Identifiants Neo4j incomplets")


USER = _neo4j_user
PASSWORD = _neo4j_password

NODE_FILES = {
    "Etudiant": "etudiants.jsonl",
    "Professeur": "professeurs.jsonl",
    "Formation": "formations.jsonl",
}

def read_jsonl(filename):
    with (DATA_DIR / filename).open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]

def verify_nodes(session, label, filename):
    source = read_jsonl(filename)

    result = session.run(
        f"MATCH (n:{label}) RETURN properties(n) AS props"
    )
    database = [record["props"] for record in result]

    source_by_id = {doc["id"]: doc for doc in source}
    database_by_id = {doc["id"]: doc for doc in database}

    missing = set(source_by_id) - set(database_by_id)
    extra = set(database_by_id) - set(source_by_id)

    incorrect = [
        key for key in set(source_by_id) & set(database_by_id)
        if source_by_id[key] != database_by_id[key]
    ]

    duplicates = len(database) - len(database_by_id)

    ok = (
        not missing and not extra and not incorrect
        and duplicates == 0 and len(source) == len(database)
    )

    print(f"\nNoeuds : {label}")
    print(f"Attendus : {len(source)}")
    print(f"Trouves : {len(database)}")
    print(f"Manquants : {len(missing)}")
    print(f"Supplementaires : {len(extra)}")
    print(f"Valeurs incorrectes : {len(incorrect)}")
    print(f"Doublons : {duplicates}")
    print("Resultat :", "CONFORME" if ok else "NON CONFORME")

    return ok

def verify_suit(session):
    source = read_jsonl("inscriptions.jsonl")

    result = session.run("""
        MATCH (e:Etudiant)-[r:SUIT]->(f:Formation)
        RETURN e.id AS etudiant_id,
               f.id AS formation_id,
               r.date_inscription AS date_inscription,
               r.statut AS statut
    """)

    database = [
        {
            "etudiant_id": record["etudiant_id"],
            "formation_id": record["formation_id"],
            "date_inscription": record["date_inscription"],
            "statut": record["statut"],
        }
        for record in result
    ]

    def key(doc):
        return (doc["etudiant_id"], doc["formation_id"])

    source_by_key = {key(doc): doc for doc in source}
    database_by_key = {key(doc): doc for doc in database}

    missing = set(source_by_key) - set(database_by_key)
    extra = set(database_by_key) - set(source_by_key)

    incorrect = [
        k for k in set(source_by_key) & set(database_by_key)
        if source_by_key[k] != database_by_key[k]
    ]

    duplicates = len(database) - len(database_by_key)

    ok = (
        not missing and not extra and not incorrect
        and duplicates == 0 and len(source) == len(database)
    )

    print("\nRelations : SUIT")
    print(f"Attendus : {len(source)}")
    print(f"Trouves : {len(database)}")
    print(f"Manquants : {len(missing)}")
    print(f"Supplementaires : {len(extra)}")
    print(f"Valeurs incorrectes : {len(incorrect)}")
    print(f"Doublons : {duplicates}")
    print("Resultat :", "CONFORME" if ok else "NON CONFORME")

    return ok

def verify_enseigne(session):
    source = read_jsonl("enseigne.jsonl")

    result = session.run("""
        MATCH (p:Professeur)-[r:ENSEIGNE]->(f:Formation)
        RETURN p.id AS professeur_id,
               f.id AS formation_id
    """)

    database = [
        {
            "professeur_id": record["professeur_id"],
            "formation_id": record["formation_id"],
        }
        for record in result
    ]

    def key(doc):
        return (doc["professeur_id"], doc["formation_id"])

    source_by_key = {key(doc): doc for doc in source}
    database_by_key = {key(doc): doc for doc in database}

    missing = set(source_by_key) - set(database_by_key)
    extra = set(database_by_key) - set(source_by_key)
    duplicates = len(database) - len(database_by_key)

    ok = (
        not missing and not extra
        and duplicates == 0 and len(source) == len(database)
    )

    print("\nRelations : ENSEIGNE")
    print("Direction attendue : Professeur -> Formation")
    print(f"Attendus : {len(source)}")
    print(f"Trouves : {len(database)}")
    print(f"Manquants : {len(missing)}")
    print(f"Supplementaires : {len(extra)}")
    print(f"Doublons : {duplicates}")
    print("Resultat :", "CONFORME" if ok else "NON CONFORME")

    return ok

def main():
    driver = GraphDatabase.driver(
        URI, auth=(USER, PASSWORD)
    )

    try:
        driver.verify_connectivity()
        print("Connexion Neo4j reussie !")

        with driver.session() as session:
            all_ok = True

            print("\n========== VERIFICATION DES NOEUDS ==========")

            for label, filename in NODE_FILES.items():
                if not verify_nodes(session, label, filename):
                    all_ok = False

            print("\n========== VERIFICATION DES RELATIONS ==========")

            if not verify_suit(session):
                all_ok = False

            if not verify_enseigne(session):
                all_ok = False

            print("\n==============================================")
            if all_ok:
                print("VERIFICATION NEO4J : TOUT EST CONFORME")
            else:
                print("VERIFICATION NEO4J : DES ECARTS ONT ETE TROUVES")

    finally:
        driver.close()

if __name__ == "__main__":
    main()
