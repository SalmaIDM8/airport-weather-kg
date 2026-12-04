# Références officielles — lot 1 du 5 décembre 2026

| Question | Ancien identifiant | Référence | Résultat vérifié |
|---|---|---|---:|
| Q1 — destinations sans escale depuis LFPG, météo facultative | Q2 | [q1.rq](q1.rq) | 236 destinations, dont 222 avec observation |
| Q2 — paires orientées IFR/LIFR classées | Q4 | [q2.rq](q2.rq) | 9 362 paires : 919 de score 2 et 8 443 de score 1 |
| Q3 — sans escale, distance < 1 000 km, vent < 15 kt, visibilité garantie ≥ 5 statute miles | Q6 | [q3.rq](q3.rq) | 8 703 paires |

Le corps des trois requêtes est identique à celui des références historiques ;
seuls les commentaires de numérotation changent. Les originaux sont conservés dans
[history/](history/README.md), y compris l'ancienne Q1 hors parcours officiel.

## Données et graphe corrigés

Les observations météo restent l'instantané du 30 novembre 2026, collecté à
06:31:28Z. Aucun téléchargement météo ni nouvelle génération LLM n'est nécessaire.
Les routes sont des liaisons enregistrées, sans preuve d'activité commerciale actuelle.

Le prétraitement conserve `NA` : 14 pays et 1 346 continents restaurés. Les champs
vides restent manquants. Les 4 662 identifiants ICAO et les 63 850 routes sont
inchangés. L'élévation est publiée en pieds via `ex:elevationFeet`, avec le même
littéral `xsd:float` issu de `elevation_ft`.

Le graphe régénéré avec RMLMapper 8.1.0 puis validé dans Corese contient **519 269 triplets**, sans inférence RDFS :

| Fichier | Triplets | Ressources |
|---|---:|---:|
| `output/airports.ttl` | 50 905 | 4 662 |
| `output/routes.ttl` | 446 351 | 63 850 |
| `output/weather.ttl` | 22 013 | 2 746 |

## Vérification locale sans LLM

```powershell
python -B queries/verify.py --results-dir queries/results/lot1-2026-12-05
```

Le lanceur charge les trois Turtle dans un même graphe par défaut Corese 4.6.5.
Le vérificateur compare toutes les lignes et cellules à un calcul indépendant
sur les CSV préparés et le JSON météo : clés métier, doublons, colonnes, valeurs
absentes, nombres et ordre. Les valeurs numériques sont normalisées avec `Decimal`.
Les requêtes n'ont pas de `LIMIT` ; aucun résultat n'est tronqué.

Q1 conserve les destinations sans météo via `OPTIONAL` : 14 sans observation,
16 sans température. Q2 compte les extrémités dont la catégorie connue est IFR ou
LIFR ; une catégorie inconnue reste absente, sans être considérée comme favorable.
Le classement est décroissant par score puis distance, suivi d'un ordre déterministe
sur les codes ICAO. Les distances sont cohérentes par couple dans cet instantané.

Pour Q3, `n+` désigne une borne inférieure : seules les formes numériques reconnues
avec minimum ≥ 5 sont admises. La chaîne originale et l'indicateur de borne sont
conservés. Les mesures absentes ne sont pas remplacées par zéro. Le lanceur teste
le bloc SPARQL de visibilité réellement utilisé avec 26 entrées `VALUES` locales.
La sortie attendue comprend 1 047 paires à visibilité exacte, 5 579 avec `6+` et
2 077 avec `10+`.

Les exports locaux `run.json`, `q1.json`, `q2.json`, `q3.json`,
`verification.json` et `visibility_cases.json` conservent les résultats complets,
empreintes et contrôles. `queries/results/` reste ignoré par Git. Un nouveau
sous-dossier évite de confondre les anciens exports avec les nouvelles questions.

Pour vérifier aussi l'ancienne Q1 :

```powershell
python -B queries/verify.py --include-historical-q1 --results-dir queries/results/lot1-with-history
```

Elle produit `historical_q1.json` (14 563 paires attendues), distinct de Q1 officielle.
Une seule observation par station est présente ; le vérificateur refuse de choisir
silencieusement une observation en cas de multiplicité future.

## Expériences LLM conservées

Les preuves sous `nl2sparql/experiments/` restent celles du 4 décembre, sur
517 909 triplets. Leurs noms, requêtes, prompts, réponses et empreintes ne changent pas.
La correspondance Q2 → Q1, Q4 → Q2, Q6 → Q3 est explicite lors de leur relecture.
Les résultats originaux restent : Q1 et Q3 équivalentes après revue d'alias ; Q2 en
échec de déduplication, avec 16 793 lignes pour 9 362 paires. Voir
[le rapport expérimental](../nl2sparql/EVALUATION.md).

## Vérifications réellement effectuées pour le lot 1

Les trois commandes RMLMapper ont terminé avec succès. Corese 4.6.5 a chargé
519 269 triplets ; la validation RDF ne relève aucune erreur de datatype,
cardinalité, IRI, référence orpheline ou plage numérique contrôlée.

La comparaison indépendante exhaustive retrouve 236 / 9 362 / 8 703 lignes,
sans doublon, paire manquante/supplémentaire ni cellule différente. Le tri est
conforme et les 26 cas de visibilité passent. Les nouveaux exports restent dans
`queries/results/lot1-2026-12-05/` ; les anciens exports restent intacts.

La suite NL → SPARQL passe ses 31 tests Python, avec transports LLM simulés ;
le test de prétraitement passe avec Python 3.13/pandas, et les 12 tests JS passent.
Les expériences, CSV bruts et JSON météo ont été contrôlés par empreintes :
aucun des 147 fichiers concernés n'a changé. Aucune nouvelle génération LLM.

Les requêtes générées archivées ont aussi été réexécutées localement sur le RDF
corrigé, sans modifier leurs traces. Q1 et Q3 restent équivalentes après alignement
explicite des alias ; Q2 conserve 16 793 lignes et 7 431 doublons excédentaires.
Le nouveau contrôle est enregistré sous `nl2sparql/runs/lot1-replay/review.json`.
La vérification facultative de l'ancienne Q1 retrouve 14 563 paires et toutes leurs
cellules, sans écart. Les références historiques copiées dans `history/` sont
identiques octet pour octet aux fichiers d'origine.
