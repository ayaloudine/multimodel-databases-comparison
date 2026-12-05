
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

BATCH_SIZE = 200

FILES = {
    "etudiants": "etudiants.jsonl",
    "professeurs": "professeurs.jsonl",
    "formations": "formations.jsonl",
    "inscriptions": "inscriptions.jsonl",
    "enseigne": "enseigne.jsonl",
}


def read_jsonl(filename):
    with (DATA_DIR / filename).open(
        "r", encoding="utf-8"
    ) as file:
        for line in file:
            if line.strip():
                yield json.loads(line)


def create_constraints(session):
    queries = [
        """
        CREATE CONSTRAINT etudiant_id_unique IF NOT EXISTS
        FOR (n:Etudiant)
        REQUIRE n.id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT professeur_id_unique IF NOT EXISTS
        FOR (n:Professeur)
        REQUIRE n.id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT formation_id_unique IF NOT EXISTS
        FOR (n:Formation)
        REQUIRE n.id IS UNIQUE
        """,
    ]

    for query in queries:
        session.run(query).consume()

    print("Contraintes d'unicite creees !")


def import_nodes(session, label, filename):
    query = f"""
    UNWIND $rows AS row
    MERGE (n:{label} {{id: row.id}})
    SET n += row
    """

    batch = []
    total = 0

    for document in read_jsonl(filename):
        batch.append(document)

        if len(batch) >= BATCH_SIZE:
            session.run(query, rows=batch).consume()
            total += len(batch)
            batch.clear()

    if batch:
        session.run(query, rows=batch).consume()
        total += len(batch)

    print(f"{label}: {total} noeuds importes")


def import_relationships(session, filename, relationship_type):
    if relationship_type == "SUIT":
        query = """
        UNWIND $rows AS row
        MATCH (e:Etudiant {id: row.etudiant_id})
        MATCH (f:Formation {id: row.formation_id})
        MERGE (e)-[r:SUIT]->(f)
        SET r.date_inscription = row.date_inscription,
            r.statut = row.statut
        """
    else:
        query = """
        UNWIND $rows AS row
        MATCH (p:Professeur {id: row.professeur_id})
        MATCH (f:Formation {id: row.formation_id})
        MERGE (p)-[:ENSEIGNE]->(f)
        """

    batch = []
    total = 0

    for document in read_jsonl(filename):
        batch.append(document)

        if len(batch) >= BATCH_SIZE:
            session.run(query, rows=batch).consume()
            total += len(batch)
            batch.clear()

    if batch:
        session.run(query, rows=batch).consume()
        total += len(batch)

    print(f"{relationship_type}: {total} relations traitees")


def main():
    driver = GraphDatabase.driver(
        URI,
        auth=(USER, PASSWORD)
    )

    try:
        driver.verify_connectivity()
        print("Connexion Neo4j reussie !")

        with driver.session() as session:
            create_constraints(session)

            import_nodes(
                session, "Etudiant", FILES["etudiants"]
            )
            import_nodes(
                session, "Professeur", FILES["professeurs"]
            )
            import_nodes(
                session, "Formation", FILES["formations"]
            )

            import_relationships(
                session, FILES["inscriptions"], "SUIT"
            )
            import_relationships(
                session, FILES["enseigne"], "ENSEIGNE"
            )

        print("Importation Neo4j terminee !")

    finally:
        driver.close()


if __name__ == "__main__":
    main()
