
"""
Generation des graphiques de complexite A/B.
Utilise les resultats de l'analyse statique.
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

SOURCE = (
    BASE_DIR
    / "results"
    / "complexite"
    / "complexite_synthese.csv"
)

SORTIE = (
    BASE_DIR
    / "results"
    / "graphiques_definitifs"
)

ARCHITECTURES = ["A", "B"]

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
# CHARGEMENT DES RESULTATS
# ============================================================

def charger_donnees():

    if not SOURCE.is_file():

        raise FileNotFoundError(
            f"Fichier absent : {SOURCE}"
        )

    with SOURCE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as fichier:

        lignes = list(csv.DictReader(fichier))

    if len(lignes) != 2:

        raise RuntimeError(
            "Deux architectures attendues."
        )

    donnees = {
        ligne["architecture"]: ligne
        for ligne in lignes
    }

    if set(donnees) != {"A", "B"}:

        raise RuntimeError(
            "Architectures A et B attendues."
        )

    for arch in ARCHITECTURES:

        ligne = donnees[arch]

        total = int(ligne["lignes_code"])

        somme = sum(
            int(ligne[colonne])
            for colonne in (
                "lignes_code_chargement",
                "lignes_code_requetes",
                "lignes_code_exportation"
            )
        )

        if total != somme:

            raise RuntimeError(
                f"Total incoherent : {arch}"
            )

        if total <= 0:

            raise RuntimeError(
                f"Nombre de lignes invalide : {arch}"
            )

        print(
            f"Architecture {arch} : "
            f"{total} lignes de code - PASS"
        )

    return donnees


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
        fmt="%d",
        padding=4,
        fontsize=11
    )


def graphique_comparatif(
    donnees,
    colonnes,
    etiquettes,
    titre,
    ylabel,
    fichier
):

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    x = np.arange(len(colonnes))

    largeur = 0.36

    for i, arch in enumerate(ARCHITECTURES):

        valeurs = [
            int(donnees[arch][colonne])
            for colonne in colonnes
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

    ax.grid(
        axis="y",
        alpha=0.25
    )

    ax.set_axisbelow(True)

    ax.set_ylim(
        0,
        ax.get_ylim()[1] * 1.20
    )

    sauvegarder(fig, fichier)


# ============================================================
# 14 - COMPLEXITE DU CODE TOTAL
# ============================================================

def graphique_code_total(donnees):

    graphique_comparatif(
        donnees,
        [
            "lignes_totales",
            "lignes_code"
        ],
        [
            "Lignes totales",
            "Lignes de code"
        ],
        "Comparaison de la taille du code source",
        "Nombre de lignes",
        "14_complexite_code_total.png"
    )


# ============================================================
# 15 - COMPLEXITE PAR CATEGORIE
# ============================================================

def graphique_categories(donnees):

    graphique_comparatif(
        donnees,
        [
            "lignes_code_chargement",
            "lignes_code_requetes",
            "lignes_code_exportation"
        ],
        [
            "Chargement",
            "Requ\u00eates",
            "Exportation"
        ],
        "Taille du code par cat\u00e9gorie",
        "Nombre de lignes de code",
        "15_complexite_code_categories.png"
    )


# ============================================================
# 16 - COMPLEXITE ARCHITECTURALE
# ============================================================

def graphique_architecture(donnees):

    graphique_comparatif(
        donnees,
        [
            "nombre_sgbd",
            "nombre_conteneurs",
            "nombre_pilotes_sgbd"
        ],
        [
            "SGBD",
            "Conteneurs Docker",
            "Pilotes Python"
        ],
        "Comparaison de la complexit\u00e9 architecturale",
        "Nombre de composants",
        "16_complexite_architecturale.png"
    )


# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():

    print("=" * 60)

    print("GENERATION DES GRAPHIQUES DE COMPLEXITE")

    print("=" * 60)

    donnees = charger_donnees()

    SORTIE.mkdir(
        parents=True,
        exist_ok=True
    )

    graphique_code_total(donnees)

    graphique_categories(donnees)

    graphique_architecture(donnees)

    fichiers_attendus = [
        "14_complexite_code_total.png",
        "15_complexite_code_categories.png",
        "16_complexite_architecturale.png"
    ]

    for nom in fichiers_attendus:

        chemin = SORTIE / nom

        if not chemin.is_file():

            raise RuntimeError(
                f"Graphique absent : {nom}"
            )

        if chemin.stat().st_size == 0:

            raise RuntimeError(
                f"Graphique vide : {nom}"
            )

    fichiers = sorted(
        SORTIE.glob("*.png")
    )

    print("\n" + "=" * 60)

    print("GRAPHIQUES DE COMPLEXITE GENERES")

    print("=" * 60)

    print(f"Dossier : {SORTIE}")

    print("Nouveaux graphiques : 3")

    print(
        f"Nombre total de graphiques : "
        f"{len(fichiers)}"
    )

    for nom in fichiers_attendus:

        print(f"- {nom}")

    print("\nGRAPHIQUES COMPLEXITE : PASS")


if __name__ == "__main__":

    main()
