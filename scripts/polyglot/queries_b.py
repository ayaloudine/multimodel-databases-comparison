
"""
queries_b.py : les six requetes de l'architecture B.

- Connexions ouvertes une seule fois et reutilisees.
- Resultats normalises selon le format commun A/B.
- Parametres charges depuis docs/parametres_benchmark.json.
- Identifiants charges depuis le fichier .env.
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient
from neo4j import GraphDatabase
from redis import Redis


# ============================================================
# CHEMINS ET CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")

MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB = "multimodel_db"

NEO4J_URI = "bolt://localhost:7687"

# Accepte NEO4J_PASSWORD ou NEO4J_AUTH.
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

NEO4J_AUTH_VALUE = os.getenv("NEO4J_AUTH")

if NEO4J_AUTH_VALUE:
    if "/" in NEO4J_AUTH_VALUE:
        NEO4J_USER, _, NEO4J_PASSWORD = NEO4J_AUTH_VALUE.partition("/")
    elif ":" in NEO4J_AUTH_VALUE:
        NEO4J_USER, _, NEO4J_PASSWORD = NEO4J_AUTH_VALUE.partition(":")
    else:
        NEO4J_PASSWORD = NEO4J_AUTH_VALUE

if not NEO4J_USER or not NEO4J_PASSWORD:
    raise RuntimeError(
        "Identifiants Neo4j absents : verifiez NEO4J_PASSWORD "
        "ou NEO4J_AUTH dans le fichier .env."
    )

NEO4J_AUTH = (NEO4J_USER, NEO4J_PASSWORD)

REDIS_HOST = "localhost"
REDIS_PORT = 6379
SESSION_PREFIX = "session:"


# ============================================================
# PARAMETRES DU BENCHMARK
# ============================================================

def charger_parametres(
    chemin=BASE_DIR / "docs" / "parametres_benchmark.json"
):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)["parametres"]


# ============================================================
# CONNEXIONS AUX BASES
# ============================================================

class ClientsB:

    def __init__(self, bases=("mongo", "neo4j", "redis")):

        self.mongo = None
        self.db = None
        self.neo4j = None
        self.redis = None

        try:
            if "mongo" in bases:
                self.mongo = MongoClient(
                    MONGO_URI,
                    serverSelectionTimeoutMS=5000
                )
                self.mongo.admin.command("ping")
                self.db = self.mongo[MONGO_DB]

            if "neo4j" in bases:
                self.neo4j = GraphDatabase.driver(
                    NEO4J_URI,
                    auth=NEO4J_AUTH
                )
                self.neo4j.verify_connectivity()

            if "redis" in bases:
                self.redis = Redis(
                    host=REDIS_HOST,
                    port=REDIS_PORT,
                    decode_responses=True
                )
                self.redis.ping()

        except Exception:
            self.fermer()
            raise

    def fermer(self):

        if self.mongo is not None:
            self.mongo.close()
            self.mongo = None

        if self.neo4j is not None:
            self.neo4j.close()
            self.neo4j = None

        if self.redis is not None:
            self.redis.close()
            self.redis = None


# ============================================================
# OUTIL NEO4J
# ============================================================

def _neo4j(clients, requete, **params):

    with clients.neo4j.session() as session:
        return [
            resultat.data()
            for resultat in session.run(requete, **params)
        ]


# ============================================================
# Q1 : ETUDIANT PAR IDENTIFIANT
# ============================================================

def q1(c, etudiant_id):

    document = c.db["etudiants"].find_one(
        {"id": etudiant_id},
        {"_id": 0}
    )

    if document is None:
        return None

    return {
        "id": document["id"],
        "nom": document["nom"],
        "prenom": document["prenom"],
        "email": document["email"],
        "date_naissance": document["date_naissance"],
        "ville": document["ville"],
        "annee_inscription": document["annee_inscription"]
    }


# ============================================================
# Q2 : PROFIL ET FORMATIONS D'UN ETUDIANT
# ============================================================

def q2(c, etudiant_id):

    document = c.db["etudiants"].find_one(
        {"id": etudiant_id},
        {"_id": 0}
    )

    if document is None:
        return None

    etudiant = {
        "id": document["id"],
        "nom": document["nom"],
        "prenom": document["prenom"],
        "email": document["email"],
        "date_naissance": document["date_naissance"],
        "ville": document["ville"],
        "annee_inscription": document["annee_inscription"]
    }

    formations = _neo4j(
        c,
        """
        MATCH (e:Etudiant {id: $etudiant_id})
              -[r:SUIT]->(f:Formation)

        RETURN
            f.id AS formation_id,
            f.nom AS nom,
            f.niveau AS niveau,
            f.duree_semestres AS duree_semestres,
            r.date_inscription AS date_inscription,
            r.statut AS statut

        ORDER BY f.id, r.date_inscription, r.statut
        """,
        etudiant_id=etudiant_id
    )

    return {
        "etudiant": etudiant,
        "formations": formations
    }


# ============================================================
# Q3 : ETUDIANTS INSCRITS A UNE FORMATION
# ============================================================

def q3(c, formation_id):

    return _neo4j(
        c,
        """
        MATCH (e:Etudiant)
              -[r:SUIT]->(f:Formation {id: $formation_id})

        RETURN
            e.id AS etudiant_id,
            e.nom AS nom,
            e.prenom AS prenom,
            r.date_inscription AS date_inscription,
            r.statut AS statut

        ORDER BY e.id, r.date_inscription, r.statut
        """,
        formation_id=formation_id
    )


# ============================================================
# Q4 : FORMATIONS ENSEIGNEES PAR UN PROFESSEUR
# ============================================================

def q4(c, professeur_id):

    return _neo4j(
        c,
        """
        MATCH (p:Professeur {id: $professeur_id})
              -[:ENSEIGNE]->(f:Formation)

        RETURN
            f.id AS formation_id,
            f.nom AS nom,
            f.niveau AS niveau,
            f.duree_semestres AS duree_semestres

        ORDER BY f.id
        """,
        professeur_id=professeur_id
    )


# ============================================================
# Q5 : ETUDIANTS DES FORMATIONS D'UN PROFESSEUR
# ============================================================

def q5(c, professeur_id):

    return _neo4j(
        c,
        """
        MATCH (p:Professeur {id: $professeur_id})
              -[:ENSEIGNE]->(f:Formation)
              <-[:SUIT]-(e:Etudiant)

        RETURN DISTINCT
            e.id AS etudiant_id,
            e.nom AS nom,
            e.prenom AS prenom

        ORDER BY e.id
        """,
        professeur_id=professeur_id
    )


# ============================================================
# Q6 : SESSION PAR TOKEN
# ============================================================

def q6(c, token):

    valeur = c.redis.get(SESSION_PREFIX + token)

    if valeur is None:
        return None

    session = json.loads(valeur)

    return {
        "etudiant_id": session["etudiant_id"],
        "appareil": session["appareil"],
        "ip": session["ip"],
        "cree_le": session["cree_le"],
        "expire_le": session["expire_le"]
    }


# ============================================================
# EXECUTION DES REQUETES
# ============================================================

def executer(c, nom, params):

    p = params[nom]

    if nom == "Q1":
        return q1(c, p["etudiant_id"])

    elif nom == "Q2":
        return q2(c, p["etudiant_id"])

    elif nom == "Q3":
        return q3(c, p["formation_id"])

    elif nom == "Q4":
        return q4(c, p["professeur_id"])

    elif nom == "Q5":
        return q5(c, p["professeur_id"])

    elif nom == "Q6":
        return q6(c, p["token"])

    else:
        raise ValueError(f"Requete inconnue : {nom}")
