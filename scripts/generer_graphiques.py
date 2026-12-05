
"""
Generation des graphiques definitifs du projet multimodele.

Architecture A : ArangoDB
Architecture B : MongoDB + Neo4j + Redis
"""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

RESULTATS = BASE_DIR / "results" / "resultats_definitifs"

LATENCE = {
    "A": RESULTATS / "final_A_20261205_205128",
    "B": RESULTATS / "final_B_20261205_205324"
}

RESSOURCES = {
    "A": RESULTATS / "ressources_final_A_20261205_210007",
    "B": RESULTATS / "ressources_final_B_20261205_210405"
}

SORTIE = BASE_DIR / "results" / "graphiques_definitifs"

ARCHITECTURES = ["A", "B"]

REQUETES = [
    "Q1", "Q2", "Q3",
    "Q4", "Q5", "Q6"
]

COULEURS = {
    "A": "#2878BD",
    "B": "#E49A39"
}

LABELS = {
    "A": "A - ArangoDB",
    "B": "B - Polyglotte"
}

DPI = 300

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 15,
    "axes.labelsize": 12,
    "legend.fontsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False
})


# ============================================================
# LECTURE DES FICHIERS
# ============================================================

def lire_csv(chemin):

    if not chemin.is_file():

        raise FileNotFoundError(
            f"Fichier absent : {chemin}"
        )

    with chemin.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as fichier:

        return list(csv.DictReader(fichier))


def lire_json(chemin):

    if not chemin.is_file():

        raise FileNotFoundError(
            f"Fichier absent : {chemin}"
        )

    with chemin.open(
        "r",
        encoding="utf-8-sig"
    ) as fichier:

        return json.load(fichier)


def charger_donnees():

    donnees = {}

    for arch in ARCHITECTURES:

        donnees[arch] = {

            "latences": lire_csv(
                LATENCE[arch] / "mesures_brutes.csv"
            ),

            "statistiques": lire_csv(
                LATENCE[arch] / "statistiques.csv"
            ),

            "ressources": lire_csv(
                RESSOURCES[arch] / "mesures_globales.csv"
            ),

            "statistiques_globales": lire_csv(
                RESSOURCES[arch] /
                "statistiques_globales.csv"
            ),

            "statistiques_conteneurs": lire_csv(
                RESSOURCES[arch] /
                "statistiques_ressources.csv"
            ),

            "rapport_ressources": lire_json(
                RESSOURCES[arch] /
                "rapport_ressources.json"
            )

        }

    return donnees


# ============================================================
# VALIDATION DES DONNEES
# ============================================================

def verifier_donnees(donnees):

    cardinalites = {
        "Q1": 1,
        "Q2": 2,
        "Q3": 304,
        "Q4": 2,
        "Q5": 519,
        "Q6": 1
    }

    for arch in ARCHITECTURES:

        d = donnees[arch]

        lignes = d["latences"]

        if len(lignes) != 540:

            raise RuntimeError(
                f"{arch} : 540 mesures attendues."
            )

        identifiants = set()

        for ligne in lignes:

            if ligne["architecture"] != arch:

                raise RuntimeError(
                    "Architecture incorrecte."
                )

            q = ligne["requete"]

            serie = int(ligne["serie"])

            repetition = int(ligne["repetition"])

            if q not in REQUETES:

                raise RuntimeError(
                    f"Requete inconnue : {q}"
                )

            if serie not in (1, 2, 3):

                raise RuntimeError(
                    "Numero de serie incorrect."
                )

            if not 1 <= repetition <= 30:

                raise RuntimeError(
                    "Numero de repetition incorrect."
                )

            cle = (q, serie, repetition)

            if cle in identifiants:

                raise RuntimeError(
                    f"Mesure dupliquee : {cle}"
                )

            identifiants.add(cle)

            if (
                int(ligne["nombre_resultats"])
                != cardinalites[q]
            ):

                raise RuntimeError(
                    f"Cardinalite incorrecte : {arch}/{q}"
                )

            temps = float(ligne["temps_ms"])

            if not np.isfinite(temps) or temps < 0:

                raise RuntimeError(
                    "Latence invalide."
                )

        for q in REQUETES:

            valeurs = [
                x for x in lignes
                if x["requete"] == q
            ]

            if len(valeurs) != 90:

                raise RuntimeError(
                    f"{arch}/{q} : 90 mesures attendues."
                )

        stats = d["statistiques"]

        if (
            len(stats) != 6
            or {x["requete"] for x in stats}
            != set(REQUETES)
        ):

            raise RuntimeError(
                "Statistiques de latence incompletes."
            )

        for ligne in stats:

            if (
                ligne["architecture"] != arch
                or int(ligne["nombre_mesures"]) != 90
            ):

                raise RuntimeError(
                    "Statistiques de latence invalides."
                )

        ressources = d["ressources"]

        if len(ressources) < 30:

            raise RuntimeError(
                "Echantillons de ressources insuffisants."
            )

        if len(d["statistiques_globales"]) != 1:

            raise RuntimeError(
                "Statistiques globales invalides."
            )

        rapport = d["rapport_ressources"]

        if rapport["architecture"] != arch:

            raise RuntimeError(
                "Rapport de ressources incorrect."
            )

        if (
            rapport["nombre_echantillons_globaux"]
            != len(ressources)
        ):

            raise RuntimeError(
                "Nombre d'echantillons incoherent."
            )

        print(
            f"Architecture {arch} : "
            f"{len(lignes)} latences, "
            f"{len(ressources)} echantillons CPU/RAM "
            "- PASS"
        )

    print("VALIDATION DES DONNEES : PASS")


# ============================================================
# OUTILS GRAPHIQUES
# ============================================================

def sauvegarder(fig, nom):

    chemin = SORTIE / nom

    fig.tight_layout()

    fig.savefig(
        chemin,
        dpi=DPI,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print(f"Graphique genere : {nom}")


def annoter_barres(ax, barres):

    ax.bar_label(
        barres,
        fmt="%.2f",
        padding=3,
        fontsize=9
    )


def valeurs_statistiques(donnees, arch, colonne):

    lignes = {
        ligne["requete"]: ligne
        for ligne in donnees[arch]["statistiques"]
    }

    return [
        float(lignes[q][colonne])
        for q in REQUETES
    ]


def graphique_barres_latence(
    donnees,
    colonne,
    titre,
    ylabel,
    fichier
):

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    x = np.arange(len(REQUETES))

    largeur = 0.36

    for i, arch in enumerate(ARCHITECTURES):

        valeurs = valeurs_statistiques(
            donnees,
            arch,
            colonne
        )

        position = x + (i - 0.5) * largeur

        barres = ax.bar(
            position,
            valeurs,
            largeur,
            color=COULEURS[arch],
            label=LABELS[arch]
        )

        annoter_barres(ax, barres)

    ax.set_xticks(x, REQUETES)

    ax.set_xlabel("Requ\u00eates")

    ax.set_ylabel(ylabel)

    ax.set_title(titre)

    ax.legend()

    ax.grid(
        axis="y",
        alpha=0.25
    )

    ax.set_axisbelow(True)

    ax.set_ylim(
        0,
        ax.get_ylim()[1] * 1.15
    )

    sauvegarder(fig, fichier)


# ============================================================
# 01 - LATENCE MOYENNE
# ============================================================

def graphique_moyenne(donnees):

    graphique_barres_latence(
        donnees,
        "moyenne_ms",
        "Comparaison des latences moyennes",
        "Latence moyenne (ms)",
        "01_latence_moyenne.png"
    )


# ============================================================
# 02 - LATENCE MEDIANE
# ============================================================

def graphique_mediane(donnees):

    graphique_barres_latence(
        donnees,
        "mediane_ms",
        "Comparaison des latences m\u00e9dianes",
        "Latence m\u00e9diane (ms)",
        "02_latence_mediane.png"
    )


# ============================================================
# 03 - PERCENTILE 95
# ============================================================

def graphique_p95(donnees):

    graphique_barres_latence(
        donnees,
        "p95_ms",
        "Comparaison des latences P95",
        "Percentile 95 (ms)",
        "03_latence_p95.png"
    )


# ============================================================
# 04 - DISTRIBUTION DES LATENCES
# ============================================================

def graphique_boxplots(donnees):

    fig, ax = plt.subplots(
        figsize=(13, 7)
    )

    x = np.arange(len(REQUETES))

    for i, arch in enumerate(ARCHITECTURES):

        valeurs = [

            [
                float(ligne["temps_ms"])
                for ligne in donnees[arch]["latences"]
                if ligne["requete"] == q
            ]

            for q in REQUETES
        ]

        positions = x + (i - 0.5) * 0.36

        boites = ax.boxplot(
            valeurs,
            positions=positions,
            widths=0.30,
            patch_artist=True,
            manage_ticks=False,
            showfliers=True,
            medianprops={
                "color": "black",
                "linewidth": 1.5
            },
            flierprops={
                "marker": "o",
                "markersize": 3,
                "alpha": 0.5
            }
        )

        for boite in boites["boxes"]:

            boite.set_facecolor(
                COULEURS[arch]
            )

            boite.set_alpha(0.75)

        ax.plot(
            [],
            [],
            color=COULEURS[arch],
            linewidth=8,
            label=LABELS[arch]
        )

    ax.set_xticks(x, REQUETES)

    ax.set_xlabel("Requ\u00eates")

    ax.set_ylabel("Latence (ms)")

    ax.set_title(
        "Distribution des latences - "
        "90 mesures par requ\u00eate"
    )

    ax.legend()

    ax.grid(axis="y", alpha=0.25)

    ax.set_axisbelow(True)

    sauvegarder(
        fig,
        "04_distribution_boxplots.png"
    )


# ============================================================
# 05 - STABILITE
# ============================================================

def graphique_stabilite(donnees):

    graphique_barres_latence(
        donnees,
        "ecart_type_ms",
        "Dispersion des latences",
        "\u00c9cart-type (ms)",
        "05_stabilite_ecart_type.png"
    )


# ============================================================
# 06 - COMPARAISON DES TROIS SERIES
# ============================================================

def graphique_series(donnees):

    fig, ax = plt.subplots(
        figsize=(15, 7)
    )

    x = np.arange(len(REQUETES))

    largeur = 0.12

    motifs = ["", "//", "xx"]

    for i, arch in enumerate(ARCHITECTURES):

        for j, serie in enumerate((1, 2, 3)):

            moyennes = []

            for q in REQUETES:

                valeurs = [

                    float(ligne["temps_ms"])

                    for ligne
                    in donnees[arch]["latences"]

                    if ligne["requete"] == q

                    and int(ligne["serie"]) == serie
                ]

                if len(valeurs) != 30:

                    raise RuntimeError(
                        "Serie incomplete."
                    )

                moyennes.append(
                    np.mean(valeurs)
                )

            position = (
                x + (i * 3 + j - 2.5) * largeur
            )

            ax.bar(
                position,
                moyennes,
                largeur,
                color=COULEURS[arch],
                hatch=motifs[j],
                edgecolor="white",
                label=f"{arch} - S\u00e9rie {serie}"
            )

    ax.set_xticks(x, REQUETES)

    ax.set_xlabel("Requ\u00eates")

    ax.set_ylabel("Latence moyenne (ms)")

    ax.set_title(
        "Comparaison des trois s\u00e9ries "
        "de mesures"
    )

    ax.legend(ncol=3)

    ax.grid(axis="y", alpha=0.25)

    ax.set_axisbelow(True)

    sauvegarder(
        fig,
        "06_comparaison_series.png"
    )


# ============================================================
# OUTIL POUR LES RESSOURCES GLOBALES
# ============================================================

def graphique_ressources_globales(
    donnees,
    colonnes,
    etiquettes,
    titre,
    ylabel,
    fichier
):

    fig, ax = plt.subplots(
        figsize=(9, 6)
    )

    x = np.arange(len(colonnes))

    largeur = 0.36

    for i, arch in enumerate(ARCHITECTURES):

        stats = donnees[arch][
            "statistiques_globales"
        ][0]

        valeurs = [
            float(stats[c])
            for c in colonnes
        ]

        barres = ax.bar(
            x + (i - 0.5) * largeur,
            valeurs,
            largeur,
            color=COULEURS[arch],
            label=LABELS[arch]
        )

        annoter_barres(ax, barres)

    ax.set_xticks(x, etiquettes)

    ax.set_ylabel(ylabel)

    ax.set_title(titre)

    ax.legend()

    ax.grid(axis="y", alpha=0.25)

    ax.set_axisbelow(True)

    ax.set_ylim(
        0,
        ax.get_ylim()[1] * 1.15
    )

    sauvegarder(fig, fichier)


# ============================================================
# 07 - CPU GLOBAL
# ============================================================

def graphique_cpu(donnees):

    graphique_ressources_globales(
        donnees,
        [
            "cpu_moyen_pourcent",
            "cpu_max_pourcent"
        ],
        [
            "CPU moyen",
            "CPU maximal observ\u00e9"
        ],
        "Consommation CPU globale",
        "CPU (%)",
        "07_cpu_global.png"
    )


# ============================================================
# 08 - RAM GLOBALE
# ============================================================

def graphique_ram(donnees):

    graphique_ressources_globales(
        donnees,
        [
            "ram_moyenne_mib",
            "ram_max_mib"
        ],
        [
            "RAM moyenne",
            "RAM maximale observ\u00e9e"
        ],
        "Consommation RAM globale",
        "RAM (Mio)",
        "08_ram_globale.png"
    )


# ============================================================
# EVOLUTION TEMPORELLE
# ============================================================

def graphique_evolution(
    donnees,
    colonne,
    titre,
    ylabel,
    fichier
):

    fig, ax = plt.subplots(
        figsize=(12, 6)
    )

    for arch in ARCHITECTURES:

        lignes = sorted(
            donnees[arch]["ressources"],
            key=lambda x: int(x["echantillon"])
        )

        temps = [
            float(x["temps_ecoule_secondes"])
            for x in lignes
        ]

        valeurs = [
            float(x[colonne])
            for x in lignes
        ]

        ax.plot(
            temps,
            valeurs,
            color=COULEURS[arch],
            linewidth=1.8,
            marker="o",
            markersize=3,
            label=LABELS[arch]
        )

    ax.set_xlabel(
        "Temps \u00e9coul\u00e9 (s)"
    )

    ax.set_ylabel(ylabel)

    ax.set_title(titre)

    ax.set_ylim(bottom=0)

    ax.legend()

    ax.grid(alpha=0.25)

    sauvegarder(fig, fichier)


# ============================================================
# 09 - EVOLUTION CPU
# ============================================================

def graphique_evolution_cpu(donnees):

    graphique_evolution(
        donnees,
        "cpu_pourcent",
        "\u00c9volution temporelle du CPU",
        "CPU global (%)",
        "09_evolution_cpu.png"
    )


# ============================================================
# 10 - EVOLUTION RAM
# ============================================================

def graphique_evolution_ram(donnees):

    graphique_evolution(
        donnees,
        "ram_mib",
        "\u00c9volution temporelle de la RAM",
        "RAM globale (Mio)",
        "10_evolution_ram.png"
    )


# ============================================================
# 11 - REPARTITION DES RESSOURCES DE B
# ============================================================

def graphique_repartition_b(donnees):

    lignes = {

        ligne["conteneur"]: ligne

        for ligne
        in donnees["B"]["statistiques_conteneurs"]
    }

    conteneurs = [
        "polyglot-mongodb",
        "polyglot-neo4j",
        "polyglot-redis"
    ]

    noms = [
        "MongoDB",
        "Neo4j",
        "Redis"
    ]

    couleurs = [
        "#269B78",
        "#E49A39",
        "#C94B50"
    ]

    cpu = [

        float(
            lignes[c]["cpu_moyen_pourcent"]
        )

        for c in conteneurs
    ]

    ram = [

        float(
            lignes[c]["ram_moyenne_mib"]
        )

        for c in conteneurs
    ]

    fig, ax = plt.subplots(
        figsize=(10, 5)
    )

    ressources = [cpu, ram]

    etiquettes = ["CPU moyen", "RAM moyenne"]

    for i, valeurs in enumerate(ressources):

        total = sum(valeurs)

        if total <= 0:

            raise RuntimeError(
                "Total de ressources invalide."
            )

        gauche = 0

        for j, valeur in enumerate(valeurs):

            pourcentage = valeur / total * 100

            ax.barh(
                i,
                pourcentage,
                left=gauche,
                color=couleurs[j],
                label=noms[j] if i == 0 else None,
                height=0.5
            )

            if pourcentage >= 5:

                ax.text(
                    gauche + pourcentage / 2,
                    i,
                    f"{pourcentage:.1f} %",
                    ha="center",
                    va="center",
                    color="black",
                    fontsize=10
                )

            gauche += pourcentage

    ax.set_yticks(
        [0, 1],
        etiquettes
    )

    ax.set_xlim(0, 100)

    ax.set_xlabel(
        "Part de la consommation totale (%)"
    )

    ax.set_title(
        "R\u00e9partition des ressources "
        "de l'architecture B"
    )

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.15),
        ncol=3
    )

    sauvegarder(
        fig,
        "11_repartition_ressources_B.png"
    )


# ============================================================
# DEBIT ET EFFICACITE
# ============================================================

def obtenir_debit(donnees, arch):

    return float(

        donnees[arch]["rapport_ressources"]

        ["charge_travail"]

        ["debit_requetes_seconde"]
    )


def graphique_indicateur(
    valeurs,
    titre,
    ylabel,
    fichier
):

    fig, ax = plt.subplots(
        figsize=(8, 6)
    )

    barres = ax.bar(
        [LABELS[a] for a in ARCHITECTURES],
        valeurs,
        color=[
            COULEURS[a]
            for a in ARCHITECTURES
        ],
        width=0.55
    )

    annoter_barres(ax, barres)

    ax.set_ylabel(ylabel)

    ax.set_title(titre)

    ax.grid(axis="y", alpha=0.25)

    ax.set_axisbelow(True)

    ax.set_ylim(
        0,
        ax.get_ylim()[1] * 1.15
    )

    sauvegarder(fig, fichier)


# ============================================================
# 12 - DEBIT
# ============================================================

def graphique_debit(donnees):

    valeurs = [

        obtenir_debit(donnees, arch)

        for arch in ARCHITECTURES
    ]

    graphique_indicateur(
        valeurs,
        "D\u00e9bit sous charge continue",
        "Requ\u00eates par seconde",
        "12_debit.png"
    )


# ============================================================
# 13 - EFFICACITE CPU ESTIMEE
# ============================================================

def graphique_efficacite_cpu(donnees):

    valeurs = []

    for arch in ARCHITECTURES:

        cpu = float(

            donnees[arch]

            ["statistiques_globales"][0]

            ["cpu_moyen_pourcent"]
        )

        debit = obtenir_debit(
            donnees,
            arch
        )

        if debit <= 0:

            raise RuntimeError(
                "Debit invalide."
            )

        estimation = (
            (cpu / 100) / debit
        ) * 1000

        valeurs.append(estimation)

    graphique_indicateur(
        valeurs,
        "Temps CPU estim\u00e9 par requ\u00eate",
        "Temps CPU estim\u00e9 (ms/requ\u00eate)",
        "13_efficacite_cpu_estimee.png"
    )


# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():

    print("\n" + "=" * 60)

    print("GENERATION DES GRAPHIQUES DEFINITIFS")

    print("=" * 60)

    donnees = charger_donnees()

    verifier_donnees(donnees)

    SORTIE.mkdir(
        parents=True,
        exist_ok=True
    )

    graphique_moyenne(donnees)

    graphique_mediane(donnees)

    graphique_p95(donnees)

    graphique_boxplots(donnees)

    graphique_stabilite(donnees)

    graphique_series(donnees)

    graphique_cpu(donnees)

    graphique_ram(donnees)

    graphique_evolution_cpu(donnees)

    graphique_evolution_ram(donnees)

    graphique_repartition_b(donnees)

    graphique_debit(donnees)

    graphique_efficacite_cpu(donnees)

    fichiers = sorted(
        SORTIE.glob("*.png")
    )

    print("\n" + "=" * 60)

    print("GRAPHIQUES GENERES AVEC SUCCES")

    print("=" * 60)

    print(f"Dossier : {SORTIE}")

    print(
        f"Nombre de fichiers PNG : "
        f"{len(fichiers)}"
    )

    for fichier in fichiers:

        print(f"- {fichier.name}")

    if len(fichiers) != 13:

        raise RuntimeError(
            "13 graphiques attendus. "
            "Verifier le contenu du dossier."
        )

    print("\nGENERATION GRAPHIQUES : PASS")


if __name__ == "__main__":

    main()
