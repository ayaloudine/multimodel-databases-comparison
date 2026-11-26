from neo4j import GraphDatabase

URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "projet2026"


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