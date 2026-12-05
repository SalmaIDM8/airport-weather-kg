# Q4 réelle — Cloudflare Workers AI / GPT-OSS 120B

Le 4 décembre 2026, une seule génération Q4 a été effectuée, sans reprise ni
appel Q1/Q2/Q6. Le transport, la syntaxe, les restrictions de lecture seule et
l'exécution Corese réussissent, mais **l'évaluation sémantique échoue** : la
génération ne déduplique pas les routes par couple orienté d'aéroports.
Le CLI termine avec le code **1**, `status: semantic_mismatch`.

## Protocole et génération

`doctor` réussit : profil Cloudflare, Java et Corese disponibles, RAM libre
mesurée à 1,850 Gio. Il ne contacte pas le Worker ; l'appel réel HTTP 200
confirme ensuite que le Worker et le modèle sont accessibles.

Commandes exécutées depuis la racine du dépôt :

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://noisy-band-ed0d.othmanegartani.workers.dev/generate'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json doctor
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate --only q4
```

Relancer `evaluate` consommerait un nouvel appel ; aucune relance n'a été faite.
La lecture des traces et le contrôle complémentaire ont été réalisés hors ligne.

- Modèle : `@cf/openai/gpt-oss-120b`.
- Paramètres inchangés : `max_tokens: 4096`, `temperature: 0`, `seed: 42`,
  `stream: false`, `reasoning: {effort: "low"}`.
- Prompt et schéma inchangés, SHA-256 combiné :
  `de8018803dd5dafa6ecb00b2cbd152259120da3973d4eb8bb06a18e1c793d229`.
  Aucune requête de référence n'est transmise au modèle.
- User-Agent : `airport-weather-kg-nl2sparql/1.0`.
- HTTP **200**, durée client **19,937 s**, durée déclarée Worker **19,603 s**.
- **1 622 tokens d'entrée**, **1 243 de complétion**, **2 865 au total** ;
  **136,3587646484375 Neurons** déclarés par le service.

## Traces originales

Tous les fichiers de `nl2sparql/runs/20261204T213051Z_evaluate_ddb484/` sont
copiés ici avec vérification d'identité octet par octet. La requête et les
résultats n'ont été ni corrigés, ni remplacés par des résultats dédupliqués.

- [Question](q4_question/question.json), [requête HTTP](q4_question/request.json).
- [Prompt](q4_question/prompt.json), [métadonnées et paramètres](q4_question/generation.json).
- [Réponse HTTP brute](q4_question/worker_response.json),
  [réponse du modèle](q4_question/llm_response.json).
- [SPARQL généré intégral](q4_question/generated.rq).
- [Entrée Corese](q4_question/corese_request.json),
  [résultats complets](q4_question/corese_result.json), [journal](q4_question/corese.log).
- [Évaluation automatique originale](evaluation.json),
  [audit complémentaire hors ligne](comparison_audit.json), [protocole](protocol.json).

## Corese et comparaison détaillée

Corese **4.6.5**, Java **25.0.2**, **517 909 triplets**, graphe par défaut sans
inférence RDFS. Le véritable parseur et la politique AST de lecture seule
acceptent la génération. La référence et la génération s'exécutent avec le
statut `ok`, en **10 568 ms** et **10 958 ms** de requête respectivement, hors
préparation et chargement.

| Mesure | Référence | Génération originale |
|---|---:|---:|
| Lignes | 9 362 | 16 793 |
| Paires orientées distinctes | 9 362 | 9 362 |
| Lignes de score 2 | 919 | 1 711 |
| Lignes de score 1 | 8 443 | 15 082 |
| Paires distinctes de score 2 | 919 | 919 |
| Paires distinctes de score 1 | 8 443 | 8 443 |
| Lignes excédentaires dues aux doublons métier | 0 | 7 431 |

**4 271 paires** apparaissent plusieurs fois. Exemple : KJFK → LFPG apparaît
11 fois. L'absence de `DISTINCT`, de regroupement ou de déduplication préalable
laisse une solution par ressource route admissible.

Le contrôle complémentaire compare **chaque ligne générée** à la ligne de
référence de sa paire : **134 344 cellules typées** comparées, incluant les codes,
noms, catégories, scores et distances, sans différence de valeur lexicale,
datatype, nature RDF ou caractère non lié. Il ne masque donc pas un conflit
entre deux occurrences d'une même paire. Il retrouve aussi :

- **0 paire manquante**, **0 paire supplémentaire**, **0 score incorrect**.
- Tri par score décroissant puis distance décroissante respecté sur toutes les
  lignes. L'ordre entre ex æquo peut différer de la référence, qui ajoute les
  codes ICAO comme critères secondaires ; Q4 ne l'exige pas.
- **329 paires** ont une catégorie de départ absente et **342** une catégorie
  d'arrivée absente, exactement comme la référence. Dans la sortie originale
  répétée, cela représente respectivement **577** et **592** cellules non liées.
  Elles restent absentes et ne sont pas remplacées par VFR ou une autre catégorie.

Une vérification indépendante des CSV/JSON préparés confirme **16 793 lignes
de routes admissibles** pour **9 362 paires**. Pour chaque paire, la multiplicité
des lignes générées correspond exactement au nombre de routes admissibles dans
le CSV. Les catégories et distances de toutes les lignes générées correspondent
aux sources ; aucun conflit de distance par paire n'est trouvé.

La distinction entre absence d'observation et catégorie absente est également
contrôlée dans les sources : parmi les paires ayant une catégorie de départ
absente, **318** n'ont pas d'observation et **11** ont une observation sans
catégorie ; à l'arrivée, les nombres sont **330** et **12**.

## Interprétation et limites

Il s'agit d'une **erreur de traduction du besoin de déduplication**, pas d'une
erreur HTTP, syntaxique ou d'exécution. Le prompt et la question demandaient
explicitement des couples orientés toutes compagnies confondues ; la génération
ne satisfait pas cette contrainte. Les scores, les catégories inconnues et le
classement sont traités correctement sur l'instantané. Ce succès partiel ne
transforme pas l'essai en réussite complète. Aucune correction ni seconde
génération n'a été tentée.

La génération omet aussi les motifs `a schema:Airport` de la référence : cela
n'introduit aucune paire supplémentaire ici, mais pourrait changer le résultat
sur un graphe comportant des extrémités non typées avec codes et noms.
Le schéma décrit une observation par aéroport dans cet instantané ; un historique
avec plusieurs observations pourrait produire plusieurs combinaisons de
catégories et nécessiterait de préciser la temporalité de la question.
Les observations historiques ne prouvent ni l'activité commerciale actuelle
des liaisons, ni une fermeture d'aéroport, ni la sécurité d'un vol.

Aucun prompt, paramètre, modèle, Worker, code applicatif, donnée, mapping, RDF
ou référence n'a été modifié. Seuls les nouveaux artefacts de cet essai ont été
créés. L'audit des fichiers préexistants est conservé dans `file_audit.json`.
