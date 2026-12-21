from pathlib import Path
import subprocess, sys, secrets, time
ROOT=Path(__file__).resolve().parents[1]
def run(*args):
    subprocess.run(args,cwd=ROOT,check=True)
def compose(arch,*args):
    run('docker','compose','--env-file','.env','-f',f'docker/{arch}/docker-compose.yml',*args)
def main():
    run('docker','info','--format','{{.ServerVersion}}')
    env=ROOT/'.env'
    if not env.exists():
        env.write_text(f'ARANGO_ROOT_PASSWORD={secrets.token_hex(16)}\nNEO4J_AUTH=neo4j/{secrets.token_hex(16)}\n')
    print('Installation neuve uniquement. Ne pas utiliser sur des bases contenant des donnees personnelles.')
    if input('Confirmer le chargement du dataset de demonstration (oui/non): ').lower()!='oui': return
    for name in ['polyglot_mongodb_data','polyglot_neo4j_data','polyglot_redis_data','4338619d5561362c3c1ccef7ed118d110831d3a6a575fe1a52498e16cbfedd32','325e0e293259c88665b9cbe02c02dd92975ef1fe05c70962209a37198d67cee3']:
        run('docker','volume','create',name)
    for arch, scripts in [('arango',['scripts/arango/load_arango.py']),('polyglot',['scripts/polyglot/import_mongodb.py','scripts/polyglot/import_neo4j.py','scripts/polyglot/import_redis.py'])]:
        compose('polyglot' if arch=='arango' else 'arango','stop')
        compose(arch,'up','-d')
        print('Attente du demarrage des moteurs (60 secondes)...',flush=True); time.sleep(60)
        for script in scripts: run(sys.executable,script)
    print('Chargement termine. Les bases B sont actives. Utiliser les commandes de selection dans le README.')
if __name__=='__main__': main()
