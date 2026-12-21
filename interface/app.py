
import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import plotly.express as px
from pyvis.network import Network
from services import ROOT, RESULTS, FINAL, FILES, dataset, parameters, run_query, historical

st.set_page_config(page_title='MultiDB Nexus', page_icon='◈', layout='wide')

css = (ROOT / 'interface/style.css').read_text(encoding='utf-8')
st.markdown(f'<style>{css}</style>', unsafe_allow_html=True)

st.markdown('''<style>
[data-testid="stGraphVizChart"] svg,
[data-testid="stGraphVizChart"] img,
.stGraphVizChart svg,
.stGraphVizChart img {
    max-height: 400px !important;
    max-width: 100% !important;
    width: auto;
    height: auto;
    object-fit: contain;
}
[data-testid="stMainBlockContainer"] h1 {
    font-size: 32px !important; line-height: 1.2; letter-spacing: -0.5px;
}
[data-testid="stMainBlockContainer"] h2,
[data-testid="stMainBlockContainer"] h3 {
    font-size: 22px !important; line-height: 1.35;
}
[data-testid="stMainBlockContainer"] {max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem;}
[data-testid="stMainBlockContainer"] p, [data-testid="stWidgetLabel"] p {font-size: 15px; line-height: 1.55;}
[data-testid="stCaptionContainer"] p {font-size: 13px; color: #aabbd0;}
[data-testid="stMetricValue"] {font-size: 30px; font-weight: 650;}
[data-testid="stMetricLabel"] p {font-size: 14px;}
[data-testid="stMetric"] {min-height: 100px;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {font-size: 14px;}
[data-testid="stSidebar"] h1 {font-size: 24px !important;}
.stButton button, .stDownloadButton button {min-height: 44px; font-size: 14px; font-weight: 600;}
[data-testid="stExpander"] {border: 1px solid #293b50; border-radius: 12px;}
[data-baseweb="tab-list"] {gap: 12px; flex-wrap: wrap;}
[data-baseweb="tab"] {font-size: 15px; font-weight: 600; min-height: 48px;}
[data-testid="stDataFrame"] {border: 1px solid #293b50; border-radius: 10px;}
</style>''', unsafe_allow_html=True)

COLORS = {
    'A': '#22D3EE',
    'B': '#A78BFA'
}


@st.cache_data
def read_data(name):
    return dataset(name)


@st.cache_data
def read_history(kind, filename):
    return historical(kind, filename)


# Chaque graphique reçoit une clé Streamlit unique.
def chart(df, x, y, title, key):
    fig = px.bar(
        df,
        x=x,
        y=y,
        color='architecture',
        barmode='group',
        color_discrete_map=COLORS,
        title=title,
        template='plotly_dark'
    )

    fig.update_layout(
        height=320,
        font=dict(family="Arial, sans-serif", size=13, color="#E2E8F0"),
        title_font=dict(size=16),
        legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"),
        margin=dict(l=35, r=20, t=55, b=40),
        paper_bgcolor='#101A2C',
        plot_bgcolor='#101A2C'
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        key=key
    )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title('◈ MULTIDB NEXUS')
st.sidebar.caption('Database Research Platform')

page = st.sidebar.radio(
    'Navigation',
    [
        'Dashboard',
        'Architectures',
        'Query Lab',
        'Data Explorer',
        'Benchmark Lab'
    ],
    key='navigation_page'
)

st.sidebar.caption('A : ArangoDB | B : Polyglotte')


# --------------------------------------------------
# PILOTAGE DOCKER
# --------------------------------------------------

with st.sidebar.expander('Pilotage Docker'):

    import subprocess

    if not (ROOT / '.env').exists():

        st.info(
            'Pour les tests réels, lancer preparer_bases.bat '
            'sur une installation neuve.'
        )

    else:

        action = st.selectbox(
            'Mode',
            [
                'A uniquement',
                'B uniquement',
                'A et B (validation)',
                'Arrêter les deux'
            ],
            key='docker_mode'
        )

        if st.button(
            'Appliquer le mode Docker',
            key='apply_docker_mode'
        ):

            try:

                for folder, active in [
                    (
                        'arango',
                        action in [
                            'A uniquement',
                            'A et B (validation)'
                        ]
                    ),
                    (
                        'polyglot',
                        action in [
                            'B uniquement',
                            'A et B (validation)'
                        ]
                    )
                ]:

                    if not active:

                        subprocess.run(
                            [
                                'docker',
                                'compose',
                                '--env-file',
                                '.env',
                                '-f',
                                f'docker/{folder}/docker-compose.yml',
                                'stop'
                            ],
                            cwd=ROOT,
                            check=True,
                            capture_output=True
                        )

                for folder, active in [
                    (
                        'arango',
                        action in [
                            'A uniquement',
                            'A et B (validation)'
                        ]
                    ),
                    (
                        'polyglot',
                        action in [
                            'B uniquement',
                            'A et B (validation)'
                        ]
                    )
                ]:

                    if active:

                        subprocess.run(
                            [
                                'docker',
                                'compose',
                                '--env-file',
                                '.env',
                                '-f',
                                f'docker/{folder}/docker-compose.yml',
                                'up',
                                '-d'
                            ],
                            cwd=ROOT,
                            check=True,
                            capture_output=True
                        )

                st.success(
                    'Commande terminée. Attendre que les moteurs soient prêts.'
                )

            except Exception as exc:

                st.error(f'Docker : {exc}')

        if st.button(
            'Vérifier les conteneurs',
            key='check_docker_containers'
        ):

            try:

                status = subprocess.run(
                    [
                        'docker',
                        'ps',
                        '--format',
                        '{{.Names}} : {{.Status}}'
                    ],
                    cwd=ROOT,
                    check=True,
                    capture_output=True,
                    text=True
                )

                st.code(
                    status.stdout or 'Aucun conteneur actif'
                )

            except Exception as exc:

                st.error(str(exc))


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if page == 'Dashboard':

    st.title('Vue d’ensemble')

    for col, name in zip(st.columns(4), FILES[:4]):
        col.metric(
            name.capitalize(),
            len(read_data(name))
        )

    a, b = st.columns(2)

    a.info('Architecture A — ArangoDB')
    b.info('Architecture B — MongoDB + Neo4j + Redis')

    st.caption('Campagne officielle du 05/12/2026')

    stats = read_history(
        'latence',
        'statistiques.csv'
    )

    chart(
        stats,
        'requete',
        'moyenne_ms',
        'Latence moyenne (ms)',
        key='dashboard_latency'
    )

    res = read_history(
        'ressources',
        'statistiques_globales.csv'
    )

    chart(
        res,
        'architecture',
        'ram_moyenne_mib',
        'RAM moyenne (MiB)',
        key='dashboard_ram'
    )

    chart(
        res,
        'architecture',
        'cpu_moyen_pourcent',
        'CPU moyen (%)',
        key='dashboard_cpu'
    )


# --------------------------------------------------
# ARCHITECTURES
# --------------------------------------------------

elif page == 'Architectures':
    st.markdown('''<style>
    .nx-arch-head {padding:20px 24px; border:1px solid #33465e; border-radius:16px; background:linear-gradient(120deg,#14263b,#181a32); margin-bottom:12px;}
    .nx-arch-head h1 {margin:0; color:#e2e8f0 !important;}
    .nx-arch-head p {color:#aabbd0; margin:8px 0 0;}
    .nx-arch-label {font-size:12px; font-weight:700; letter-spacing:1.5px; margin-bottom:6px;}
    .nx-arch-card {padding:12px 15px; border-left:3px solid var(--accent); background:#142033; border-radius:8px;}
    .nx-arch-card strong {font-size:18px; color:#e2e8f0;}
    .nx-arch-card p {margin:4px 0; color:#aabbd0; font-size:13px !important;}
    [data-testid="stGraphVizChart"] {background:#101a2c; border-radius:12px; padding:8px; overflow:auto;}
    [data-testid="stGraphVizChart"] svg {max-height:480px !important; max-width:100% !important;}
    </style>''', unsafe_allow_html=True)
    st.markdown('''<div class="nx-arch-head"><div class="nx-arch-label" style="color:#67e8f9">SYSTEM DESIGN / 01</div><h1>Architecture Explorer</h1><p>Deux stratégies de stockage · Un même dataset · Six requêtes communes</p></div>''', unsafe_allow_html=True)

    dot_a = r'''
    digraph A {
      graph [rankdir=TB, bgcolor="#101A2C", pad=0.22, nodesep=0.24, ranksep=0.48, fontname="Arial"];
      node [shape=box, style="rounded,filled", fillcolor="#17283D", color="#22D3EE", fontcolor="#E2E8F0", fontname="Arial", fontsize=13, margin="0.18,0.13", penwidth=1.4];
      edge [color="#67E8F9", fontcolor="#CBD5E1", fontname="Arial", fontsize=11, arrowsize=0.65];
      app [label="MultiDB Nexus\nStreamlit / Python", fillcolor="#24354A", color="#64748B"];
      client [label="Client ArangoDB\nQ1 - Q6"];
      engine [label="ArangoDB\nAQL | HTTP 8529\nDocker : 2 GiB / 1 CPU", shape=cylinder, fillcolor="#164E63", penwidth=2];
      docs [label="Documents\nEtudiants\nProfesseurs\nFormations"];
      edges [label="Graphe\ninscrit_a\nenseigne"];
      sessions [label="Sessions\nDocuments par _key"];
      app -> client [dir=both]; client -> engine [dir=both, label="AQL / HTTP"];
      engine -> docs [dir=none]; engine -> edges [dir=none]; engine -> sessions [dir=none];
      {rank=same; docs; edges; sessions;}
    }
    '''
    dot_b = r'''
    digraph B {
      graph [rankdir=TB, bgcolor="#101A2C", pad=0.22, nodesep=0.24, ranksep=0.48];
      node [shape=box, style="rounded,filled", fillcolor="#25203E", color="#A78BFA", fontcolor="#E2E8F0", fontname="Arial", fontsize=13, margin="0.16,0.13", penwidth=1.4];
      edge [color="#A78BFA", fontcolor="#CBD5E1", fontname="Arial", fontsize=11, arrowsize=0.65];
      app [label="MultiDB Nexus\nStreamlit / Python", fillcolor="#24354A", color="#64748B"];
      orchestration [label="Orchestration Python\nRoutage Q1 - Q6 | Assemblage Q2"];
      mongo [label="MongoDB\n27017 | 768 MiB", shape=cylinder, color="#34D399", fillcolor="#12372F"];
      neo [label="Neo4j\n7687 | 1024 MiB", shape=cylinder, color="#60A5FA", fillcolor="#173451"];
      redis [label="Redis\n6379 | 256 MiB", shape=cylinder, color="#FB7185", fillcolor="#402332"];
      docs [label="Documents\nEtudiants / Professeurs\nFormations", color="#34D399"];
      relations [label="Graphe\nINSCRIT_A\nENSEIGNE", color="#60A5FA"];
      sessions [label="Sessions\nsession:token", color="#FB7185"];
      app -> orchestration [dir=both];
      orchestration -> mongo [label="MQL", dir=both];
      orchestration -> neo [label="Cypher", dir=both];
      orchestration -> redis [label="GET / SET", dir=both];
      mongo -> docs [color="#34D399"]; neo -> relations [color="#60A5FA"]; redis -> sessions [color="#FB7185"];
      {rank=same; mongo; neo; redis;}
      {rank=same; docs; relations; sessions;}
    }
    '''
    layout = st.radio('Disposition des schémas', ['Vue détaillée', 'Côte à côte'], index=1, horizontal=True, key='architecture_layout')

    def show_arch(letter, title, description, dot, count, accent):
        with st.container(border=True):
            st.markdown(f'<div class="nx-arch-card" style="--accent:{accent}"><div class="nx-arch-label" style="color:{accent}">ARCHITECTURE {letter}</div><strong>{title}</strong><p>{description}</p></div>', unsafe_allow_html=True)
            c1, c2, c3 = st.columns(3)
            c1.metric('SGBD', count)
            c2.metric('RAM max.', '2 GiB')
            c3.metric('CPU max.', '1')
            st.graphviz_chart(dot, use_container_width=True)
            st.caption('Un moteur intégré · AQL' if letter == 'A' else 'Trois moteurs Docker · Coordination Python')

    def show_a():
        show_arch('A', 'Multimodèle — ArangoDB', 'Un moteur pour les documents, relations et sessions.', dot_a, 1, '#22D3EE')

    def show_b():
        show_arch('B', 'Polyglotte — MongoDB / Neo4j / Redis', 'Trois moteurs spécialisés et une couche de coordination.', dot_b, 3, '#A78BFA')

    if layout == 'Côte à côte':
        a, b = st.columns(2, gap='medium')
        with a: show_a()
        with b: show_b()
    else:
        show_a()
        show_b()
    st.caption('Schémas logiques Graphviz : les flèches indiquent les communications prévues, et non un trafic mesuré. Les limites Docker sont celles du projet initial.')
    st.divider()
    st.subheader('Comparaison de la complexité')
    complexity = pd.read_csv(RESULTS / 'complexite/complexite_synthese.csv')
    with st.container(border=True):
        chart(complexity, 'architecture', 'lignes_code', 'Volume de code par architecture', key='architecture_complexity_chart')
        st.dataframe(complexity, hide_index=True, use_container_width=True)
    with st.expander('Lecture des architectures'):
        st.markdown('**A :** un seul moteur et une interface AQL. Les sessions sont des documents accessibles par clé.\n\n**B :** MongoDB pour les documents, Neo4j pour les relations et Redis pour les sessions. Python coordonne les accès et assemble notamment Q2.')


# --------------------------------------------------
# QUERY LAB
# --------------------------------------------------

elif page == 'Query Lab':

    st.title('Query Lab')

    params = parameters()

    q = st.selectbox(
        'Requête',
        list(params),
        format_func=lambda k: k + ' — ' + params[k]['description'],
        key='query_selection'
    )

    key = next(
        k for k in params[q]
        if k != 'description'
    )

    value = st.text_input(
        key,
        value=params[q][key],
        key='param_' + q
    )

    architecture = st.radio(
        'Architecture active',
        ['A', 'B'],
        horizontal=True,
        key='query_architecture'
    )

    st.caption(
        'Démarrer uniquement les conteneurs de l’architecture sélectionnée.'
    )

    if architecture == 'A':

        st.code(
            (
                ROOT / 'scripts/arango/queries' / f'{q}.aql'
            ).read_text(encoding='utf-8'),
            language='sql'
        )

    if st.button(
        'Exécuter',
        disabled=not value.strip(),
        key='execute_query'
    ):

        params[q][key] = value.strip()

        try:

            with st.spinner('Exécution…'):

                result, elapsed = run_query(
                    architecture,
                    q,
                    params
                )

            st.metric(
                'Temps de démonstration (ms)',
                f'{elapsed:.2f}'
            )

            st.json(result)

        except Exception as exc:

            st.error(
                f'Connexion ou requête impossible : {type(exc).__name__}. '
                'Vérifier Docker, .env et le chargement des données.'
            )

    st.subheader('Validation officielle enregistrée')

    report = json.loads(
        (
            FINAL /
            'validation_finale_20261205_204347' /
            'rapport_validation.json'
        ).read_text(encoding='utf-8')
    )

    st.json(report['details'][q])

    st.caption(
        'Cette validation concerne les paramètres officiels, '
        'pas une nouvelle saisie personnalisée.'
    )


# --------------------------------------------------
# DATA EXPLORER
# --------------------------------------------------

elif page == 'Data Explorer':

    st.title('Data Explorer')

    collection = st.selectbox(
        'Collection',
        FILES,
        key='data_collection'
    )

    df = read_data(collection)

    st.metric(
        'Nombre de lignes',
        len(df)
    )

    # Masquer les tokens de session et les IP dans la présentation.
    st.dataframe(
        df.drop(columns=['token', 'ip'], errors='ignore'),
        hide_index=True
    )

    st.subheader('Réseau universitaire')

    formation = st.selectbox(
        'Formation',
        read_data('formations')['id'].tolist(),
        key='network_formation'
    )

    limit = st.slider(
        'Nombre maximal d’étudiants',
        5,
        80,
        25,
        key='network_student_limit'
    )

    students = (
        read_data('inscriptions')
        .query('formation_id == @formation')['etudiant_id']
        .drop_duplicates()
        .head(limit)
    )

    teachers = (
        read_data('enseigne')
        .query('formation_id == @formation')['professeur_id']
        .drop_duplicates()
    )

    net = Network(
        height='380px',
        width='100%',
        bgcolor='#101A2C',
        font_color='#E2E8F0',
        cdn_resources='in_line'
    )

    net.add_node(
        formation,
        label=formation,
        color='#34D399',
        size=30
    )

    for node in students:

        net.add_node(
            node,
            label=node,
            color='#22D3EE',
            size=12
        )

        net.add_edge(
            node,
            formation,
            title='INSCRIT_A'
        )

    for node in teachers:

        net.add_node(
            node,
            label=node,
            color='#A78BFA',
            size=20
        )

        net.add_edge(
            node,
            formation,
            title='ENSEIGNE'
        )

    components.html(
        net.generate_html(),
        height=400,
        scrolling=False
    )

    st.caption(
        'Cyan : étudiants · Violet : professeurs · Vert : formation. '
        'Graphe issu du dataset, limité pour la lisibilité.'
    )


# --------------------------------------------------
# BENCHMARK LAB
# --------------------------------------------------

else:

    st.title('Benchmark Lab')
    st.caption('Plateforme expérimentale · Validation fonctionnelle, performances et ressources')
    from services import launch_test, campaigns

    with st.container(border=True):
        st.subheader('01 — Configuration expérimentale')
        left, right = st.columns(2)
        test = left.selectbox('Type de test', ['validation', 'latence', 'ressources'],
                              format_func=lambda x: {'validation':'Validation fonctionnelle','latence':'Benchmark de latence','ressources':'Benchmark de ressources'}[x], key='benchmark_test')
        if test == 'validation':
            arch = None
            right.markdown('**Architectures concernées**')
            right.info('A + B — Comparaison fonctionnelle')
            st.caption('Démarrer les deux architectures et vérifier le chargement des données.')
        else:
            arch = right.radio('Architecture à mesurer', ['A','B'], horizontal=True, key='benchmark_architecture')
            st.caption('Démarrer uniquement cette architecture. Arrêter l’autre et vérifier le chargement des données.')
        ready = st.checkbox('Conditions vérifiées, aucun autre test en cours', key='benchmark_ready')
        if st.button('▶ Lancer le test réel', disabled=not ready, type='primary', use_container_width=True, key='launch_benchmark'):
            try:
                with st.spinner('Test réel en cours…'):
                    proc = launch_test(test, arch)
                st.session_state['test_log'] = (proc.returncode, proc.stdout, proc.stderr)
                st.session_state['last_test_kind'] = test
                if test == 'validation' and proc.returncode == 0:
                    st.session_state.pop('validation_report_selection', None)
                st.cache_data.clear()
            except Exception as exc:
                st.error(str(exc))
        if 'test_log' in st.session_state:
            code, out, err = st.session_state['test_log']
            if code == 0:
                st.success('Dernier script terminé avec succès.')
            else:
                st.error(f'Échec du dernier script (code {code}) : ne pas exploiter cette mesure.')
            with st.expander('Logs techniques du dernier test', expanded=code != 0):
                st.code(out + '\n' + err, language='text')

    st.subheader('02 — Analyse des résultats')
    validation_tab, latency_tab, resources_tab, complexity_tab = st.tabs(['Validation', 'Latence', 'Ressources', 'Complexité'])

    with validation_tab:
        reports = sorted([p for base in (RESULTS, FINAL, RESULTS/'benchmark')
                          for p in base.glob('validation_finale_*')
                          if (p/'rapport_validation.json').is_file()], key=lambda p: p.name, reverse=True)
        if not reports:
            st.info('Aucun rapport de validation disponible.')
        else:
            report_dir = st.selectbox('Campagne de validation', reports, format_func=lambda p: p.name, key='validation_report_selection')
            report = json.loads((report_dir/'rapport_validation.json').read_text(encoding='utf-8'))
            details = report['details']
            total = len(details)
            passed = sum(d.get('statut') == 'PASS' for d in details.values())
            ratio = passed / total if total else 0
            a,b,c = st.columns(3)
            a.metric('Requêtes validées', f'{passed}/{total}')
            b.metric('Équivalence fonctionnelle', f'{ratio:.0%}')
            c.metric('Requêtes non validées', total-passed)
            st.progress(ratio)
            if total and passed == total:
                st.success('PASS — Tous les résultats sont équivalents pour cette campagne.')
            else:
                st.warning('Validation incomplète ou divergences détectées.')
            rows = []
            counts = []
            for q,d in sorted(details.items()):
                rows.append({'Requête':q, 'Résultats A':d.get('nombre_A'), 'Résultats B':d.get('nombre_B'),
                             'Paramètres identiques': 'Oui' if d.get('parametres_identiques') else 'Non',
                             'Cardinalités identiques': 'Oui' if d.get('cardinalites_identiques') else 'Non',
                             'Résultats identiques': 'Oui' if d.get('resultats_identiques') else 'Non', 'Statut':d.get('statut','—')})
                for architecture in ('A','B'):
                    counts.append({'requete':q,'architecture':architecture,'nombre':d.get('nombre_'+architecture)})
            matrix = pd.DataFrame(rows)
            st.markdown('**Matrice de validation fonctionnelle**')
            st.dataframe(matrix.style.apply(lambda col: ['color: #34D399; font-weight: bold' if v == 'PASS' else 'color: #FB7185; font-weight: bold' for v in col], subset=['Statut']), hide_index=True, use_container_width=True)
            chart(pd.DataFrame(counts), 'requete', 'nombre', 'Cardinalité des résultats A/B', key='validation_counts')
            st.caption('Campagne sélectionnée : '+report_dir.name+' · '+('Historique officiel' if report_dir.parent == FINAL else 'Test local'))
            with st.expander('Rapport JSON détaillé'):
                st.json(report)
            st.download_button('Exporter la matrice CSV', matrix.to_csv(index=False).encode('utf-8-sig'), 'validation_AB.csv', 'text/csv', key='export_validation_matrix')

    def compare_campaigns(kind, prefix, filename, metrics):
        st.markdown('**Comparer des campagnes sélectionnées**')
        aa = campaigns(prefix+'A_', filename)
        bb = campaigns(prefix+'B_', filename)
        # Les scripts peuvent aussi écrire directement dans results/.
        aa = sorted(set(aa + [p for p in RESULTS.glob(prefix+'A_*') if (p/filename).is_file()]), key=lambda p:p.name, reverse=True)
        bb = sorted(set(bb + [p for p in RESULTS.glob(prefix+'B_*') if (p/filename).is_file()]), key=lambda p:p.name, reverse=True)
        if not aa or not bb:
            st.warning('Une campagne A et B est nécessaire.')
            return
        left,right = st.columns(2)
        a = left.selectbox('Campagne A', aa, format_func=lambda p:p.name, key=f'campaign_{kind}_A')
        b = right.selectbox('Campagne B', bb, format_func=lambda p:p.name, key=f'campaign_{kind}_B')
        df = pd.concat([pd.read_csv(p/filename) for p in (a,b)], ignore_index=True)
        st.caption('Comparer uniquement des campagnes réalisées dans les mêmes conditions.')
        metric = st.selectbox('Indicateur comparatif', list(metrics), format_func=lambda m:metrics[m], key=f'metric_{kind}')
        chart(df, 'requete' if kind=='latence' else 'architecture', metric, metrics[metric], key=f'campaign_chart_{kind}')
        with st.expander('Tableau des mesures sélectionnées'):
            st.dataframe(df, hide_index=True, use_container_width=True)
        st.download_button('Exporter les mesures CSV', df.to_csv(index=False).encode('utf-8-sig'), kind+'.csv', 'text/csv', key=f'export_campaign_{kind}')
        if kind=='latence' and all((p/'mesures_brutes.csv').is_file() for p in (a,b)):
            raw = pd.concat([pd.read_csv(p/'mesures_brutes.csv') for p in (a,b)], ignore_index=True)
            show_boxplot(raw, 'campaign_latency_boxplot')

    def show_boxplot(raw, key):
        fig = px.box(raw, x='requete', y='temps_ms', color='architecture', color_discrete_map=COLORS, template='plotly_dark', height=320, title='Distribution des temps (ms)')
        fig.update_layout(paper_bgcolor='#101A2C', plot_bgcolor='#101A2C', font=dict(size=13), margin=dict(l=35,r=20,t=55,b=40))
        st.plotly_chart(fig, use_container_width=True, key=key)

    latency_metrics = {'moyenne_ms':'Moyenne (ms)', 'mediane_ms':'Médiane (ms)', 'p95_ms':'P95 (ms)', 'minimum_ms':'Minimum (ms)', 'maximum_ms':'Maximum (ms)', 'ecart_type_ms':'Écart-type (ms)'}
    resource_metrics = {'cpu_moyen_pourcent':'CPU moyen (%)','ram_moyenne_mib':'RAM moyenne (MiB)'}
    with latency_tab:
        compare_campaigns('latence','final_','statistiques.csv',latency_metrics)
        with st.expander('Historique officiel — 05/12/2026'):
            stats = read_history('latence','statistiques.csv')
            metric = st.selectbox('Indicateur historique', list(latency_metrics), format_func=lambda m:latency_metrics[m], key='historical_latency_metric')
            chart(stats,'requete',metric,latency_metrics[metric],key='historical_latency_chart')
            st.dataframe(stats,hide_index=True,use_container_width=True)
            st.download_button('Exporter les statistiques officielles',stats.to_csv(index=False).encode('utf-8-sig'),'statistiques_AB.csv','text/csv',key='export_historical_statistics')
            show_boxplot(read_history('latence','mesures_brutes.csv'),'historical_latency_boxplot')
    with resources_tab:
        compare_campaigns('ressources','ressources_final_','statistiques_globales.csv',resource_metrics)
        with st.expander('Historique officiel — 05/12/2026'):
            res = read_history('ressources','statistiques_globales.csv')
            for metric,label in resource_metrics.items():
                chart(res,'architecture',metric,label,key='historical_'+metric)
            st.dataframe(res,hide_index=True,use_container_width=True)
    with complexity_tab:
        st.caption('Comparaison structurelle des architectures — données du projet.')
        complexity = pd.read_csv(RESULTS/'complexite/complexite_synthese.csv')
        chart(complexity,'architecture','lignes_code','Lignes de code',key='complexity_chart')
        st.dataframe(complexity,hide_index=True,use_container_width=True)
        st.download_button('Exporter la complexité',complexity.to_csv(index=False).encode('utf-8-sig'),'complexite_AB.csv','text/csv',key='export_complexity')
    st.caption('Toutes les mesures proviennent des fichiers de résultats du projet. Aucune mesure simulée.')
