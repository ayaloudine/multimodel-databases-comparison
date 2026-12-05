
import json
from datetime import datetime
from pathlib import Path

from scripts.arango.queries_a import (
    ClientA,
    executer as executer_a
)

from scripts.polyglot.queries_b import (
    ClientsB,
    executer as executer_b
)

from scripts.benchmark import (
    compter_resultats,
    CARDINALITES
)


ROOT = Path(__file__).resolve().parents[1]

CONFIG = ROOT / "docs" / "parametres_benchmark.json"

RESULTS = ROOT / "results"


def generer_resultats(
    architecture,
    classe_client,
    fonction_execution,
    parametres
):

    print("\n" + "=" * 60)
    print(f"VALIDATION ARCHITECTURE {architecture}")
    print("=" * 60)

    resultats = {}

    clients = classe_client()

    try:

        for nom in sorted(parametres):

            resultat = fonction_execution(
                clients,
                nom,
                parametres
            )

            nombre = compter_resultats(
                nom,
                resultat
            )

            attendu = CARDINALITES[nom]

            if nombre != attendu:
                raise RuntimeError(
                    f"{architecture}/{nom} : "
                    f"attendu={attendu}, obtenu={nombre}"
                )

            variables = {
                k: v
                for k, v in parametres[nom].items()
                if k != "description"
            }

            resultats[nom] = {
                "parametre": variables,
                "nombre": nombre,
                "resultat": resultat
            }

            print(
                f"{nom} : {nombre} resultats - PASS"
            )

    finally:
        clients.fermer()

    return resultats


def exporter_json(chemin, contenu):

    with chemin.open("w", encoding="utf-8") as fichier:

        json.dump(
            contenu,
            fichier,
            indent=4,
            ensure_ascii=False,
            sort_keys=True
        )


def main():

    with CONFIG.open("r", encoding="utf-8") as fichier:
        config = json.load(fichier)

    parametres = config["parametres"]

    if set(parametres) != set(CARDINALITES):
        raise RuntimeError(
            "Configuration Q1-Q6 incorrecte"
        )

    resultats_a = generer_resultats(
        "A",
        ClientA,
        executer_a,
        parametres
    )

    resultats_b = generer_resultats(
        "B",
        ClientsB,
        executer_b,
        parametres
    )

    horodatage = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    dossier = RESULTS / (
        f"validation_finale_{horodatage}"
    )

    dossier.mkdir(
        parents=True,
        exist_ok=False
    )

    exporter_json(
        dossier / "resultats_A.json",
        resultats_a
    )

    exporter_json(
        dossier / "resultats_B.json",
        resultats_b
    )

    print("\n" + "=" * 60)
    print("COMPARAISON FONCTIONNELLE A/B")
    print("=" * 60)

    succes = 0
    rapport = {}

    for nom in sorted(parametres):

        a = resultats_a[nom]
        b = resultats_b[nom]

        meme_parametre = (
            a["parametre"] == b["parametre"]
        )

        meme_nombre = (
            a["nombre"] == b["nombre"]
        )

        meme_resultat = (
            a["resultat"] == b["resultat"]
        )

        identiques = (
            meme_parametre
            and meme_nombre
            and meme_resultat
        )

        statut = "PASS" if identiques else "FAIL"

        if identiques:
            succes += 1

        rapport[nom] = {
            "statut": statut,
            "nombre_A": a["nombre"],
            "nombre_B": b["nombre"],
            "parametres_identiques": meme_parametre,
            "cardinalites_identiques": meme_nombre,
            "resultats_identiques": meme_resultat
        }

        print(
            f"{nom} : {statut} | "
            f"A={a['nombre']} | "
            f"B={b['nombre']}"
        )

        if not identiques:

            print(
                "  Parametres identiques :",
                meme_parametre
            )

            print(
                "  Cardinalites identiques :",
                meme_nombre
            )

            print(
                "  Resultats identiques :",
                meme_resultat
            )

    validation = {
        "date": datetime.now().astimezone().isoformat(),
        "requetes_validees": succes,
        "nombre_requetes": len(parametres),
        "validation_globale": succes == 6,
        "details": rapport
    }

    exporter_json(
        dossier / "rapport_validation.json",
        validation
    )

    print("\n" + "=" * 60)
    print(f"RESULTAT GLOBAL : {succes}/6")
    print("=" * 60)

    print(f"Dossier : {dossier}")

    if succes != 6:

        print("VALIDATION FONCTIONNELLE : FAIL")
        print("NE PAS LANCER LE BENCHMARK.")

        raise SystemExit(1)

    print("VALIDATION FONCTIONNELLE : PASS")


if __name__ == "__main__":
    main()
