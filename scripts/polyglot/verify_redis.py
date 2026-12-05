import json
from pathlib import Path
from redis import Redis

client = Redis(host="localhost", port=6379, decode_responses=True)
try:
    source = {}
    with Path("data/sessions.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                doc = json.loads(line)
                source[doc["token"]] = doc

    redis_tokens = {k[len("session:"):] for k in client.scan_iter(match="session:*", count=1000)}
    manquants = set(source) - redis_tokens
    en_trop = redis_tokens - set(source)

    print(f"Sessions source   : {len(source)}")
    print(f"Cles Redis        : {len(redis_tokens)}")
    print(f"Manquantes        : {len(manquants)}")
    print(f"En trop           : {len(en_trop)}")

    mismatch = 0
    for token, doc in source.items():
        raw = client.get("session:" + token)
        if raw is None:
            continue
        stored = json.loads(raw)
        expected = {k: v for k, v in doc.items() if k != "token"}
        if stored != expected:
            mismatch += 1
    print(f"Valeurs erronees  : {mismatch}")

    ok = not manquants and not en_trop and mismatch == 0
    print("Verification Redis : OK !" if ok else "Verification Redis : PROBLEME")
finally:
    client.close()