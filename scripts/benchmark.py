
"""
Benchmark comparatif des architectures A et B.

A : ArangoDB
B : MongoDB + Neo4j + Redis

- 6 requetes Q1 a Q6
- 1 echauffement par requete et par serie
- 30 repetitions mesurees par requete et par serie
- 3 series
- Connexions ouvertes avant les mesures
- Requetes AQL prechargees en memoire
- Chronometrage avec perf_counter_ns
- Verification des cardinalites
- Execution separee des architectures
- Export CSV et JSON
"""

import argparse
import csv
import json
import math
import statistics
import subprocess
import time

from datetime import datetime
from pathlib import Path
from platform import platform, processor, python_version

from scripts.arango.queries_a import (
    ClientA,
    executer as executer_a
)

from scripts.polyglot.queries_b import (
    ClientsB,
    executer as executer_b
)


# ============================================================
# CHEMINS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

CONFIG_FILE = BASE_DIR / "docs" / "parametres_benchmark.json"

RESULTS_DIR = BASE_DIR / "results" / "benchmark"


# ============================================================
# CARDINALITES ATTENDUES
# ============================================================

CARDINALITES = {
    "Q1": 1,
    "Q2": 2,
    "Q3": 304,
    "Q4": 2,
    "Q5": 519,
    "Q6": 1
}


# ============================================================
# CONTENEURS
# ============================================================

CONTENEURS_A = {
    "arango"
}

CONTENEURS_B = {
    "polyglot-mongodb",
    "polyglot-neo4j",
    "polyglot-redis"
}


# ============================================================
# CHARGEMENT CONFIGURATION
# ============================================================

def charger_configuration():

    with open(CONFIG_FILE, "r", encoding="utf-8") as fichier:
        config = json.load(fichier)

    parametres = config["parametres"]
    benchmark = config["benchmark"]

    if set(parametres) != set(CARDINALITES):
        raise RuntimeError(
            "La configuration doit contenir Q1 a Q6."
        )

    return parametres, benchmark, config


# ============================================================
# VERIFICATION ISOLATION ET RESSOURCES
# ============================================================

def verifier_isolation(architecture):

    sortie = subprocess.check_output(
        ["docker", "ps", "--format", "{{.Names}}"],
        text=True
    )

    actifs = set(sortie.splitlines())

    if architecture == "A":
        attendus = CONTENEURS_A
    else:
        attendus = CONTENEURS_B

    if actifs != attendus:

        raise RuntimeError(
            f"Isolation incorrecte pour {architecture}.\n"
            f"Conteneurs attendus : {sorted(attendus)}\n"
            f"Conteneurs actifs : {sorted(actifs)}"
        )

    print(f"Isolation architecture {architecture} : PASS")

    return sorted(attendus)


def verifier_ressources(conteneurs):

    total_ram = 0
    total_cpu = 0

    for conteneur in conteneurs:

        sortie = subprocess.check_output(
            ["docker", "inspect", conteneur],
            text=True
        )

        infos = json.loads(sortie)[0]

        config = infos["HostConfig"]

        ram = config["Memory"]
        cpu = config["NanoCpus"]

        if ram <= 0 or cpu <= 0:
            raise RuntimeError(
                f"Limites absentes pour {conteneur}"
            )

        total_ram += ram
        total_cpu += cpu

        print(
            f"{conteneur} | "
            f"RAM : {ram / 1024**2:.0f} MiB | "
            f"CPU : {cpu / 1_000_000_000:.3f}"
        )

    if total_ram != 2 * 1024**3:
        raise RuntimeError(
            "Budget RAM different de 2 Gio."
        )

    if total_cpu != 1_000_000_000:
        raise RuntimeError(
            "Budget CPU different de 1 CPU."
        )

    print("Budget commun CPU/RAM : PASS")

    return {
        "cpu": total_cpu / 1_000_000_000,
        "ram_mib": total_ram / 1024**2,
        "conteneurs": conteneurs
    }


# ============================================================
# NOMBRE DE RESULTATS
# ============================================================

def compter_resultats(nom_requete, resultat):

    if resultat is None:
        return 0

    if nom_requete == "Q2":
        return len(resultat["formations"])

    if isinstance(resultat, list):
        return len(resultat)

    if isinstance(resultat, dict):
        return 1

    raise TypeError(
        f"{nom_requete} : format de resultat inattendu"
    )


def verifier_cardinalite(nom_requete, resultat):

    nombre = compter_resultats(
        nom_requete,
        resultat
    )

    attendu = CARDINALITES[nom_requete]

    if nombre != attendu:

        raise RuntimeError(
            f"{nom_requete} : cardinalite incorrecte. "
            f"Attendu={attendu}, obtenu={nombre}"
        )

    return nombre


# ============================================================
# EXECUTION DU BENCHMARK
# ============================================================

def lancer_architecture(
    nom_architecture,
    classe_client,
    fonction_execution,
    parametres,
    repetitions,
    nombre_series,
    warmup
):

    print("\n" + "=" * 65)
    print(f"BENCHMARK ARCHITECTURE {nom_architecture}")
    print("=" * 65)

    lignes = []

    # Connexions et chargement AQL hors chronometrage
    clients = classe_client()

    try:

        for serie in range(1, nombre_series + 1):

            print(f"\nSerie {serie}/{nombre_series}")

            for nom_requete in sorted(parametres):

                print(
                    f"  {nom_requete} : "
                    f"{repetitions} repetitions"
                )

                # ECHAUFFEMENT NON MESURE

                for _ in range(warmup):

                    resultat = fonction_execution(
                        clients,
                        nom_requete,
                        parametres
                    )

                    verifier_cardinalite(
                        nom_requete,
                        resultat
                    )

                # MESURES

                for repetition in range(
                    1, repetitions + 1
                ):

                    debut = time.perf_counter_ns()

                    resultat = fonction_execution(
                        clients,
                        nom_requete,
                        parametres
                    )

                    fin = time.perf_counter_ns()

                    temps_ms = (
                        fin - debut
                    ) / 1_000_000

                    # Verification hors chronometrage

                    nombre = verifier_cardinalite(
                        nom_requete,
                        resultat
                    )

                    ligne = {
                        "architecture": nom_architecture,
                        "serie": serie,
                        "requete": nom_requete,
                        "repetition": repetition,
                        "temps_ms": temps_ms,
                        "nombre_resultats": nombre
                    }

                    lignes.append(ligne)

        print(
            f"\nArchitecture {nom_architecture} terminee : "
            f"{len(lignes)} executions mesurees."
        )

    finally:
        clients.fermer()

    return lignes


# ============================================================
# CALCUL DU PERCENTILE 95
# ============================================================

def calculer_p95(valeurs):

    valeurs = sorted(valeurs)

    if len(valeurs) == 1:
        return valeurs[0]

    position = 0.95 * (len(valeurs) - 1)

    bas = math.floor(position)
    haut = math.ceil(position)

    if bas == haut:
        return valeurs[bas]

    poids = position - bas

    return (
        valeurs[bas] * (1 - poids)
        + valeurs[haut] * poids
    )


# ============================================================
# STATISTIQUES
# ============================================================

def calculer_statistiques(lignes):

    groupes = {}

    for ligne in lignes:

        cle = (
            ligne["architecture"],
            ligne["requete"]
        )

        groupes.setdefault(cle, []).append(
            ligne["temps_ms"]
        )

    resume = []

    for (architecture, requete), valeurs in sorted(
        groupes.items()
    ):

        resume.append({
            "architecture": architecture,
            "requete": requete,
            "nombre_mesures": len(valeurs),
            "moyenne_ms": statistics.mean(valeurs),
            "mediane_ms": statistics.median(valeurs),
            "ecart_type_ms": (
                statistics.stdev(valeurs)
                if len(valeurs) > 1
                else 0.0
            ),
            "minimum_ms": min(valeurs),
            "maximum_ms": max(valeurs),
            "p95_ms": calculer_p95(valeurs)
        })

    return resume


# ============================================================
# EXPORT CSV
# ============================================================

def exporter_csv(chemin, lignes):

    if not lignes:
        return

    with open(
        chemin,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as fichier:

        writer = csv.DictWriter(
            fichier,
            fieldnames=list(lignes[0].keys())
        )

        writer.writeheader()
        writer.writerows(lignes)


# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Benchmark comparatif A et B"
    )

    parser.add_argument(
        "--architecture",
        choices=["A", "B"],
        required=True
    )

    parser.add_argument(
        "--mode",
        choices=["preliminaire", "final"],
        required=True
    )

    args = parser.parse_args()

    architecture = args.architecture
    mode = args.mode

    parametres, config_benchmark, config_projet = (
        charger_configuration()
    )

    warmup = config_benchmark["warmup"]

    if mode == "preliminaire":

        repetitions = 5
        nombre_series = 1

    else:

        repetitions = config_benchmark[
            "repetitions_par_serie"
        ]

        nombre_series = config_benchmark[
            "nombre_series"
        ]

        if (
            warmup != 1
            or repetitions != 30
            or nombre_series != 3
        ):
            raise RuntimeError(
                "Configuration finale non conforme."
            )

    total_attendu = (
        len(parametres)
        * repetitions
        * nombre_series
    )

    print("\n" + "=" * 65)
    print("BENCHMARK COMPARATIF A vs B")
    print("=" * 65)

    print(f"Architecture : {architecture}")
    print(f"Mode : {mode}")
    print(f"Requetes : {len(parametres)}")
    print(f"Echauffements : {warmup}")
    print(f"Repetitions : {repetitions}")
    print(f"Series : {nombre_series}")
    print(f"Mesures attendues : {total_attendu}")

    # VERIFICATION DOCKER AVANT EXECUTION

    conteneurs = verifier_isolation(
        architecture
    )

    ressources = verifier_ressources(
        conteneurs
    )

    debut_execution = datetime.now().astimezone()

    # EXECUTION DE L'ARCHITECTURE CHOISIE

    if architecture == "A":

        mesures = lancer_architecture(
            nom_architecture="A",
            classe_client=ClientA,
            fonction_execution=executer_a,
            parametres=parametres,
            repetitions=repetitions,
            nombre_series=nombre_series,
            warmup=warmup
        )

    else:

        mesures = lancer_architecture(
            nom_architecture="B",
            classe_client=ClientsB,
            fonction_execution=executer_b,
            parametres=parametres,
            repetitions=repetitions,
            nombre_series=nombre_series,
            warmup=warmup
        )

    fin_execution = datetime.now().astimezone()

    # VERIFICATION FINALE

    verifier_isolation(architecture)

    if len(mesures) != total_attendu:

        raise RuntimeError(
            f"Nombre de mesures incorrect : "
            f"{len(mesures)}/{total_attendu}"
        )

    statistiques = calculer_statistiques(mesures)

    # DOSSIER DE RESULTATS

    horodatage = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    dossier = RESULTS_DIR / (
        f"{mode}_{architecture}_{horodatage}"
    )

    dossier.mkdir(
        parents=True,
        exist_ok=False
    )

    # EXPORT CSV

    exporter_csv(
        dossier / "mesures_brutes.csv",
        mesures
    )

    exporter_csv(
        dossier / "statistiques.csv",
        statistiques
    )

    # EXPORT JSON

    rapport = {
        "projet": config_projet["projet"],
        "architecture": architecture,
        "mode": mode,
        "date_execution": fin_execution.isoformat(),
        "debut_execution": debut_execution.isoformat(),
        "fin_execution": fin_execution.isoformat(),
        "environnement": {
            "python": python_version(),
            "systeme": platform(),
            "processeur": processor()
        },
        "configuration": {
            "warmup": warmup,
            "repetitions_par_serie": repetitions,
            "nombre_series": nombre_series
        },
        "ressources": ressources,
        "dataset": config_projet["dataset"],
        "parametres": parametres,
        "nombre_mesures_A": (
            len(mesures) if architecture == "A" else 0
        ),
        "nombre_mesures_B": (
            len(mesures) if architecture == "B" else 0
        ),
        "nombre_mesures": len(mesures),
        "mesures_brutes": mesures,
        "statistiques": statistiques
    }

    with open(
        dossier / "rapport_complet.json",
        "w",
        encoding="utf-8"
    ) as fichier:

        json.dump(
            rapport,
            fichier,
            indent=4,
            ensure_ascii=False
        )

    # AFFICHAGE FINAL

    print("\n" + "=" * 65)
    print("BENCHMARK TERMINE")
    print("=" * 65)

    print(f"Architecture : {architecture}")
    print(f"Mode : {mode}")
    print(f"Mesures : {len(mesures)}")

    print("\nSTATISTIQUES :")

    for ligne in statistiques:

        print(
            f"{ligne['architecture']} | "
            f"{ligne['requete']} | "
            f"Moyenne : {ligne['moyenne_ms']:.4f} ms | "
            f"Mediane : {ligne['mediane_ms']:.4f} ms | "
            f"P95 : {ligne['p95_ms']:.4f} ms"
        )

    print("\nFICHIERS ENREGISTRES :")

    print(dossier / "mesures_brutes.csv")
    print(dossier / "statistiques.csv")
    print(dossier / "rapport_complet.json")

    print("\nBENCHMARK : PASS")


if __name__ == "__main__":
    main()
