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

# Le professeur est lu dans le fichier de parametres commun aux deux architectures
with open("docs/parametres_benchmark.json", encoding="utf-8") as f:
    PROFESSEUR_ID = json.load(f)["parametres"]["Q5"]["professeur_id"]


def rechercher_etudiants():
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )

    try:
        driver.verify_connectivity()

        query = """
        MATCH (p:Professeur {id: $professeur_id})
              -[:ENSEIGNE]->(f:Formation)
              <-[r:SUIT]-(e:Etudiant)
        RETURN DISTINCT
            e.id AS etudiant_id,
            e.nom AS nom,
            e.prenom AS prenom
        ORDER BY e.id
        """

        with driver.session() as session:
            result = session.run(
                query,
                professeur_id=PROFESSEUR_ID
            )
            return [record.data() for record in result]

    finally:
        driver.close()


def main():
    print("========== EXECUTION Q5 ==========")

    etudiants = rechercher_etudiants()

    print("Professeur recherche :", PROFESSEUR_ID)
    print("Nombre d'etudiants :", len(etudiants))

    print("\n========== APERCU DES RESULTATS ==========")

    for etudiant in etudiants[:10]:
        print(json.dumps(etudiant, ensure_ascii=False))

    print("\nQ5 : EXECUTION REUSSIE")


if __name__ == "__main__":
    main()