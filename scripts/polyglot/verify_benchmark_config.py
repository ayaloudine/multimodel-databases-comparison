
import json
from pathlib import Path

CONFIG_FILE = Path("docs/parametres_benchmark.json")

def main():
    if not CONFIG_FILE.exists():
        print("ERREUR : fichier de configuration introuvable.")
        return

    with CONFIG_FILE.open("r", encoding="utf-8") as file:
        config = json.load(file)

    required_queries = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]

    parameters = config.get("parametres", {})

    errors = []

    for query in required_queries:
        if query not in parameters:
            errors.append(f"{query} absent")
        elif not any(
            key.endswith("_id") or key == "token"
            for key in parameters[query]
        ):
            errors.append(f"Parametre manquant pour {query}")

    if errors:
        print("CONFIGURATION NON CONFORME")
        for error in errors:
            print("-", error)
    else:
        print("Fichier JSON : VALIDE")
        print("Requetes Q1 a Q6 : PRESENTES")
        print("Parametres : PRESENTS")
        print("CONFIGURATION BENCHMARK : CONFORME")

if __name__ == "__main__":
    main()
