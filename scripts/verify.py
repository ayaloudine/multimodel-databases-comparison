
import json
from pathlib import Path

# Chemin du projet
BASE_DIR = Path(__file__).resolve().parent.parent

# Chargement des resultats
with open(BASE_DIR / "results" / "resultats_A.json",
          encoding="utf-8") as f:
    A = json.load(f)

with open(BASE_DIR / "results" / "resultats_B.json",
          encoding="utf-8") as f:
    B = json.load(f)

def identiques(a, b):
    return (
        json.dumps(a, sort_keys=True, ensure_ascii=False)
        == json.dumps(b, sort_keys=True, ensure_ascii=False)
    )

total = 0

print("=== Verification A vs B ===")

for i in range(1, 7):
    q = f"Q{i}"

    if q not in A or q not in B:
        print(f"{q} : FAIL - Requete manquante")
        continue

    parametres = identiques(A[q]["parametre"], B[q]["parametre"])
    nombre = identiques(A[q]["nombre"], B[q]["nombre"])
    resultats = identiques(A[q]["resultat"], B[q]["resultat"])

    if parametres and nombre and resultats:
        print(f"{q} : PASS - {A[q]['nombre']} resultat(s)")
        total += 1
    else:
        print(f"{q} : FAIL")
        print(f"  Parametres identiques : {parametres}")
        print(f"  Nombre identique : {nombre}")
        print(f"  Resultats identiques : {resultats}")

print("----------------------------")
print(f"Verification finale : {total}/6")

if total == 6:
    print("Equivalence fonctionnelle validee pour les parametres testes.")
else:
    print("Des differences ont ete detectees.")

raise SystemExit(0 if total == 6 else 1)
