# Requêtes de compétence et résultats vérifiés

Les trois références sont exécutées dans Corese 4.6.5 sur un graphe par défaut
sans inférence RDFS. Aucune requête ne contient de `LIMIT` ; les résultats complets
sont comparés aux CSV préparés et au JSON météo, indépendamment du moteur RDF.

| Question | Référence | Résultat |
|---|---|---:|
| Q1 — destinations sans escale depuis LFPG, avec météo facultative | [q1.rq](q1.rq) | 236 destinations, dont 222 avec observation |
| Q2 — paires orientées IFR/LIFR classées | [q2.rq](q2.rq) | 9 362 paires : 919 de score 2 et 8 443 de score 1 |
| Q3 — distance < 1 000 km, vent < 15 kt, visibilité garantie ≥ 5 statute miles, sans escale | [q3.rq](q3.rq) | 8 703 paires |

## Interprétation

Q1 conserve les 14 destinations sans météo via `OPTIONAL`. La température manque
sur 16 lignes : ces 14 destinations et deux observations sans température.
Le code LFPG est paramétrable dans la requête ; le calcul indépendant contrôle
la version LFPG fournie et doit être adapté si ce paramètre change.

Q2 compte une unité par extrémité dont la catégorie connue est IFR ou LIFR,
indépendamment des compagnies. Une catégorie inconnue reste absente, sans être
considérée comme favorable. Le classement est décroissant par score puis distance,
avec un ordre déterministe sur les codes ICAO en cas d'égalité.

Q3 conserve la chaîne de visibilité et distingue mesure exacte et borne inférieure.
`n+` satisfait le seuil uniquement si `n ≥ 5`. Les formats inconnus et mesures
absentes sont exclus, sans remplacement par zéro. La réponse comprend 1 047 paires
avec visibilité exacte, 5 579 avec `6+` et 2 077 avec `10+`.

La météo est l'instantané du 30 novembre 2026 ; les routes ne prouvent pas une
activité commerciale actuelle. Il existe une observation par station et une
distance cohérente par couple dans cet instantané. Le vérificateur refuse de
choisir silencieusement une observation ou une distance en cas d'ambiguïté.

## Reproduction

```powershell
python -B queries/verify.py
# Pour conserver les exports d'un passage précédent :
python -B queries/verify.py --results-dir queries/results/verification
```

Comme les autres lanceurs, le script utilise `CORESE_HOME` et `JAVA_EXECUTABLE`.
Les options `--corese-home` et `--java-executable` sont prioritaires. Le Java embarqué
est préféré au Java du PATH si aucun exécutable n'est configuré.

Le contrôle vérifie toutes les cellules, clés métier, colonnes, valeurs absentes,
doublons et ordre des résultats ; les nombres sont normalisés avec `Decimal`.
Il vérifie aussi 26 cas de visibilité en exécutant le bloc SPARQL de Q3 avec des
entrées `VALUES` locales. Les empreintes portent uniquement sur les CSV/JSON,
les trois RDF et les requêtes utilisés ; les README et rapports tiers ne participent
pas à la réussite du calcul.

Les exports `run.json`, `q1.json`, `q2.json`, `q3.json`, `verification.json` et
`visibility_cases.json` sont régénérables sous `queries/results/`, ignoré par Git.
Les réponses attendues ont été vérifiées sans doublon, paire manquante ou
supplémentaire, cellule différente ni erreur de classement.

Le graphe contient 519 269 triplets : 50 905 dans `airports.ttl`, 446 351 dans
`routes.ttl` et 22 013 dans `weather.ttl`. La [validation RDF](../validation/PROCEDURE.md)
contrôle séparément sa structure et ses liens.

## Références historiques et LLM

Les anciennes Q2/Q4/Q6 correspondent aux Q1/Q2/Q3 actuelles.
Les [quatre références originales](history/README.md) sont conservées sans
modification ; l'ancienne Q1 est hors parcours officiel. Pour la vérifier :

```powershell
python -B queries/verify.py --include-historical-q1 --results-dir queries/results/with-history
```

Elle produit `historical_q1.json` (14 563 paires). Les dossiers LLM conservent leurs
identifiants, prompts et empreintes d'origine, sur le RDF antérieur de 517 909 triplets.
Leurs requêtes enregistrées ont aussi été exécutées sur le RDF corrigé : Q1/Q3
restent équivalentes après revue d'alias ; Q2 conserve son échec de déduplication.
Voir [l'évaluation expérimentale](../nl2sparql/EVALUATION.md).
