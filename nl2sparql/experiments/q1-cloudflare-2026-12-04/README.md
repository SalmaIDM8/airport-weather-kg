# Q1 réelle — Cloudflare Workers AI / GPT-OSS 120B

Le 4 décembre 2026, une seule génération Q1 a été effectuée, sans reprise et
sans appel Q2/Q4/Q6. Le CLI termine avec le code **0**, avec le statut
`equivalent_on_snapshot`. La requête et les résultats originaux sont conservés
sans correction.

## Protocole et génération

`doctor` a confirmé Java/Corese et le profil Cloudflare avant l'appel. Il ne
contacte pas le Worker. Les commandes exécutées depuis la racine du dépôt :

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://noisy-band-ed0d.othmanegartani.workers.dev/generate'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json doctor
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate --only q1
```

La seconde commande de test réalise un nouvel appel au modèle si on la relance ;
aucune relance n'a été effectuée pendant cet essai. Les JSON conservés permettent
d'examiner les résultats sans réseau ni nouvelle consommation.

- Backend : Cloudflare ; modèle : `@cf/openai/gpt-oss-120b`.
- Paramètres inchangés : `max_tokens: 4096`, `temperature: 0`, `seed: 42`,
  `stream: false`, `reasoning: {effort: "low"}`.
- User-Agent : `airport-weather-kg-nl2sparql/1.0`.
- Prompt système et schéma identiques à Q2 ; SHA-256 combiné :
  `de8018803dd5dafa6ecb00b2cbd152259120da3973d4eb8bb06a18e1c793d229`.
  Aucune requête de référence n'est transmise au modèle.
- HTTP **200** ; durée client **22,329 s**, durée déclarée Worker **22,128 s**.
- `finish_reason: stop` ; **1 579 tokens d'entrée**, **1 204 de complétion**,
  **2 783 au total**, **132,3314971923828 Neurons** déclarés par le service.

Le Worker, le modèle, les paramètres, les prompts et le code du client n'ont pas
été modifiés. Le modèle a bien produit une réponse réelle ; il ne s'agit pas
d'un résultat de test simulé.

## Traces originales

Le dossier est une copie fidèle de
`nl2sparql/runs/20261204T212607Z_evaluate_338fb2/`. Tous les fichiers du run ont
été copiés avec vérification d'identité octet par octet.

- [Question](q1_question/question.json), [requête HTTP](q1_question/request.json).
- [Prompt et contexte](q1_question/prompt.json).
- [Réponse HTTP brute](q1_question/worker_response.json),
  [réponse du modèle](q1_question/llm_response.json).
- [SPARQL généré intégral](q1_question/generated.rq),
  [métadonnées de génération](q1_question/generation.json).
- [Entrée Corese](q1_question/corese_request.json),
  [résultats complets](q1_question/corese_result.json), [journal](q1_question/corese.log).
- [Évaluation automatique originale](evaluation.json),
  [contrôle complémentaire hors ligne](comparison_audit.json),
  [protocole](protocol.json).

## Validation et comparaison

Le parseur Corese et la politique AST de lecture seule acceptent la requête.
Elle est exécutée par **Corese 4.6.5 / Java 25.0.2**, sur **517 909 triplets**
dans le graphe par défaut, sans inférence RDFS. Les temps de requête enregistrés
sont de **1 682 ms** pour la référence et **664 ms** pour la génération ; ils ne
comprennent pas toute la préparation et le chargement du graphe.

| Contrôle | Référence | Génération |
|---|---:|---:|
| Lignes / paires orientées distinctes | 14 563 | 14 563 |
| Doublons métier | 0 | 0 |
| Cellules non liées | 0 | 0 |
| Paires ayant la même catégorie aux deux extrémités | 0 | 0 |

La comparaison retrouve **0 paire manquante**, **0 supplémentaire** et
**0 ligne avec des valeurs différentes**. Le contrôle complémentaire compare
également les **116 504 cellules typées** (identifiants, noms, catégories et dates),
avec valeur lexicale, nature RDF et datatype : aucune différence. La répartition
par couple de catégories est elle aussi identique ; elle est conservée dans
`comparison_audit.json`. L'égalité des effectifs n'est donc pas le seul critère.

La génération emploie `departureObservationTime` et `arrivalObservationTime`
à la place de `departureTime` et `arrivalTime`. Les motifs `sosa:resultTime`
confirment leurs rôles, et les alias existants les reconnaissent automatiquement.
Contrairement au premier essai Q2, aucune intervention manuelle n'est nécessaire
pour que l'évaluation automatique aboutisse. Le contrôle complémentaire documente
explicitement ces correspondances sans changer la requête ni les résultats.

Les colonnes sont dans un autre ordre. La génération n'a pas d'`ORDER BY`,
contrairement à la référence : l'ordre des lignes diffère mais Q1 ne demande
aucun tri. La comparaison traite donc les résultats comme un ensemble de paires
et compare leurs valeurs après alignement des colonnes.

## Analyse et limites

Le modèle utilise les véritables relations route → aéroport et observation →
aéroport, exige les deux catégories, les compare avec `!=` et utilise `DISTINCT`
pour éliminer les répétitions dues aux différentes routes de compagnies. Il
n'ajoute ni filtre sans escale ni limite de distance, qui ne sont pas demandés
par Q1. Aucun prédicat inventé ou fragment SQL n'a été détecté dans cette requête.

Différence structurelle : les motifs explicites `a schema:Airport` de la référence
ne figurent pas dans la génération. Cela n'affecte pas les résultats de cet
instantané. Sur un autre graphe comportant des extrémités non typées avec codes
et noms, les deux requêtes pourraient diverger. La génération effectue également
la déduplication directement sur la projection finale, sans la sous-requête de
déduplication préalable de la référence ; les résultats comparés sont identiques.

Ce succès concerne une seule génération et cet instantané. Il ne prouve ni la
stabilité de futures générations, ni une correction sur tous les graphes possibles.
Les catégories et dates sont des observations historiques, sans garantie de
simultanéité exacte, et les liaisons enregistrées ne sont pas une preuve d'activité
commerciale actuelle. Aucun fichier de données, mapping, RDF, référence ou prompt
n'a été modifié. Seuls les nouveaux artefacts de cet essai ont été créés.
