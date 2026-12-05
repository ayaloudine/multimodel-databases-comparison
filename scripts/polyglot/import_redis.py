import json
from pathlib import Path
from redis import Redis

DATA_DIR = Path("data")
REDIS_HOST = "localhost"
REDIS_PORT = 6379
KEY_PREFIX = "session:"

def read_jsonl(file_path):
    documents = []
    with file_path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                documents.append(json.loads(line))
    return documents

def main():
    client = Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    try:
        client.ping()
        print("Connexion Redis reussie !")

        documents = read_jsonl(DATA_DIR / "sessions.jsonl")
        print(f"Sessions a importer : {len(documents)}")

        pipe = client.pipeline()
        for doc in documents:
            key = KEY_PREFIX + doc["token"]
            valeur = {k: v for k, v in doc.items() if k != "token"}
            pipe.set(key, json.dumps(valeur, ensure_ascii=False))
        pipe.execute()

        count = sum(1 for _ in client.scan_iter(match=KEY_PREFIX + "*", count=1000))
        print(f"Sessions importees : {count}")

        sample = documents[0]
        stored = client.get(KEY_PREFIX + sample["token"])
        print(f"Token exemple : {sample['token']}")
        print(f"Valeur stockee : {stored[:100]}...")

        print("Importation Redis terminee avec succes !")
    finally:
        client.close()

if __name__ == "__main__":
    main()