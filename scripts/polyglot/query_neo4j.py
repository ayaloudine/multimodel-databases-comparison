
from neo4j import GraphDatabase
import json

URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "projet2026"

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
