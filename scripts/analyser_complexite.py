
"""
Analyse comparative de la complexite A/B.

Mesure statique des fichiers sources definitifs.
Aucune connexion aux bases de donnees.
"""

import ast
import csv
import io
import json
import tokenize

from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parents[1]

SORTIE = BASE_DIR / "results" / "complexite"


FICHIERS = {
    "A": {
        "chargement": [
            "scripts/arango/load_arango.py"
        ],
        "requetes": [
            "scripts/arango/queries_a.py",
            *[
                f"scripts/arango/queries/Q{i}.aql"
                for i in range(1, 7)
            ]
        ],
        "exportation": [
            "scripts/arango/export_resultats_A.py"
        ]
    },
    "B": {
        "chargement": [
            "scripts/polyglot/import_mongodb.py",
            "scripts/polyglot/import_neo4j.py",
            "scripts/polyglot/import_redis.py"
        ],
        "requetes": [
            "scripts/polyglot/queries_b.py"
        ],
        "exportation": [
            "scripts/polyglot/export_resultats_B.py"
        ]
    }
}


DEPENDANCES_SGBD = {
    "A": ["arango"],
    "B": ["pymongo", "neo4j", "redis"]
}


def analyser_python(texte):

    arbre = ast.parse(texte)

    docstrings = set()

    for noeud in ast.walk(arbre):

        if isinstance(
            noeud,
            (
                ast.Module,
                ast.ClassDef,
                ast.FunctionDef,
                ast.AsyncFunctionDef
            )
        ):

            if noeud.body:

                premier = noeud.body[0]

                if (
                    isinstance(premier, ast.Expr)
                    and isinstance(
                        premier.value, ast.Constant
                    )
                    and isinstance(
                        premier.value.value, str
                    )
                ):

                    docstrings.update(
                        range(
                            premier.lineno,
                            premier.end_lineno + 1
                        )
                    )

    lignes_code = set()

    commentaires = set()

    types_ignores = {
        tokenize.ENCODING,
        tokenize.ENDMARKER,
        tokenize.NEWLINE,
        tokenize.NL,
        tokenize.INDENT,
        tokenize.DEDENT
    }

    for token in tokenize.generate_tokens(
        io.StringIO(texte).readline
    ):

        if token.type == tokenize.COMMENT:

            commentaires.add(token.start[0])

        elif token.type not in types_ignores:

            lignes_code.update(
                range(
                    token.start[0],
                    token.end[0] + 1
                )
            )

    lignes_code -= docstrings

    commentaires_seuls = (
        commentaires - lignes_code
    )

    fonctions = sum(
        isinstance(
            n,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        )
        for n in ast.walk(arbre)
    )

    classes = sum(
        isinstance(n, ast.ClassDef)
        for n in ast.walk(arbre)
    )

    imports = set()

    for noeud in ast.walk(arbre):

        if isinstance(noeud, ast.Import):

            for alias in noeud.names:

                imports.add(
                    alias.name.split(".")[0]
                )

        elif isinstance(noeud, ast.ImportFrom):

            if noeud.module and noeud.level == 0:

                imports.add(
                    noeud.module.split(".")[0]
                )

    return {
        "lignes_code": len(lignes_code),
        "lignes_commentaires": len(
            commentaires_seuls
        ),
        "lignes_docstrings": len(docstrings),
        "fonctions_python": fonctions,
        "classes_python": classes,
        "imports": sorted(imports)
    }


def analyser_aql(texte):

    lignes_code = set()

    commentaires = set()

    dans_commentaire = False

    for numero, ligne in enumerate(
        texte.splitlines(), start=1
    ):

        i = 0
        citation = None
        contient_code = False
        contient_commentaire = False

        while i < len(ligne):

            if dans_commentaire:

                contient_commentaire = True

                if ligne[i:i + 2] == "*/":

                    dans_commentaire = False
                    i += 2

                else:

                    i += 1

                continue

            caractere = ligne[i]

            if citation:

                contient_code = True

                if caractere == "\\":

                    i += 2
                    continue

                if caractere == citation:

                    citation = None

            elif ligne[i:i + 2] == "//":

                contient_commentaire = True
                break

            elif ligne[i:i + 2] == "/*":

                contient_commentaire = True
                dans_commentaire = True
                i += 2
                continue

            elif caractere in ("'", '"', "`"):

                citation = caractere
                contient_code = True

            elif not caractere.isspace():

                contient_code = True

            i += 1

        if contient_code:

            lignes_code.add(numero)

        elif contient_commentaire:

            commentaires.add(numero)

    return {
        "lignes_code": len(lignes_code),
        "lignes_commentaires": len(commentaires),
        "lignes_docstrings": 0,
        "fonctions_python": 0,
        "classes_python": 0,
        "imports": []
    }


def analyser_fichier(
    architecture,
    categorie,
    chemin_relatif
):

    chemin = BASE_DIR / chemin_relatif

    if not chemin.is_file():

        raise FileNotFoundError(
            f"Fichier absent : {chemin}"
        )

    texte = chemin.read_text(
        encoding="utf-8-sig"
    )

    lignes = texte.splitlines()

    if chemin.suffix == ".py":

        resultat = analyser_python(texte)

        langage = "Python"

    elif chemin.suffix == ".aql":

        resultat = analyser_aql(texte)

        langage = "AQL"

    else:

        raise ValueError(
            f"Langage non gere : {chemin}"
        )

    return {
        "architecture": architecture,
        "categorie": categorie,
        "fichier": chemin_relatif,
        "langage": langage,
        "lignes_totales": len(lignes),
        "lignes_vides": sum(
            not ligne.strip()
            for ligne in lignes
        ),
        "lignes_code": resultat["lignes_code"],
        "lignes_commentaires": resultat[
            "lignes_commentaires"
        ],
        "lignes_docstrings": resultat[
            "lignes_docstrings"
        ],
        "fonctions_python": resultat[
            "fonctions_python"
        ],
        "classes_python": resultat[
            "classes_python"
        ],
        "taille_octets": chemin.stat().st_size,
        "imports": resultat["imports"]
    }


def calculer_synthese(mesures):

    synthese = []

    for arch in ("A", "B"):

        lignes = [
            x for x in mesures
            if x["architecture"] == arch
        ]

        resultat = {
            "architecture": arch,
            "nombre_sgbd": 1 if arch == "A" else 3,
            "nombre_conteneurs": (
                1 if arch == "A" else 3
            ),
            "nombre_pilotes_sgbd": len(
                DEPENDANCES_SGBD[arch]
            ),
            "nombre_fichiers": len(lignes),
            "fichiers_python": sum(
                x["langage"] == "Python"
                for x in lignes
            ),
            "fichiers_aql": sum(
                x["langage"] == "AQL"
                for x in lignes
            ),
            "lignes_totales": sum(
                x["lignes_totales"]
                for x in lignes
            ),
            "lignes_code": sum(
                x["lignes_code"]
                for x in lignes
            ),
            "lignes_commentaires": sum(
                x["lignes_commentaires"]
                for x in lignes
            ),
            "lignes_docstrings": sum(
                x["lignes_docstrings"]
                for x in lignes
            ),
            "fonctions_python": sum(
                x["fonctions_python"]
                for x in lignes
            ),
            "classes_python": sum(
                x["classes_python"]
                for x in lignes
            )
        }

        for categorie in (
            "chargement",
            "requetes",
            "exportation"
        ):

            resultat[
                f"lignes_code_{categorie}"
            ] = sum(
                x["lignes_code"]
                for x in lignes
                if x["categorie"] == categorie
            )

        synthese.append(resultat)

    return synthese


def exporter_csv(chemin, lignes):

    with chemin.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as fichier:

        writer = csv.DictWriter(
            fichier,
            fieldnames=list(lignes[0].keys())
        )

        writer.writeheader()

        writer.writerows(lignes)


def main():

    print("=" * 60)

    print("ANALYSE DE COMPLEXITE A/B")

    print("=" * 60)

    mesures = []

    for arch, categories in FICHIERS.items():

        print(f"\nArchitecture {arch}")

        for categorie, fichiers in categories.items():

            for chemin in fichiers:

                resultat = analyser_fichier(
                    arch,
                    categorie,
                    chemin
                )

                mesures.append(resultat)

                print(
                    f"{chemin} | "
                    f"Total : "
                    f"{resultat['lignes_totales']} | "
                    f"Code : "
                    f"{resultat['lignes_code']}"
                )

    synthese = calculer_synthese(mesures)

    SORTIE.mkdir(
        parents=True,
        exist_ok=True
    )

    mesures_csv = [
        {
            **x,
            "imports": ", ".join(x["imports"])
        }
        for x in mesures
    ]

    exporter_csv(
        SORTIE / "complexite_fichiers.csv",
        mesures_csv
    )

    exporter_csv(
        SORTIE / "complexite_synthese.csv",
        synthese
    )

    rapport = {
        "date_execution": (
            datetime.now().astimezone().isoformat()
        ),
        "methode": {
            "type": "Analyse statique",
            "perimetre": (
                "Chargement, requetes, exportation"
            ),
            "lignes_code": (
                "Lignes physiques contenant du code, "
                "hors commentaires seuls et "
                "docstrings Python"
            ),
            "exclusions": [
                "Tests",
                "Anciens scripts de requetes",
                "Caches Python",
                "Benchmarks communs",
                "Validation commune",
                "Generation des graphiques"
            ],
            "limites": [
                "Le nombre de lignes depend du style",
                "Python et AQL ne sont pas equivalents",
                "Les requetes integrees dans Python "
                "sont comptees dans le code Python",
                "Les fonctions et classes concernent "
                "uniquement Python"
            ]
        },
        "dependances_sgbd": DEPENDANCES_SGBD,
        "fichiers": mesures,
        "synthese": synthese
    }

    with (
        SORTIE / "rapport_complexite.json"
    ).open("w", encoding="utf-8") as fichier:

        json.dump(
            rapport,
            fichier,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 60)

    print("SYNTHESE COMPARATIVE")

    print("=" * 60)

    for resultat in synthese:

        print(
            f"\nArchitecture "
            f"{resultat['architecture']}"
        )

        for cle, valeur in resultat.items():

            if cle != "architecture":

                print(f"{cle} : {valeur}")

    print("\nFICHIERS GENERES :")

    for fichier in sorted(SORTIE.iterdir()):

        print(fichier)

    print("\nANALYSE COMPLEXITE : PASS")


if __name__ == "__main__":

    main()
