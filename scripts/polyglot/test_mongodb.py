from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=5000)

try:
    client.admin.command("ping")
    print("Connexion MongoDB reussie !")
    print("Version MongoDB :", client.server_info()["version"])
finally:
    client.close()