
"""
verify.py
Compare les resultats JSON des architectures A et B.
"""

import json
import sys
from pathlib import Path


RACINE = Path(__file__).resolve().parents[2]
FICHIER_A = RACINE / "results" / "resultats_A.json"
FICHIER_B = RACINE / "results" / "resultats_B.json"

REQUETES = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]


def charger_json(chemin):
    if not chemin.exists():
        raise FileNotFoundError(f"Fichier introuvable : {chemin}")

    with chemin.open("r", encoding="utf-8") as fichier:
        return json.load(fichier)


def comparer():
    print("=" * 60)
    print("VERIFICATION DES RESULTATS : ARCHITECTURE A / B")
    print("=" * 60)

    try:
        donnees_a = charger_json(FICHIER_A)
        donnees_b = charger_json(FICHIER_B)
    except (FileNotFoundError, json.JSONDecodeError) as erreur:
        print(f"ERREUR : {erreur}")
        return False

    succes = 0
    echecs = 0

    for requete in REQUETES:
        print(f"\n--- {requete} ---")

        if requete not in donnees_a or requete not in donnees_b:
            print("FAIL : requete absente dans un fichier")
            echecs += 1
            continue

        resultat_a = donnees_a[requete]
        resultat_b = donnees_b[requete]

        identiques = resultat_a == resultat_b

        if identiques:
            nombre_a = resultat_a.get("nombre")
            nombre_b = resultat_b.get("nombre")

            print(f"PASS : resultats identiques ({nombre_a} / {nombre_b})")
            succes += 1
        else:
            print("FAIL : resultats differents")

            if resultat_a.get("parametre") != resultat_b.get("parametre"):
                print("- Parametres differents")

            if resultat_a.get("nombre") != resultat_b.get("nombre"):
                print("- Nombre de resultats different")

            if resultat_a.get("resultat") != resultat_b.get("resultat"):
                print("- Contenu ou ordre des resultats different")

            echecs += 1

    cles_a = set(donnees_a.keys())
    cles_b = set(donnees_b.keys())

    if cles_a != set(REQUETES):
        print("\nATTENTION : le fichier A ne contient pas exactement Q1 a Q6")

    if cles_b != set(REQUETES):
        print("\nATTENTION : le fichier B ne contient pas exactement Q1 a Q6")

    print("\n" + "=" * 60)
    print(f"REQUETES REUSSIES : {succes}/6")
    print(f"REQUETES EN ECHEC : {echecs}/6")

    if succes == 6 and echecs == 0 and cles_a == set(REQUETES) and cles_b == set(REQUETES):
        print("VERIFICATION GLOBALE : PASS")
        print("Les deux architectures sont fonctionnellement equivalentes.")
        return True

    print("VERIFICATION GLOBALE : FAIL")
    return False


if __name__ == "__main__":
    sys.exit(0 if comparer() else 1)
