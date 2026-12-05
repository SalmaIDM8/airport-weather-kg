# Prototype NL → SPARQL → Corese

Le prototype transmet une question et un contexte RDF au LLM. Il extrait le SPARQL,
contrôle sa syntaxe et son AST, l'exécute dans Corese, puis compare les réponses aux
références lorsqu'il s'agit d'une évaluation. Les requêtes de référence ne sont
jamais envoyées au modèle ; aucune génération n'est réparée ou remplacée.

## Parcours Cloudflare

Prérequis : Python 3.11+ et Corese 4.6.5 avec ses dépendances Java.
La bibliothèque standard Python suffit pour ce module. `CORESE_HOME` et
`JAVA_EXECUTABLE` configurent Corese/Java comme pour les autres lanceurs.

Depuis la racine du dépôt :

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://noisy-band-ed0d.othmanegartani.workers.dev/generate'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json doctor
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json ask "Combien d'aéroports contient le graphe ?"
```

`doctor` vérifie les chemins Java/Corese et l'URL configurée, sans appel distant.
`ask` effectue une génération réelle, sans reprise automatique, puis exécute le SELECT
accepté. Une erreur de génération, de politique ou d'exécution est signalée séparément.

Pour vérifier un fichier sans LLM :

```powershell
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json check queries/q3.rq
# Ajouter --execute pour charger le graphe et exécuter la requête.
```

Les commandes suivantes effectuent de **nouvelles générations réelles** ; elles ne
sont pas nécessaires pour consulter les expériences enregistrées :

```powershell
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate --only q1
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate
```

`evaluate` utilise Q1/Q2/Q3 ; `--only` sélectionne une question. `--paraphrases`
ajoute les reformulations anglaises. Les références ne sont lues qu'après la génération.
Les alias non canoniques restent en revue jusqu'à une correspondance explicitement
justifiée dans `column_mapping`. Une carte revue ne doit pas être réutilisée sans
inspection pour une autre génération.

## Résultats et méthode

| Question | Référence | Expérience enregistrée |
|---|---:|---|
| Q1 — destinations depuis LFPG, météo facultative | 236 destinations | Équivalence après revue d'alias |
| Q2 — classement IFR/LIFR | 9 362 paires | 16 793 lignes : déduplication absente |
| Q3 — distance, vent et visibilité | 8 703 paires | Équivalence après revue d'alias |

L'[évaluation](EVALUATION.md) relie les traces originales et explique les limites :
prompt guidé, une génération par question, un seul instantané et équivalence des
réponses plutôt que preuve de correction générale. Les dossiers d'expériences suivent la numérotation officielle Q1/Q2/Q3 ; les traces
conservent leurs identifiants historiques Q2/Q4/Q6.
L'ancienne Q1 reste un complément sous `cases.extra.json`, identifiant `historical_q1`.

Chaque utilisation crée un dossier sous `runs/` : question, requête HTTP, prompt
déclaré, réponse brute, SPARQL extrait, résultat Corese et évaluation. Les expériences
sélectionnées sont conservées sous `experiments/`. Les tests utilisent des répertoires
temporaires et ne créent pas d'essais permanents.

## Contrôles d'exécution

Le parseur Corese examine l'AST avant compilation. Le sous-ensemble accepté est
SPARQL 1.1 SELECT, sans UPDATE, SERVICE, FROM, GRAPH, fonctions externes,
extensions Corese ou chemins de propriétés. Le graphe par défaut contient
519 269 triplets, sans inférence RDFS.

Limites : 32 000 caractères, 5 000 éléments AST, heap Java 1 536 Mo, délai total
Corese 120 s et export de 20 000 lignes maximum. Le plafond de lignes est contrôlé
après le calcul : aucun résultat tronqué n'est accepté. Ce prototype local n'est
pas une sandbox système pour entrées hostiles.

Le [contrat Worker/client](cloudflare/README.md) vérifie le modèle, le prompt et la
concordance entre réponse brute et SPARQL extrait. Le Worker public ne demande ni
compte ni clé au professeur. Seuls question et schéma sont envoyés ; le RDF reste
local. Ne pas fournir de données sensibles. Le service dépend de son quota et de sa disponibilité.

## Backend Ollama conservé

Sans `--config`, le profil reste `config.json` (Qwen 3B) ; `config.7b.json` fournit
le profil 7B. Il faut un serveur Ollama local et le modèle correspondant installé.
Les profils fixent le digest attendu, les options CPU et le seuil RAM. Le modèle
est déchargé avant l'allocation du graphe Corese. Utiliser explicitement le profil
Cloudflare pour le parcours distant documenté.

Les [tests](TESTS.md) ne contactent aucun LLM. Depuis la racine,
`python -B nl2sparql/package_zip.py` construit l’archive sous `nl2sparql/dist/`.
Elle est à reconstruire après toute modification.
