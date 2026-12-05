"""
export_resultats_B.py : execute Q1..Q6 de l'architecture B et enregistre les
resultats dans results/resultats_B.json (format commun avec l'architecture A).

Usage (depuis D:\\projet-multimodele) :
    python scripts\\polyglot\\export_resultats_B.py Q1 Q2 Q3 Q4 Q5
    python scripts\\polyglot\\export_resultats_B.py Q6
    python scripts\\polyglot\\export_resultats_B.py            (toutes les requetes)

Seules les bases necessaires aux requetes demandees sont ouvertes, ce qui permet
de ne lancer que deux conteneurs a la fois. Les resultats deja enregistres pour
d'autres requetes sont conserves dans le fichier.
"""
import json
import sys
from pathlib import Path

from queries_b import ClientsB, charger_parametres, executer

SORTIE = Path("results/resultats_B.json")

BASES_PAR_REQUETE = {
    "Q1": {"mongo"},
    "Q2": {"mongo", "neo4j"},
    "Q3": {"neo4j"},
    "Q4": {"neo4j"},
    "Q5": {"neo4j"},
    "Q6": {"redis"},
}


def compter(nom, resultat):
    """Nombre de resultats : 0 si rien, nombre de formations pour Q2, taille d'une liste, sinon 1."""
    if resultat is None:
        return 0
    if nom == "Q2":
        return len(resultat["formations"])
    if isinstance(resultat, list):
        return len(resultat)
    return 1


def main():
    demandees = sys.argv[1:] or list(BASES_PAR_REQUETE)
    inconnues = [q for q in demandees if q not in BASES_PAR_REQUETE]
    if inconnues:
        sys.exit(f"Requete(s) inconnue(s) : {inconnues}. Choisir parmi Q1 a Q6.")

    params = charger_parametres()
    bases = set().union(*(BASES_PAR_REQUETE[q] for q in demandees))

    if SORTIE.exists():
        enregistres = json.loads(SORTIE.read_text(encoding="utf-8"))
    else:
        enregistres = {}

    clients = ClientsB(bases=tuple(sorted(bases)))
    try:
        for nom in demandees:
            resultat = executer(clients, nom, params)
            # on garde les valeurs des parametres, sans le texte de description
            parametre = {k: v for k, v in params[nom].items() if k != "description"}
            enregistres[nom] = {
                "parametre": parametre,
                "nombre": compter(nom, resultat),
                "resultat": resultat,
            }
            print(f"{nom} : {enregistres[nom]['nombre']} resultat(s)")
    finally:
        clients.fermer()

    SORTIE.parent.mkdir(exist_ok=True)
    SORTIE.write_text(
        json.dumps(enregistres, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Enregistre dans {SORTIE}")


if __name__ == "__main__":
    main()