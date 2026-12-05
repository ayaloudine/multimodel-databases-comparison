"""
Execution des six requetes AQL de l'architecture A.
Chargement des requetes avant le chronometrage.
"""

import json
import os
from pathlib import Path

from arango import ArangoClient
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]
QUERIES_DIR = BASE_DIR / "scripts" / "arango" / "queries"

load_dotenv(BASE_DIR / ".env")

PASSWORD = os.getenv("ARANGO_ROOT_PASSWORD")

if not PASSWORD:
    raise RuntimeError(
        "ARANGO_ROOT_PASSWORD absente du fichier .env"
    )


def charger_parametres():
    chemin = BASE_DIR / "docs" / "parametres_benchmark.json"

    with chemin.open("r", encoding="utf-8") as f:
        return json.load(f)["parametres"]


class ClientA:

    def __init__(self):

        # Chargement des six requetes avant le benchmark
        self.requetes = {}

        for i in range(1, 7):

            nom = f"Q{i}"
            chemin = QUERIES_DIR / f"{nom}.aql"

            if not chemin.exists():
                raise FileNotFoundError(
                    f"Requete introuvable : {chemin}"
                )

            self.requetes[nom] = chemin.read_text(
                encoding="utf-8"
            )

        self.client = ArangoClient(
            hosts="http://localhost:8529"
        )

        self.db = self.client.db(
            "univ",
            username="root",
            password=PASSWORD
        )

    def fermer(self):
        self.client.close()


def executer(client, nom, params):

    if nom not in client.requetes:
        raise ValueError(f"Requete inconnue : {nom}")

    # Lecture depuis la memoire
    requete = client.requetes[nom]

    variables = {
        k: v
        for k, v in params[nom].items()
        if k != "description"
    }

    curseur = client.db.aql.execute(
        requete,
        bind_vars=variables
    )

    resultats = list(curseur)

    if nom in {"Q1", "Q2", "Q6"}:
        return resultats[0] if resultats else None

    return resultats