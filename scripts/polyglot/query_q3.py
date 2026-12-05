from neo4j import GraphDatabase
import json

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

FORMATION_ID = "F001"


def rechercher_etudiants():
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )

    try:
        driver.verify_connectivity()

        query = """
        MATCH (e:Etudiant)-[r:SUIT]->(f:Formation {id: $formation_id})
        RETURN
            e.id AS etudiant_id,
            e.nom AS nom,
            e.prenom AS prenom,
            r.statut AS statut,
            r.date_inscription AS date_inscription
        ORDER BY e.id
        """

        with driver.session() as session:
            result = session.run(
                query,
                formation_id=FORMATION_ID
            )
            return [record.data() for record in result]

    finally:
        driver.close()


def main():
    print("========== EXECUTION Q3 ==========")

    etudiants = rechercher_etudiants()

    print("Formation recherchee :", FORMATION_ID)
    print("Nombre d'etudiants :", len(etudiants))

    print("\n========== APERCU DES RESULTATS ==========")

    for etudiant in etudiants[:10]:
        print(json.dumps(etudiant, ensure_ascii=False))

    print("\nQ3 : EXECUTION REUSSIE")


if __name__ == "__main__":
    main()