import redis
import json

REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0

KEY_PREFIX = "session:"
SESSION_TOKEN = "af8f8cf0451a9ec71cdde8ca7bfeadd1"


def rechercher_session():
    client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        decode_responses=True
    )

    try:
        client.ping()

        key = KEY_PREFIX + SESSION_TOKEN
        valeur = client.get(key)

        if valeur is None:
            return None

        return json.loads(valeur)

    finally:
        client.close()


def main():
    print("========== EXECUTION Q6 ==========")

    session = rechercher_session()

    print("Token recherche :", SESSION_TOKEN)

    if session is None:
        print("Session introuvable.")
        return

    print("\n========== RESULTAT ==========")
    print(json.dumps(session, ensure_ascii=False, indent=4))

    print("\nQ6 : EXECUTION REUSSIE")


if __name__ == "__main__":
    main()