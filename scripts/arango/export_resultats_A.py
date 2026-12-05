
"""
export_resultats_A.py : execute Q1..Q6 sur ArangoDB
et enregistre les resultats dans results/resultats_A.json.
"""

import json
import sys
from pathlib import Path

from queries_a import ClientA, charger_parametres, executer


BASE_DIR = Path(__file__).resolve().parents[2]
SORTIE = BASE_DIR / "results" / "resultats_A.json"

REQUETES = [f"Q{i}" for i in range(1, 7)]


def compter(nom, resultat):
    if resultat is None:
        return 0

    if nom == "Q2":
        return len(resultat["formations"])

    if isinstance(resultat, list):
        return len(resultat)

    return 1


def main():

    demandees = sys.argv[1:] or REQUETES

    inconnues = [q for q in demandees if q not in REQUETES]

    if inconnues:
        sys.exit(f"Requete(s) inconnue(s) : {inconnues}")

    params = charger_parametres()

    if SORTIE.exists():
        enregistres = json.loads(
            SORTIE.read_text(encoding="utf-8")
        )
    else:
        enregistres = {}

    client = ClientA()

    try:
        for nom in demandees:

            resultat = executer(client, nom, params)

            parametre = {
                k: v
                for k, v in params[nom].items()
                if k != "description"
            }

            enregistres[nom] = {
                "parametre": parametre,
                "nombre": compter(nom, resultat),
                "resultat": resultat
            }

            print(
                f"{nom} : {enregistres[nom]['nombre']} resultat(s)"
            )

    finally:
        client.fermer()

    SORTIE.parent.mkdir(parents=True, exist_ok=True)

    SORTIE.write_text(
        json.dumps(
            enregistres,
            ensure_ascii=False,
            indent=2,
            sort_keys=True
        ) + "\n",
        encoding="utf-8"
    )

    print(f"Enregistre dans {SORTIE}")


if __name__ == "__main__":
    main()
