from neo4j import GraphDatabase
import json

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "projet2026"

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