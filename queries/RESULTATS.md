# Requêtes de compétence de référence — 4 décembre 2026

Le rendu comporte exactement **trois competency questions officielles : Q2, Q4 et Q6**. Q1 reste un complément historique, avec sa référence et son expérience LLM conservées. Les références ont été compilées et exécutées par **Corese 4.6.5**, avec le Java 25.0.2 embarqué dans l'installation Corese GUI 5.0.1. Les trois Turtle sont chargés dans un unique graphe par défaut explicite, sans inférence RDFS : **517 909 triplets**, 4 662 aéroports, 63 850 routes et 2 746 observations.

Aucune requête ne contient de `LIMIT`. Les résultats complets sont exportés en JSON. Le contrôle indépendant compare **toutes les lignes et toutes les cellules** aux CSV préparés et au JSON météo, et vérifie les colonnes, l'unicité métier, les valeurs absentes et l'ordre des résultats.

## Résultats réellement retournés

| Requête | Unité | Lignes Corese | Référence / contrôle indépendant | Doublons métier |
| --- | --- | ---: | --- | ---: |
| `q2.rq` | Destination distincte depuis LFPG, sans escale | **236** | Conforme ; **222** avec observation | 0 |
| `q4.rq` | Couple orienté avec au moins une catégorie IFR/LIFR connue | **9 362** | Nouvelle référence, identique au calcul indépendant | 0 |
| `q6.rq` | Couple orienté satisfaisant les critères, visibilité exacte ou borne inférieure admissible | **8 703** | Conforme à l'audit incluant les suffixes et aux sources | 0 |

Aucune paire manquante ou supplémentaire, aucune cellule différente et aucun écart de colonnes n'ont été détectés par la comparaison complète.

La référence complémentaire `q1.rq` avait également retourné **14 563 paires** conformes. Elle n'est plus exécutée par défaut. Les expériences LLM sont distinctes de ces références : Q2 et Q6 sont conformes après revue d'alias ; Q4 conserve **16 793 lignes pour 9 362 paires**, soit **7 431 lignes excédentaires**. Voir le [rapport expérimental](../nl2sparql/EVALUATION.md).

Les prédicats utilisés ont été vérifiés dans les trois mappings et les Turtle existants : `schema:departureAirport`, `schema:arrivalAirport`, `schema:icaoCode`, `schema:name`, `ex:stops`, `ex:distanceKm`, `ex:observedAtAirport`, `ex:flightCategory`, `ex:temperatureCelsius`, `ex:windSpeedKnots`, `ex:visibilityStatuteMilesRaw` et `sosa:resultTime`. Les jointures reposent sur les IRI ICAO partagées.

## Q1 — Complément historique, hors des trois questions officielles

La sous-requête déduplique les couples d'aéroports avant la jointure météo. Le `SELECT DISTINCT` final conserve les catégories et les deux dates, ainsi que les codes et noms : il ne choisit pas arbitrairement une observation avec `SAMPLE` ou `MAX`.

Sur l'instantané actuel, il existe une seule observation par station ; les **14 563 lignes** sont donc bien 14 563 couples orientés distincts. Aucune valeur retournée n'est manquante. Si plusieurs observations sont ajoutées un jour, des différences de catégories ou de dates resteront visibles ; le vérificateur signalera alors la multiplicité plutôt que de choisir silencieusement une observation.

Exemple vérifié : **LFPG → BIKF**, Charles de Gaulle → Keflavik, **LIFR → MVFR**, observations toutes deux à `2026-11-30T06:00:00.000Z`.

## Q2 — LFPG, destinations et météo facultative

Le paramètre de départ est la ligne `VALUES ?departureIcao { "LFPG" }`. Le filtre `ex:stops 0` est obligatoire. La relation météo et chacun de ses attributs sont dans des blocs `OPTIONAL` ; les destinations sans observation sont conservées.

- **236 destinations**, dont **222 avec observation** et **14 sans observation**.
- Catégorie, vent et date absents sur les mêmes 14 lignes.
- Température absente sur **16 lignes** : ces 14 destinations plus deux observations sans température.
- Les codes et noms de destination sont tous renseignés.

Exemples contrôlés :

- **BIKF**, Keflavik : MVFR, 1 °C, 7 nœuds, `2026-11-30T06:00:00.000Z`.
- **DBBB**, Cotonou : destination conservée ; catégorie, température, vent et date non liés (`null` dans l'export).

Le vérificateur compare la version de référence paramétrée sur LFPG. Un changement du paramètre nécessite d'adapter ce contrôle attendu ; la requête elle-même est facilement paramétrable.

## Q4 — Classement des liaisons, jamais des compagnies

Le score compte les **catégories IFR/LIFR connues** aux deux extrémités. `IF` et `COALESCE` permettent à une catégorie absente de ne pas contribuer au score ; la catégorie reste non liée dans la sortie. Cette contribution nulle ne signifie ni VFR ni météo favorable.

| Score | Couples orientés |
| --- | ---: |
| **2** | **919** |
| **1** | **8 443** |
| **Total** | **9 362** |

Le tri a été contrôlé sur toutes les lignes : score décroissant, puis distance décroissante ; codes ICAO comme critères secondaires stables.

**Distances :** aucune divergence pour un même couple orienté parmi les **34 758 couples** des CSV préparés. Le contrôle SPARQL sur le RDF confirme également **zéro couple à distances multiples**. Aucun `MIN`, `MAX` ou choix arbitraire de distance n'est utilisé. Le lanceur s'arrête si ce problème apparaît lors d'une exécution ultérieure.

Exemples réellement retournés :

| Départ → arrivée | Noms abrégés | Catégories | Score | Distance km |
| --- | --- | --- | ---: | ---: |
| CYYZ → OPKC | Toronto Pearson → Jinnah | IFR → IFR | 2 | 11 670 |
| OPKC → CYYZ | Jinnah → Toronto Pearson | IFR → IFR | 2 | 11 670 |
| CYYZ → OPLA | Toronto Pearson → Allama Iqbal | IFR → LIFR | 2 | 11 247 |
| CYYZ → VHHH | Toronto Pearson → Hong Kong | IFR → VFR | 1 | 12 548 |
| CYYZ → HAAB | Toronto Pearson → Addis Ababa Bole | IFR → non renseignée | 1 | 11 501 |

**671 liaisons retenues ont une catégorie inconnue à une extrémité** : 329 au départ, 342 à l'arrivée. Elles ont un score de 1 car une extrémité est connue IFR/LIFR. Ce score décrit l'information observée, sans affirmer que l'autre extrémité est favorable. Une absence de catégorie peut provenir d'une observation absente ou d'une catégorie non renseignée.

## Q6 — Visibilité exacte et borne inférieure

La requête impose `stops = 0`, distance `< 1000`, vent `< 15`, visibilité `>= 5` et une date d'observation renseignée. Les propriétés de mesure sont obligatoires : aucune absence n'est remplacée par zéro.

La sémantique retenue pour cette finalisation est : une valeur ordinaire est une mesure exacte ; `n+` exprime une borne inférieure en miles terrestres. La requête ne transforme donc pas `6+` en une mesure exacte de 6 miles.

Le format accepté est `^[0-9]+([.][0-9]+)?[+]?$`. Un `IF` teste ce format **avant la conversion** en `xsd:decimal`, même si le moteur réordonne les filtres. Seul un `+` final est retiré pour lire sa borne. Les entrées non reconnues restent des chaînes, rejetées par `isNumeric`, et les entrées absentes restent non liées. Rien n'est remplacé par zéro. Le test numérique final est `>= 5` dans les deux cas : une borne `4+` est exclue car elle ne garantit pas 5 miles.

La sortie conserve `visibilityRaw`. L'ancienne colonne `visibilityMiles` est remplacée par :

- `visibilityMinimumMiles` : valeur exacte pour une entrée ordinaire, borne minimale garantie pour une entrée `n+` ;
- `visibilityIsLowerBound` : `true` pour `n+`, `false` pour une mesure exacte.

Les autres filtres, les jointures et la déduplication restent inchangés.

| Visibilité dans les résultats | Couples orientés |
| --- | ---: |
| Valeurs numériques ordinaires, exactes | **1 047** |
| `6+`, borne inférieure | **5 579** |
| `10+`, borne inférieure | **2 077** |
| **Total Corese et calcul indépendant** | **8 703** |

- Toutes les valeurs requises sont renseignées ; **aucun doublon métier**.
- Aucune paire manquante/supplémentaire ni cellule différente par rapport au calcul indépendant CSV/JSON.
- Aucun format invalide ou seuil de visibilité inférieur à 5 n'est retourné.
- Exemple : **LFPG → LFLL**, Charles de Gaulle → Lyon Saint-Exupéry : **412 km**, **3 nœuds**, **5,59 miles**, observation à `2026-11-30T06:00:00.000Z`.
- Exemple : **LFPG → LIPE**, Charles de Gaulle → Bologna : **830 km**, **3 nœuds**, **5,59 miles**, observation à `2026-11-30T06:20:00.000Z`.

### Cas de test, sans ajout au dataset

Le lanceur extrait le bloc de visibilité de `q6.rq` et l'exécute tel quel dans Corese sur des bindings locaux `VALUES`. Aucun triplet de test n'est inséré. Les résultats sont vérifiés en Python contre des attentes explicites indépendantes du parseur : **26 cas passent**.

| Entrée de test | Résultat Corese attendu et obtenu | Interprétation si retenue |
| --- | --- | --- |
| `4+` | Exclue | Borne insuffisante |
| `5+` | Retenue | Minimum 5, borne inférieure |
| `6+` | Retenue | Minimum 6, borne inférieure |
| `4.5` | Exclue | Mesure inférieure à 5 |
| `5` | Retenue | Mesure exacte de 5 |
| `10+` | Retenue | Minimum 10, borne inférieure |
| `null` / binding absent | Exclu | Aucune mesure disponible |

Les tests génériques incluent aussi `5.5+`, `10.25+` et `5.0` (retenus), ainsi que `4.99+`, `0+`, `0`, `abc`, `5-`, `5++`, `-5`, `+5`, les espaces périphériques, `5e0`, `NaN`, le texte `null`, une chaîne vide, `4` et `5/1` (exclus). Le suffixe `-` n'est pas pris en charge.

**Limites restantes :** la grammaire accepte uniquement les entiers/décimaux en notation ordinaire et un éventuel `+` final. Les fractions, notations scientifiques et autres formats sont rejetés. Une borne inférieure sous 5 ne permet pas de décider que la visibilité réelle atteint 5 ; elle reste donc exclue. Les limites temporelles du jeu de données ne changent pas.

## Reproduire et consulter les résultats

Depuis la racine du dépôt :

```powershell
python -B queries/verify.py
```

Si Corese GUI est installé ailleurs :

```powershell
python -B queries/verify.py --corese-home "C:\chemin\vers\Corese GUI"
```

Le script utilise uniquement la bibliothèque standard Python et les JAR/Java déjà présents. Il ne lance pas `validation/run-corese.ps1`, car ce dernier remplacerait `validation/report.json` et afficherait tous les résultats. Les paramètres de chargement Corese déjà validés sont repris dans `RunQueries.java` ; **aucun fichier de validation existant n'est modifié**.

Le chargement est réalisé une seule fois pour les trois références officielles. Pour inclure Q1 explicitement : `python -B queries/verify.py --include-q1`. Les fichiers suivants sont régénérés uniquement sous `queries/results/` :

- `q2.json`, `q4.json`, `q6.json` : résultats complets, colonnes, datatypes, temps et empreinte de la requête ; `q1.json` uniquement avec `--include-q1`.
- `run.json` : moteur, volumes RDF, empreintes des trois Turtle, durée de chargement et contrôle des distances.
- `verification.json` : comparaison exhaustive, effectifs, valeurs absentes, exemples, scores Q4, répartition des visibilités Q6 et résultats des 26 cas de test.
- `visibility_cases.json` : entrées locales, requête reprenant le bloc de visibilité Q6 et résultats réellement retenus par Corese.

Ces exports locaux sont ignorés par `queries/.gitignore`. Aucun résultat de référence n'est tronqué. Les exports utilisent des chaînes lexicales pour les valeurs RDF et `null` pour les variables non liées ; la comparaison indépendante normalise les valeurs numériques avec `Decimal`.

`run.json` et `verification.json` indiquent les questions incluses dans le passage. Un éventuel ancien `q1.json` n'est ni supprimé ni réécrit par le passage officiel et ne doit pas être pris pour un résultat de ce passage.

Lors de l'harmonisation, le contrôle a été réellement relancé avec
`python -B queries/verify.py --results-dir queries/results/harmonisation-2026-12-04`
pour préserver tous les anciens exports. Q2/Q4/Q6 : **236 / 9 362 / 8 703 lignes**,
aucun doublon, aucune paire ou cellule différente ; **26 cas de visibilité passent**,
et les 28 fichiers contrôlés par ce script restent inchangés. Chargement :
17,997 s ; requêtes : 0,574 / 10,299 / 0,879 s. Ces durées sont celles de ce passage.

## Performances observées

Mesures historiques d'une exécution incluant Q1, sans garantie de répétabilité des durées :

| Opération | Durée |
| --- | ---: |
| Chargement des trois Turtle | 17,311 s |
| Q1, compilation et exécution | 1,186 s |
| Q2, compilation et exécution | 0,541 s |
| Q4, compilation et exécution | 9,846 s |
| Q6, compilation et exécution | 0,775 s |

Q4 est sensiblement plus lente sur ce passage. Aucun timeout ni échec d'exécution n'a été observé. Ces temps de requêtes n'incluent pas l'export JSON ou la comparaison Python.

## Portée et fichiers

Les observations appartiennent à l'instantané du **30 novembre 2026** ; les liaisons ne sont pas prouvées commercialement actives. Q1 n'impose pas de simultanéité supplémentaire entre les deux observations. Les deux sens d'une liaison restent distincts.

Inventaire historique des fichiers créés (les exports restent locaux) :

```text
queries/.gitignore
queries/q1.rq
queries/q2.rq
queries/q4.rq
queries/q6.rq
queries/RunQueries.java
queries/verify.py
queries/RESULTATS.md
queries/results/q1.json
queries/results/q2.json
queries/results/q4.json
queries/results/q6.json
queries/results/run.json
queries/results/verification.json
queries/results/visibility_cases.json
```

Historique : lors de la finalisation antérieure de Q6, **28 fichiers protégés** étaient inchangés ; `q6.rq`, les vérifications et ce document avaient alors été adaptés. Cette mention décrit cette ancienne phase, pas l'harmonisation actuelle. Depuis, le prototype LLM et ses expériences réelles sont documentés dans [nl2sparql](../nl2sparql/README.md).

Lors de l'harmonisation finale, les références Q1/Q2/Q4/Q6 restent strictement inchangées. Seuls le périmètre par défaut des lanceurs et la documentation sont adaptés : Q2/Q4/Q6 officielles, Q1 facultative. Aucun ajout à l'index, commit, push ni changement de branche.
