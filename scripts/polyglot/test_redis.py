from redis import Redis

client = Redis(host="localhost", port=6379, decode_responses=True)

try:
    pong = client.ping()
    if pong:
        print("Connexion Redis reussie !")
        info = client.info(section="server")
        print(f"Version Redis : {info['redis_version']}")
    else:
        print("Echec du ping Redis.")
finally:
    client.close()