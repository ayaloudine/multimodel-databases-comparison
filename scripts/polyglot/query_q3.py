from neo4j import GraphDatabase
import json

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "projet2026"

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