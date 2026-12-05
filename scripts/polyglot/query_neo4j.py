
from neo4j import GraphDatabase
import json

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

def main():
    etudiant_id = "E000001"

    driver = GraphDatabase.driver(
        URI,
        auth=(USER, PASSWORD)
    )

    try:
        driver.verify_connectivity()
        print("Connexion Neo4j reussie !")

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
                etudiant_id=etudiant_id
            )

            formations = [
                record.data()
                for record in result
            ]

        print("\n========== FORMATIONS Q2 ==========")
        print(json.dumps(
            formations,
            ensure_ascii=False,
            indent=4
        ))

        print(f"\nNombre de formations : {len(formations)}")

    finally:
        driver.close()

if __name__ == "__main__":
    main()
