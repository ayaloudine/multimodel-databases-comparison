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

with open("docs/parametres_benchmark.json", encoding="utf-8") as f:
    config = json.load(f)

PROFESSEUR_ID = config["parametres"]["Q4"]["professeur_id"]


def rechercher_formations():
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )

    try:
        driver.verify_connectivity()

        query = """
        MATCH (p:Professeur {id: $professeur_id})-[:ENSEIGNE]->(f:Formation)
        RETURN
            f.id AS formation_id,
            f.nom AS nom,
            f.niveau AS niveau,
            f.duree_semestres AS duree_semestres
        ORDER BY f.id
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
    print("========== EXECUTION Q4 ==========")

    formations = rechercher_formations()

    print("Professeur recherche :", PROFESSEUR_ID)
    print("Nombre de formations :", len(formations))

    print("\n========== RESULTATS ==========")

    for formation in formations:
        print(json.dumps(formation, ensure_ascii=False))

    print("\nQ4 : EXECUTION REUSSIE")


if __name__ == "__main__":
    main()