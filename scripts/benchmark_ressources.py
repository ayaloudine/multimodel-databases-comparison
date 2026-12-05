
"""
benchmark_ressources.py

Benchmark CPU/RAM des architectures :

A : ArangoDB
B : MongoDB + Neo4j + Redis

- Isolation des architectures
- Budget commun : 1 CPU et 2 Gio
- Charge continue Q1-Q6
- Duree minimale : 120 secondes
- Collecte parallele des conteneurs
- Statistiques individuelles et globales
- Verification des cardinalites
- Export CSV et JSON
- Mesures independantes du benchmark de latence
"""

import argparse
import json
import statistics
import threading
import time

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import docker

from scripts.arango.queries_a import (
    ClientA,
    executer as executer_a
)

from scripts.polyglot.queries_b import (
    ClientsB,
    executer as executer_b
)

from scripts.benchmark import (
    charger_configuration,
    verifier_isolation,
    verifier_ressources,
    verifier_cardinalite,
    exporter_csv
)


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

RESULTS_DIR = BASE_DIR / "results" / "benchmark"

DUREE_SECONDES = 120

INTERVALLE_SECONDES = 1

MIN_ECHANTILLONS = 30

DUREE_MAXIMALE = 300

CONTENEURS = {
    "A": ["arango"],
    "B": [
        "polyglot-mongodb",
        "polyglot-neo4j",
        "polyglot-redis"
    ]
}


# ============================================================
# HORODATAGE
# ============================================================

def maintenant():

    return datetime.now().astimezone().isoformat()


# ============================================================
# MESURE D'UN CONTENEUR
# ============================================================

def mesurer_conteneur(
    client_docker,
    architecture,
    nom,
    numero
):

    debut = time.perf_counter()

    date_debut = maintenant()

    conteneur = client_docker.containers.get(nom)

    stats = conteneur.stats(stream=False)

    date_fin = maintenant()

    fin = time.perf_counter()

    cpu_stats = stats["cpu_stats"]

    precpu_stats = stats["precpu_stats"]

    cpu_delta = (
        cpu_stats["cpu_usage"]["total_usage"]
        - precpu_stats["cpu_usage"]["total_usage"]
    )

    system_delta = (
        cpu_stats["system_cpu_usage"]
        - precpu_stats["system_cpu_usage"]
    )

    nombre_cpus = cpu_stats.get(
        "online_cpus",
        len(
            cpu_stats["cpu_usage"].get(
                "percpu_usage", []
            )
        ) or 1
    )

    if system_delta <= 0 or cpu_delta < 0:

        raise RuntimeError(
            f"Mesure CPU invalide : {nom}"
        )

    cpu_pourcent = (
        cpu_delta / system_delta
    ) * nombre_cpus * 100

    memoire = stats["memory_stats"]

    details_memoire = memoire.get("stats", {})

    cache_inactif = details_memoire.get(
        "total_inactive_file",
        details_memoire.get("inactive_file", 0)
    )

    memoire_brute = memoire["usage"]

    memoire_utilisee = max(
        0,
        memoire_brute - cache_inactif
    )

    memoire_limite = memoire["limit"]

    return {
        "echantillon": numero,
        "date": date_fin,
        "date_debut_collecte": date_debut,
        "date_fin_collecte": date_fin,
        "date_docker": stats.get("read", ""),
        "architecture": architecture,
        "conteneur": nom,
        "cpu_pourcent": cpu_pourcent,
        "ram_mib": memoire_utilisee / 1024**2,
        "ram_brute_mib": memoire_brute / 1024**2,
        "ram_limite_mib": memoire_limite / 1024**2,
        "duree_collecte_secondes": fin - debut
    }


# ============================================================
# CHARGE DE TRAVAIL CONTINUE
# ============================================================

class ChargeTravail:

    def __init__(
        self,
        architecture,
        parametres
    ):

        self.architecture = architecture

        self.parametres = parametres

        self.arret = threading.Event()

        self.pret = threading.Event()

        self.demarrage = threading.Event()

        self.erreur = None

        self.thread = None

        self.cycles = 0

        self.nombre_requetes = 0

        self.compteurs = {
            nom: 0
            for nom in sorted(parametres)
        }

        self.duree_active = 0

    def executer(self):

        clients = None

        debut = None

        try:

            if self.architecture == "A":

                clients = ClientA()

                fonction = executer_a

            else:

                clients = ClientsB()

                fonction = executer_b

            # ECHAUFFEMENT HORS COLLECTE

            for nom in sorted(self.parametres):

                resultat = fonction(
                    clients,
                    nom,
                    self.parametres
                )

                verifier_cardinalite(
                    nom,
                    resultat
                )

            self.pret.set()

            self.demarrage.wait()

            if self.arret.is_set():
                return

            debut = time.perf_counter()

            # CHARGE CONTINUE

            while not self.arret.is_set():

                for nom in sorted(self.parametres):

                    resultat = fonction(
                        clients,
                        nom,
                        self.parametres
                    )

                    verifier_cardinalite(
                        nom,
                        resultat
                    )

                    self.compteurs[nom] += 1

                    self.nombre_requetes += 1

                self.cycles += 1

        except Exception as erreur:

            self.erreur = erreur

            self.arret.set()

        finally:

            if debut is not None:

                self.duree_active = (
                    time.perf_counter() - debut
                )

            self.pret.set()

            if clients is not None:

                clients.fermer()

    def preparer(self):

        self.thread = threading.Thread(
            target=self.executer
        )

        self.thread.start()

        if not self.pret.wait(timeout=120):

            raise RuntimeError(
                "Delai de preparation depasse."
            )

        if self.erreur is not None:

            raise RuntimeError(
                f"Erreur de preparation : {self.erreur}"
            )

    def demarrer(self):

        self.demarrage.set()

    def terminer(self):

        self.arret.set()

        self.demarrage.set()

        if self.thread is not None:

            self.thread.join()

        if self.erreur is not None:

            raise RuntimeError(
                f"Erreur de charge : {self.erreur}"
            )


# ============================================================
# COLLECTE DES RESSOURCES
# ============================================================

def collecter_ressources(
    architecture,
    parametres
):

    noms = CONTENEURS[architecture]

    clients_docker = {}

    mesures = []

    mesures_globales = []

    charge = ChargeTravail(
        architecture,
        parametres
    )

    try:

        # Un client Docker par conteneur
        # pour permettre les lectures paralleles.

        for nom in noms:

            clients_docker[nom] = docker.from_env(
                timeout=30
            )

        print("\nPreparation des connexions...")

        charge.preparer()

        print("Echauffement : PASS")

        print("Debut de la charge continue.")

        date_debut = maintenant()

        debut = time.perf_counter()

        charge.demarrer()

        numero = 0

        with ThreadPoolExecutor(
            max_workers=len(noms)
        ) as pool:

            while True:

                if charge.erreur is not None:

                    raise RuntimeError(
                        str(charge.erreur)
                    )

                temps_ecoule = (
                    time.perf_counter() - debut
                )

                if (
                    temps_ecoule >= DUREE_SECONDES
                    and numero >= MIN_ECHANTILLONS
                ):

                    break

                if temps_ecoule >= DUREE_MAXIMALE:

                    raise RuntimeError(
                        "Nombre d'echantillons "
                        "insuffisant."
                    )

                debut_cycle = time.perf_counter()

                numero += 1

                # Collecte parallele des conteneurs

                futures = [
                    pool.submit(
                        mesurer_conteneur,
                        clients_docker[nom],
                        architecture,
                        nom,
                        numero
                    )
                    for nom in noms
                ]

                lot = [
                    future.result()
                    for future in futures
                ]

                if charge.erreur is not None:

                    raise RuntimeError(
                        str(charge.erreur)
                    )

                if charge.arret.is_set():

                    raise RuntimeError(
                        "Charge interrompue."
                    )

                if len(lot) != len(noms):

                    raise RuntimeError(
                        "Echantillon incomplet."
                    )

                mesures.extend(lot)

                # SOMME DES CONTENEURS DU MEME LOT

                cpu_total = sum(
                    x["cpu_pourcent"]
                    for x in lot
                )

                ram_totale = sum(
                    x["ram_mib"]
                    for x in lot
                )

                ram_brute_totale = sum(
                    x["ram_brute_mib"]
                    for x in lot
                )

                ram_limite_totale = sum(
                    x["ram_limite_mib"]
                    for x in lot
                )

                duree_collecte = (
                    time.perf_counter()
                    - debut_cycle
                )

                mesures_globales.append({
                    "echantillon": numero,
                    "date": maintenant(),
                    "architecture": architecture,
                    "conteneur": "TOTAL",
                    "temps_ecoule_secondes": (
                        time.perf_counter() - debut
                    ),
                    "cpu_pourcent": cpu_total,
                    "ram_mib": ram_totale,
                    "ram_brute_mib": ram_brute_totale,
                    "ram_limite_mib": ram_limite_totale,
                    "duree_collecte_secondes": (
                        duree_collecte
                    )
                })

                if numero == 1 or numero % 10 == 0:

                    print(
                        f"Echantillon {numero} | "
                        f"CPU : {cpu_total:.2f}% | "
                        f"RAM : {ram_totale:.2f} MiB"
                    )

                attente = max(
                    0,
                    INTERVALLE_SECONDES
                    - duree_collecte
                )

                time.sleep(attente)

        date_fin_collecte = maintenant()

        duree_collecte_totale = (
            time.perf_counter() - debut
        )

        charge.terminer()

        if numero < MIN_ECHANTILLONS:

            raise RuntimeError(
                "Echantillons insuffisants."
            )

        if charge.cycles == 0:

            raise RuntimeError(
                "Aucun cycle complet execute."
            )

        informations = {
            "date_debut": date_debut,
            "date_fin_collecte": date_fin_collecte,
            "duree_collecte_secondes": (
                duree_collecte_totale
            ),
            "duree_charge_secondes": (
                charge.duree_active
            ),
            "nombre_echantillons": numero,
            "nombre_cycles_complets": charge.cycles,
            "nombre_requetes_executees": (
                charge.nombre_requetes
            ),
            "executions_par_requete": (
                charge.compteurs
            ),
            "debit_requetes_seconde": (
                charge.nombre_requetes
                / charge.duree_active
            )
        }

        return (
            mesures,
            mesures_globales,
            informations
        )

    finally:

        try:

            charge.terminer()

        finally:

            for client in clients_docker.values():

                client.close()


# ============================================================
# CALCUL DES STATISTIQUES
# ============================================================

def calculer_statistiques(mesures):

    groupes = {}

    for mesure in mesures:

        cle = (
            mesure["architecture"],
            mesure["conteneur"]
        )

        groupes.setdefault(
            cle, []
        ).append(mesure)

    resultats = []

    for (
        architecture,
        conteneur
    ), lignes in sorted(groupes.items()):

        cpu = [
            x["cpu_pourcent"]
            for x in lignes
        ]

        ram = [
            x["ram_mib"]
            for x in lignes
        ]

        resultats.append({

            "architecture": architecture,

            "conteneur": conteneur,

            "nombre_echantillons": len(lignes),

            "cpu_moyen_pourcent": (
                statistics.mean(cpu)
            ),

            "cpu_median_pourcent": (
                statistics.median(cpu)
            ),

            "cpu_min_pourcent": min(cpu),

            "cpu_max_pourcent": max(cpu),

            "cpu_ecart_type_pourcent": (
                statistics.stdev(cpu)
                if len(cpu) > 1
                else 0
            ),

            "ram_moyenne_mib": (
                statistics.mean(ram)
            ),

            "ram_mediane_mib": (
                statistics.median(ram)
            ),

            "ram_min_mib": min(ram),

            "ram_max_mib": max(ram),

            "ram_ecart_type_mib": (
                statistics.stdev(ram)
                if len(ram) > 1
                else 0
            )

        })

    return resultats


# ============================================================
# EXPORT JSON
# ============================================================

def exporter_json(chemin, contenu):

    with chemin.open(
        "w",
        encoding="utf-8"
    ) as fichier:

        json.dump(
            contenu,
            fichier,
            indent=4,
            ensure_ascii=False
        )


# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Benchmark CPU/RAM A et B"
    )

    parser.add_argument(
        "--architecture",
        choices=["A", "B"],
        required=True
    )

    args = parser.parse_args()

    architecture = args.architecture

    parametres, _, config = (
        charger_configuration()
    )

    print("\n" + "=" * 65)

    print("BENCHMARK CPU / RAM")

    print("=" * 65)

    print(f"Architecture : {architecture}")

    print(
        f"Duree minimale : "
        f"{DUREE_SECONDES} secondes"
    )

    print(
        f"Intervalle cible : "
        f"{INTERVALLE_SECONDES} seconde"
    )

    print(
        f"Echantillons minimum : "
        f"{MIN_ECHANTILLONS}"
    )

    # VERIFICATION DE L'ISOLATION

    conteneurs = verifier_isolation(
        architecture
    )

    budget = verifier_ressources(
        conteneurs
    )

    # COLLECTE

    (
        mesures,
        mesures_globales,
        informations
    ) = collecter_ressources(
        architecture,
        parametres
    )

    # VERIFICATION APRES COLLECTE

    verifier_isolation(
        architecture
    )

    verifier_ressources(
        conteneurs
    )

    # STATISTIQUES

    statistiques_conteneurs = (
        calculer_statistiques(mesures)
    )

    statistiques_globales = (
        calculer_statistiques(
            mesures_globales
        )
    )

    # INTERVALLE REEL ENTRE LES RELEVES

    temps = [
        x["temps_ecoule_secondes"]
        for x in mesures_globales
    ]

    intervalles = [
        b - a
        for a, b in zip(
            temps,
            temps[1:]
        )
    ]

    intervalle_reel = (
        statistics.mean(intervalles)
        if intervalles
        else None
    )

    # DOSSIER DE RESULTATS

    horodatage = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    dossier = RESULTS_DIR / (
        f"ressources_final_{architecture}_"
        f"{horodatage}"
    )

    dossier.mkdir(
        parents=True,
        exist_ok=False
    )

    # EXPORT CSV

    exporter_csv(
        dossier / "mesures_ressources.csv",
        mesures
    )

    exporter_csv(
        dossier / "mesures_globales.csv",
        mesures_globales
    )

    exporter_csv(
        dossier / "statistiques_ressources.csv",
        statistiques_conteneurs
    )

    exporter_csv(
        dossier / "statistiques_globales.csv",
        statistiques_globales
    )

    # EXPORT JSON

    rapport = {

        "projet": config["projet"],

        "architecture": architecture,

        "date_execution": maintenant(),

        "dataset": config["dataset"],

        "parametres": parametres,

        "budget": budget,

        "protocole": {

            "type_charge": (
                "Charge continue Q1-Q6"
            ),

            "duree_minimale_secondes": (
                DUREE_SECONDES
            ),

            "intervalle_cible_secondes": (
                INTERVALLE_SECONDES
            ),

            "intervalle_reel_moyen_secondes": (
                intervalle_reel
            ),

            "minimum_echantillons": (
                MIN_ECHANTILLONS
            ),

            "warmup_par_requete": 1,

            "collecte_parallele": True,

            "ram_definition": (
                "Usage Docker moins cache "
                "fichier inactif"
            )
        },

        "charge_travail": informations,

        "nombre_mesures_conteneurs": (
            len(mesures)
        ),

        "nombre_echantillons_globaux": (
            len(mesures_globales)
        ),

        "mesures": mesures,

        "mesures_globales": mesures_globales,

        "statistiques_conteneurs": (
            statistiques_conteneurs
        ),

        "statistiques_globales": (
            statistiques_globales
        )
    }

    exporter_json(
        dossier / "rapport_ressources.json",
        rapport
    )

    # AFFICHAGE FINAL

    print("\n" + "=" * 65)

    print("BENCHMARK RESSOURCES TERMINE")

    print("=" * 65)

    print(f"Architecture : {architecture}")

    print(
        "Echantillons complets : "
        f"{len(mesures_globales)}"
    )

    print(
        "Mesures individuelles : "
        f"{len(mesures)}"
    )

    print(
        "Cycles complets : "
        f"{informations['nombre_cycles_complets']}"
    )

    print(
        "Requetes executees : "
        f"{informations['nombre_requetes_executees']}"
    )

    print(
        "Duree de charge : "
        f"{informations['duree_charge_secondes']:.2f} s"
    )

    print(
        "Debit : "
        f"{informations['debit_requetes_seconde']:.2f}"
        " requetes/s"
    )

    print(
        "Intervalle reel moyen : "
        f"{intervalle_reel:.3f} s"
    )

    print("\nSTATISTIQUES PAR CONTENEUR :")

    for ligne in statistiques_conteneurs:

        print(
            f"{ligne['conteneur']} | "
            f"CPU moyen : "
            f"{ligne['cpu_moyen_pourcent']:.2f}% | "
            f"CPU max : "
            f"{ligne['cpu_max_pourcent']:.2f}% | "
            f"RAM moyenne : "
            f"{ligne['ram_moyenne_mib']:.2f} MiB | "
            f"RAM max : "
            f"{ligne['ram_max_mib']:.2f} MiB"
        )

    print("\nSTATISTIQUES GLOBALES :")

    total = statistiques_globales[0]

    print(
        f"CPU moyen total : "
        f"{total['cpu_moyen_pourcent']:.2f}%"
    )

    print(
        f"CPU max total : "
        f"{total['cpu_max_pourcent']:.2f}%"
    )

    print(
        f"RAM moyenne totale : "
        f"{total['ram_moyenne_mib']:.2f} MiB"
    )

    print(
        f"RAM max totale : "
        f"{total['ram_max_mib']:.2f} MiB"
    )

    print("\nFICHIERS ENREGISTRES :")

    for fichier in sorted(dossier.iterdir()):

        print(fichier)

    print("\nBENCHMARK RESSOURCES : PASS")


if __name__ == "__main__":

    main()
