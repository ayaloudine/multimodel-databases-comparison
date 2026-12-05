from neo4j import GraphDatabase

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
    driver = GraphDatabase.driver(
        URI,
        auth=(USER, PASSWORD)
    )

    try:
        driver.verify_connectivity()
        print("Connexion Neo4j reussie !")

        with driver.session() as session:
            result = session.run(
                "RETURN 1 AS test"
            )
            record = result.single()

            print("Test de requete :", record["test"])

    except Exception as e:
        print("Erreur de connexion :", e)

    finally:
        driver.close()


if __name__ == "__main__":
    main()