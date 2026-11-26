from neo4j import GraphDatabase
import json

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "projet2026"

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