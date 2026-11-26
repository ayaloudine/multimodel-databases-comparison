"""
queries_b.py : les six requetes de l'architecture B, sous forme de fonctions.

- Les connexions sont ouvertes UNE seule fois (classe ClientsB) et reutilisees :
  le temps de connexion ne sera donc pas compte dans les mesures.
- Chaque fonction renvoie des donnees Python simples, triees, sans affichage.
- Les parametres viennent de docs/parametres_benchmark.json.
"""
import json

from pymongo import MongoClient
from neo4j import GraphDatabase
from redis import Redis

MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB = "multimodel_db"
NEO4J_URI = "bolt://localhost:7687"
NEO4J_AUTH = ("neo4j", "projet2026")
REDIS_HOST = "localhost"
REDIS_PORT = 6379
SESSION_PREFIX = "session:"


def charger_parametres(chemin="docs/parametres_benchmark.json"):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)["parametres"]


class ClientsB:
    """Ouvre et garde les connexions. On peut n'ouvrir qu'une partie des bases."""

    def __init__(self, bases=("mongo", "neo4j", "redis")):
        self.mongo = self.db = self.neo4j = self.redis = None
        if "mongo" in bases:
            self.mongo = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
            self.mongo.admin.command("ping")
            self.db = self.mongo[MONGO_DB]
        if "neo4j" in bases:
            self.neo4j = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
            self.neo4j.verify_connectivity()
        if "redis" in bases:
            self.redis = Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            self.redis.ping()

    def fermer(self):
        if self.mongo:
            self.mongo.close()
        if self.neo4j:
            self.neo4j.close()
        if self.redis:
            self.redis.close()


def _neo4j(clients, requete, **params):
    with clients.neo4j.session() as session:
        return [r.data() for r in session.run(requete, **params)]


def q1(c, etudiant_id):
    """Q1 : etudiant par identifiant (MongoDB)."""
    return c.db["etudiants"].find_one({"id": etudiant_id}, {"_id": 0})


def q2(c, etudiant_id):
    """Q2 : profil (MongoDB) + formations (Neo4j), assembles en Python."""
    etudiant = c.db["etudiants"].find_one({"id": etudiant_id}, {"_id": 0})
    formations = _neo4j(c, """
        MATCH (e:Etudiant {id: $etudiant_id})-[r:SUIT]->(f:Formation)
        RETURN f.id AS formation_id, f.nom AS nom, f.niveau AS niveau,
               f.duree_semestres AS duree_semestres,
               r.statut AS statut, r.date_inscription AS date_inscription
        ORDER BY f.id
        """, etudiant_id=etudiant_id)
    return {"etudiant": etudiant, "formations": formations}


def q3(c, formation_id):
    """Q3 : etudiants inscrits a une formation (Neo4j)."""
    return _neo4j(c, """
        MATCH (e:Etudiant)-[r:SUIT]->(f:Formation {id: $formation_id})
        RETURN e.id AS etudiant_id, e.nom AS nom, e.prenom AS prenom,
               r.statut AS statut, r.date_inscription AS date_inscription
        ORDER BY e.id
        """, formation_id=formation_id)


def q4(c, professeur_id):
    """Q4 : formations enseignees par un professeur (Neo4j)."""
    return _neo4j(c, """
        MATCH (p:Professeur {id: $professeur_id})-[:ENSEIGNE]->(f:Formation)
        RETURN f.id AS formation_id, f.nom AS nom, f.niveau AS niveau,
               f.duree_semestres AS duree_semestres
        ORDER BY f.id
        """, professeur_id=professeur_id)


def q5(c, professeur_id):
    """Q5 : etudiants des formations d'un professeur, sans doublon (Neo4j)."""
    return _neo4j(c, """
        MATCH (p:Professeur {id: $professeur_id})-[:ENSEIGNE]->(f:Formation)
              <-[:SUIT]-(e:Etudiant)
        RETURN DISTINCT e.id AS etudiant_id, e.nom AS nom, e.prenom AS prenom
        ORDER BY e.id
        """, professeur_id=professeur_id)


def q6(c, token):
    """Q6 : session par token (Redis)."""
    valeur = c.redis.get(SESSION_PREFIX + token)
    return json.loads(valeur) if valeur is not None else None


def executer(c, nom, params):
    """Execute 'Q1'..'Q6' avec les parametres lus dans le fichier JSON."""
    p = params[nom]
    if nom == "Q1":
        return q1(c, p["etudiant_id"])
    if nom == "Q2":
        return q2(c, p["etudiant_id"])
    if nom == "Q3":
        return q3(c, p["formation_id"])
    if nom == "Q4":
        return q4(c, p["professeur_id"])
    if nom == "Q5":
        return q5(c, p["professeur_id"])
    if nom == "Q6":
        return q6(c, p["token"])
    raise ValueError(f"Requete inconnue : {nom}")