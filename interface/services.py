from pathlib import Path
import sys
import json
import time
import subprocess
import os
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT / 'data'
RESULTS = ROOT / 'results'
FINAL = RESULTS / 'resultats_definitifs'
FILES = ['etudiants', 'professeurs', 'formations', 'inscriptions', 'enseigne', 'sessions']
CONTAINERS = {'A': {'arango'}, 'B': {'polyglot-mongodb', 'polyglot-neo4j', 'polyglot-redis'}}


def dataset(name):
    if name not in FILES:
        raise ValueError('Collection inconnue')
    return pd.read_json(DATA / f'{name}.jsonl', lines=True)


def parameters():
    return json.loads((ROOT / 'docs/parametres_benchmark.json').read_text(encoding='utf-8'))['parametres']


def docker(*args):
    proc = subprocess.run(['docker', *args], cwd=ROOT, capture_output=True,
                          text=True, encoding='utf-8', errors='replace', timeout=120)
    if proc.returncode:
        raise RuntimeError('Docker : ' + (proc.stderr.strip() or proc.stdout.strip()))
    return proc.stdout


def docker_status():
    return set(docker('ps', '--format', '{{.Names}}').splitlines())


def required_containers(mode):
    if mode == 'AB':
        return CONTAINERS['A'] | CONTAINERS['B']
    if mode not in CONTAINERS:
        raise ValueError('Architecture inconnue')
    return CONTAINERS[mode].copy()


def prepare_environment(mode, timeout=120):
    required = required_containers(mode)
    known = CONTAINERS['A'] | CONTAINERS['B']
    existing = set(docker('ps', '-a', '--format', '{{.Names}}').splitlines())
    missing = required - existing
    if missing:
        raise RuntimeError('Conteneurs absents : ' + ', '.join(sorted(missing)))
    active = docker_status()
    to_stop = (active & known) - required
    if to_stop:
        docker('stop', *sorted(to_stop))
    to_start = required - docker_status()
    if to_start:
        docker('start', *sorted(to_start))
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        try:
            if docker_status() & known != required:
                raise RuntimeError('Les conteneurs requis ne sont pas tous actifs.')
            if 'arango' in required:
                from scripts.arango.queries_a import ClientA
                client = ClientA()
                try:
                    list(client.db.aql.execute('RETURN 1'))
                finally:
                    client.fermer()
            if 'polyglot-mongodb' in required:
                from scripts.polyglot.queries_b import ClientsB
                client = ClientsB()
                client.fermer()
            return
        except Exception as exc:
            last_error = exc
            if type(exc).__name__ in ('AuthError', 'AuthenticationError', 'ModuleNotFoundError'):
                raise RuntimeError('Connexion impossible : ' + type(exc).__name__ + '. Vérifier les identifiants ou dépendances.') from exc
            time.sleep(3)
    raise RuntimeError('Moteurs non disponibles après attente : ' + type(last_error).__name__) from last_error


def run_query(architecture, query, params):
    prepare_environment(architecture)
    if architecture == 'A':
        from scripts.arango.queries_a import ClientA, executer
        client = ClientA()
    elif architecture == 'B':
        from scripts.polyglot.queries_b import ClientsB, executer
        client = ClientsB()
    else:
        raise ValueError('Architecture inconnue')
    try:
        start = time.perf_counter()
        result = executer(client, query, params)
        return result, (time.perf_counter() - start) * 1000
    finally:
        client.fermer()


def historical(kind, filename):
    folders = {
        'latence': ['final_A_20261205_205128', 'final_B_20261205_205324'],
        'ressources': ['ressources_final_A_20261205_210007', 'ressources_final_B_20261205_210405']
    }
    return pd.concat([pd.read_csv(FINAL / folder / filename) for folder in folders[kind]], ignore_index=True)


def launch_test(test, architecture=None):
    if test not in ('validation', 'latence', 'ressources'):
        raise ValueError('Test inconnu')
    if test != 'validation' and architecture not in ('A', 'B'):
        raise ValueError('Architecture inconnue')
    prepare_environment('AB' if test == 'validation' else architecture)
    commands = {
        'validation': ['scripts.validation_finale'],
        'latence': ['scripts.benchmark', '--architecture', architecture, '--mode', 'final'],
        'ressources': ['scripts.benchmark_ressources', '--architecture', architecture]
    }
    return subprocess.run([sys.executable, '-u', '-m', *commands[test]], cwd=ROOT,
                          capture_output=True, text=True, encoding='utf-8', errors='replace',
                          env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})


def campaigns(prefix, filename):
    return sorted({p for base in (FINAL, RESULTS / 'benchmark', RESULTS)
                   for p in base.glob(prefix + '*') if (p / filename).is_file()},
                  key=lambda p: p.name, reverse=True)
