> **Lot 1, 5 décembre 2026 :** les questions officielles sont Q1/Q2/Q3.
> Correspondance : anciennes Q2/Q4/Q6. Les dossiers d'expériences gardent leurs noms d'origine.
> Le RDF corrigé compte 519 269 triplets. Les expériences archivées portent sur le RDF antérieur.
> **Avant toute génération distante : remplacer manuellement le code du Worker par
> `cloudflare/worker.js`.** Le prompt a changé ; le client refusera l'ancien contrat.
> Aucun déploiement ni nouvel appel LLM n'a été effectué pour ce lot.

# Prototype NL → SPARQL → Corese

Le rendu comporte exactement **Q1, Q2 et Q3**. Le parcours principal documenté
utilise **Cloudflare Workers AI / GPT-OSS 120B** : Python CLI → Worker → LLM →
validation syntaxique et de lecture seule → Corese → comparaison des résultats.
Le modèle génère directement le SPARQL ; aucune référence n'est envoyée au LLM,
aucun template ne choisit une réponse et aucune requête produite n'est réparée.

| Question officielle | Référence Corese | Expérimentation Cloudflare réelle |
|---|---:|---|
| Q1 — LFPG, sans escale, météo facultative | 236 destinations, 222 avec météo | Équivalence vérifiée après revue d'alias |
| Q2 — Liaisons IFR/LIFR dédupliquées et classées | 9 362 paires : 919 de score 2, 8 443 de score 1 | Échec sémantique : 16 793 lignes, 7 431 lignes excédentaires |
| Q3 — Sans escale, < 1 000 km, vent < 15 kt, visibilité garantie >= 5 statute miles | 8 703 paires | Équivalence vérifiée après revue d'alias |

Le [rapport d'évaluation](EVALUATION.md) relie les traces originales et les revues,
explique les statuts et les réserves sur le prompt. L’ancienne Q1 (14 563 paires conformes)
reste une expérience complémentaire archivée, hors des trois questions officielles.
Les [tests techniques](TESTS.md) ne constituent pas une preuve de qualité du LLM.

## Exécuter le parcours Cloudflare

Prérequis : Python **3.11+**, bibliothèque standard uniquement, et Corese **4.6.5**
avec ses dépendances Java (installation Corese GUI 5.0.1 utilisée pour les essais).
Le runtime compilateur Java embarqué est privilégié ; sinon JDK 17+ compatible.
Aucun logiciel, JAR ou modèle n'est téléchargé par le programme.

Depuis la racine du dépôt, renseigner l'URL publique du Worker existant :

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://noisy-band-ed0d.othmanegartani.workers.dev/generate'
# Si Corese n'est pas installé à son emplacement par défaut :
# $env:CORESE_HOME = 'C:\Program Files\Corese GUI'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json doctor
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate
```

**La commande evaluate effectue de vrais appels LLM** : une génération par
question, uniquement Q1/Q2/Q3, sans reprise automatique. Une nouvelle exécution
consomme le quota du Worker et peut produire d'autres requêtes.
Pour une seule question : ajouter `--only q1`, `--only q2` ou `--only q3`.
`--paraphrases` ajoute une génération par reformulation anglaise et n'a pas
été utilisé lors des trois expériences Cloudflare officielles.

Le professeur n'a besoin ni de compte, ni de clé API, ni de poids de modèle pour
appeler le Worker déployé. L'accès reste dépendant de sa disponibilité et du
quota de l'hébergeur. Recréer son propre Worker demanderait un compte Cloudflare.
La [documentation du Worker](cloudflare/README.md) décrit le contrat et les limites.

`doctor` vérifie uniquement Java/Corese et la configuration de l'URL, **sans
appel distant**. Le profil Cloudflare ne contacte pas Ollama et n'applique pas
le seuil RAM d'un modèle local. Corese conserve ses besoins mémoire.

Les paramètres de génération déclarés par le Worker sont fixes : modèle
`@cf/openai/gpt-oss-120b`, `max_tokens: 4096`, `temperature: 0`, `seed: 42`,
`stream: false`, `reasoning: {effort: "low"}`. Le prompt est commun aux essais.
Il contient des consignes métier et algorithmiques proches de Q2/Q3 : lire les
[réserves méthodologiques](EVALUATION.md) avant de présenter les résultats.

## Vérifier sans solliciter de LLM

```powershell
python -B queries/verify.py
python -B -m unittest nl2sparql.test_prototype nl2sparql.test_cloudflare -v
node --check nl2sparql/cloudflare/worker.js
node --test nl2sparql/cloudflare/test_worker.mjs
```

`verify.py` exécute uniquement les trois références officielles dans Corese et
compare toutes leurs valeurs avec un calcul indépendant CSV/JSON. Les tests
Python ne contactent aucun LLM ; les transports sont simulés. Corese est réel.
Node sert uniquement aux tests développeur du Worker et n'est pas requis pour
utiliser le CLI. Pour vérifier un fichier sans génération :

```powershell
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json check queries/q3.rq --execute
```

## Comparaison, traces et sécurité

Chaque essai crée un dossier distinct sous `runs/`, ignoré par Git : question,
requête HTTP, prompt déclaré, réponse brute, SPARQL extrait, paramètres, erreurs,
résultats Corese typés et évaluation. Les copies sélectionnées sous `experiments/`
conservent les essais réels. Les références ne sont lues qu'après la génération.

Le comparateur contrôle les clés métier, doublons, valeurs, absences météo,
dates, visibilité exacte/bornée et tri demandé pour Q2. Il distingue le succès
avec noms canoniques de l'équivalence après alignement explicite et justifié.
Les alias proposés mais non revus restent `manual_review`. Les revues Q1 et Q3
restent séparées de leurs évaluations originales ; Q2 conserve son échec.
Un résultat équivalent sur l'instantané ne prouve pas une correction générale.

Le parseur Corese construit un AST avant toute exécution. Seul un sous-ensemble
SPARQL 1.1 SELECT est autorisé ; UPDATE, SERVICE, FROM, GRAPH, extensions,
fonctions externes, métadonnées et chemins de propriétés sont refusés.
Limites : 32 000 caractères, AST 5 000 éléments, heap Java 1 536 Mo, délai total
Corese 120 s et maximum 20 000 lignes. Aucun résultat tronqué n'est accepté.
Le graphe par défaut contient 519 269 triplets, sans inférence RDFS.
Ce prototype local ne constitue pas une sandbox système pour entrées hostiles.

## Ancienne Q1 et ancien prototype conservés

Les définitions de l'ancienne Q1 restent dans `cases.extra.json`. Sa référence et son
[expérience Cloudflare](experiments/q1-cloudflare-2026-12-04/README.md) sont
inchangées. Vérification facultative, sans LLM : `python -B queries/verify.py
--include-historical-q1`. Une nouvelle génération complémentaire exigerait explicitement
`evaluate --cases nl2sparql/cases.extra.json` avec le profil choisi ;
elle n'est pas lancée par le parcours principal.

L'ancien backend Ollama est conservé sans nettoyage : `config.json` reste son
profil 3B par défaut et `config.7b.json` son profil 7B. Il faut donc toujours
passer **--config nl2sparql/config.cloudflare.json** pour le parcours distant.
Les seuils RAM locaux (3 Gio / 7 Gio), digests et options CPU restent inchangés.
Le [README antérieur intégral](HISTORIQUE.md) conserve les instructions Ollama,
les étapes OVH/Kilo et les états successifs ; il décrit l'état avant harmonisation.
Les artefacts d'expérience historiques ne sont pas réécrits.

## Archive légère

`python -B nl2sparql/package_zip.py` construit un ZIP sous `dist/`, sans outils,
poids, clés, caches, Git, ni répertoires temporaires `runs/` ou `results/`.
Les sources, RDF, références et expériences sélectionnées sont inclus.
Les fichiers .log locaux ne font pas partie de cette sélection ; les réponses
et résultats complets JSON sont conservés. Une ancienne archive déjà présente
n'est pas automatiquement actualisée lorsqu'on modifie le code.

Les données restent historiques (30 novembre 2026) et les routes ne prouvent
pas une activité commerciale actuelle. Aucune mise à jour automatique n'est ajoutée.
