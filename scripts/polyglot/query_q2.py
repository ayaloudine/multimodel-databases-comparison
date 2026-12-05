
from pymongo import MongoClient
from neo4j import GraphDatabase
import json

# Parametres de connexion
MONGO_URI = "mongodb://localhost:27017/"
NEO4J_URI = "bolt://localhost:7687"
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


NEO4J_USER = _neo4j_user
NEO4J_PASSWORD = _neo4j_password

ETUDIANT_ID = "E000001"


def recuperer_profil_mongodb():
    client = MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=5000
    )

    try:
        client.admin.command("ping")

        db = client["multimodel_db"]
        collection = db["etudiants"]

        profil = collection.find_one(
            {"id": ETUDIANT_ID},
            {"_id": 0}
        )

        return profil

    finally:
        client.close()


def recuperer_formations_neo4j():
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )

    try:
        driver.verify_connectivity()

        query = """
        MATCH (e:Etudiant {id: $etudiant_id})
              -[r:SUIT]->
              (f:Formation)
        RETURN f.id AS formation_id,
               f.nom AS nom,
               f.niveau AS niveau,
               f.duree_semestres AS duree_semestres,
               r.statut AS statut,
               r.date_inscription AS date_inscription
        ORDER BY f.id
        """

        with driver.session() as session:
            result = session.run(
                query,
                etudiant_id=ETUDIANT_ID
            )

            return [record.data() for record in result]

    finally:
        driver.close()


def main():
    print("========== EXECUTION Q2 ==========")

    # 1. Recuperation du profil
    profil = recuperer_profil_mongodb()

    if profil is None:
        print("Etudiant introuvable dans MongoDB.")
        return

    print("Profil MongoDB : OK")

    # 2. Recuperation des formations
    formations = recuperer_formations_neo4j()

    print("Formations Neo4j : OK")

    # 3. Assemblage Python
    resultat_final = {
        "etudiant": profil,
        "formations": formations
    }

    print("\n========== RESULTAT FINAL Q2 ==========")

    print(json.dumps(
        resultat_final,
        ensure_ascii=False,
        indent=4
    ))

    print("\nNombre de formations :", len(formations))
    print("Q2 : EXECUTION REUSSIE")


if __name__ == "__main__":
    main()
