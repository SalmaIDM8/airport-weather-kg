# Validation après le lot 1 — 5 décembre 2026

Le validateur utilise désormais `ex:elevationFeet` (float, pieds) à la place de
`schema:elevation`. Les codes pays `NA` (14) et continent `NA` (1 346) sont restaurés.
Le graphe corrigé réellement chargé et validé contient 519 269 triplets : 50 905 aéroports,
446 351 routes et 22 013 météo ; les effectifs de ressources restent 4 662,
63 850 et 2 746. Les noms « aéroports/routes/météo » désignent ici les fichiers RDF.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\validation\run-corese.ps1
```

Le passage du lot 1 est réussi (`passed: true`), sans anomalie des contrôles exécutés.
Cette commande remplace le rapport local `validation/report.json`. Les références
métier sont maintenant Q1/Q2/Q3 et se vérifient avec `queries/verify.py`.
L'exécution RMLMapper utilise les CSV/JSON figés ; aucune nouvelle collecte n'est requise.

Le document ci-dessous conserve l'audit du 2 décembre : ses volumes et constats
`NA` décrivent le RDF antérieur, et non le résultat corrigé du lot 1.

---

# Validation RDF et interrogation locale avec Corese

Audit du 2 décembre 2026. Cette étape porte uniquement sur l'infrastructure RDF.
Aucune requête de compétence Q1/Q2/Q4/Q6 n'est créée ou exécutée.

## Environnement constaté

| Outil | Constat local |
| --- | --- |
| Python | 3.11.9, pip 24.0 ; Python n'est pas nécessaire au validateur |
| Dépendances du Python courant | RDFLib, pyparsing, pandas, requests, pySHACL, pyoxigraph et SPARQLWrapper absents |
| Java du PATH | Oracle Java 21.0.6 ; JDK présent dans `C:\Program Files\Java\jdk-21` |
| Corese | GUI 5.0.1 installé dans `C:\Program Files\Corese GUI` ; moteur `app/corese-core-4.6.5.jar` |
| Java embarqué Corese | Temurin 25.0.2, avec le compilateur nécessaire au lancement d'un fichier source Java |
| RMLMapper | JAR absent du dépôt et aucun fichier correspondant trouvé dans les emplacements locaux inspectés ; pas nécessaire pour charger les sorties existantes |
| Autres outils | Exécutables Maven et Docker présents ; disponibilité d'un service Docker ou d'un autre triplestore non établie |

Corese n'est pas une commande du PATH, mais son installation et ses bibliothèques sont utilisables.
Le support local `../3 RMLMapper Hands-on.pdf`, page 3, cite Corese GUI parmi les outils proposés.
Les quatre supports PDF sont situés dans le répertoire parent du dépôt.
Aucune installation ni aucun téléchargement n'a été effectué.

## Reproduire le chargement et la validation

Depuis la racine du dépôt, dans PowerShell :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\validation\run-corese.ps1
```

Cette commande :

1. Utilise les bibliothèques Corese déjà installées et le Java embarqué.
2. Parse séparément les trois `output/*.ttl` avec le parseur Turtle Corese.
3. Recharge ces trois fichiers dans **un même graphe par défaut explicite** du triplestore natif Corese, sans inférence RDFS.
4. Inspecte les termes RDF, les propriétés et les références entre ressources.
5. Exécute les huit tests SPARQL techniques décrits plus bas.
6. Vérifie les empreintes des trois Turtle avant/après et écrit `validation/report.json`.

Le paramètre `ExecutionPolicy Bypass` s'applique uniquement au processus PowerShell lancé ; il ne modifie pas la politique système.
Le lancement en mode source Java ne produit pas de `.class` dans le dépôt.
Le JAR de l'interface GUI est exclu du classpath pour éviter sa création automatique de journaux dans le répertoire courant.

Pour exécuter également le fichier de comptage technique autonome :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\validation\run-corese.ps1 -QueryFile .\validation\counts.rq
```

Cette seconde commande a également été exécutée avec succès. `counts.rq` peut servir de test dans le client Corese GUI après chargement des trois fichiers.
Le paramètre `-QueryFile` accepte un fichier SELECT local ; les formes UPDATE, CONSTRUCT et DESCRIBE sont refusées.
Les résultats sont affichés et enregistrés dans `additional_select` du rapport.

En cas d'installation à un autre emplacement, utiliser `-CoreseHome 'chemin-vers-Corese-GUI'`.
Le lanceur vérifie la présence de `corese-core-4.6.5.jar` et ne télécharge rien si ce fichier manque.
Il est aussi possible de préciser `-JavaExecutable 'chemin-vers-java.exe'` ; la configuration effectivement testée utilise le Java 25.0.2 embarqué.

**Nature de la solution :** chargement réel dans le triplestore natif Corese **en mémoire**, via son API Java et son moteur SPARQL. Ce n'est pas RDFLib.
Le dataset est reconstruit à chaque invocation puis libéré à la fin ; il n'y a ni persistance disque du graphe, ni endpoint HTTP, ni serveur laissé en arrière-plan.
Le script fournit ainsi un chargement et une interrogation reproductibles sans service supplémentaire.

## Résultats effectivement obtenus

| Entrée | Syntaxe Turtle | Triplets RDF réels | Type | Ressources distinctes |
| --- | --- | ---: | --- | ---: |
| `output/airports.ttl` | Parse réussi | 49 545 | `schema:Airport` | 4 662 |
| `output/routes.ttl` | Parse réussi | 446 351 | `schema:Flight` | 63 850 |
| `output/weather.ttl` | Parse réussi | 22 013 | `sosa:Observation` | 2 746 |
| Union, graphe par défaut | Chargement réussi | **517 909** | Trois types ci-dessus | **71 258** |

Ces nombres proviennent du graphe parsé, et non d'un comptage de lignes Turtle.
Aucun blank node ni IRI relative/invalide n'a été observé parmi les termes contrôlés.
Le graphe par défaut est nommé en interne par Corese `http://ns.inria.fr/corese.core.kgram/default`.

IRI des sujets :

```text
http://example.org/aviation/airport/{ICAO à quatre lettres}
http://example.org/aviation/route/R{six chiffres}
http://example.org/aviation/weather/{ICAO}/{horodatage encodé}
```

Tous les sujets typés suivent ces motifs sur l'instantané actuel. Les IRI météo encodent les deux-points en `%3A`.
La concordance entre IRI d'aéroport et `schema:icaoCode`, ainsi qu'entre IRI météo, aéroport et `sosa:resultTime`, est vérifiée par un test SPARQL 1.1.

| Relation | Triplets | Aéroports cibles distincts | Cibles orphelines |
| --- | ---: | ---: | ---: |
| `schema:departureAirport` | 63 850 | 2 763 | 0 |
| `schema:arrivalAirport` | 63 850 | 2 759 | 0 |
| `ex:observedAtAirport` | 2 746 | 2 746 | 0 |

Chaque route a exactement un départ et une arrivée ; chaque observation a exactement un aéroport et une date de résultat.
Aucune propriété du graphe actuel n'a plusieurs valeurs pour un même sujet.
Les liens reposent sur l'identité des IRI ICAO ; pas sur une inférence ou une jointure RML exécutée pendant cette validation.

### Datatypes et valeurs

| Propriétés | Datatype réellement lu |
| --- | --- |
| Coordonnées, élévation aéroport, distance | `xsd:float` |
| `ex:stops` | `xsd:integer` |
| Température, vent, rafales | `xsd:decimal` |
| `sosa:resultTime` | `xsd:dateTime` |
| Codes, noms, catégories, visibilité brute, METAR brut | `xsd:string` |

Aucune divergence avec les datatypes des mappings, aucun nombre non fini et aucun littéral typé mal formé n'ont été détectés par les contrôles exécutés.
Les 2 746 dates sont également lisibles comme instants UTC par Java.
Plages observées : distance 18–13 808 km ; arrêts 0–1 ; température −30 à 43 °C ; vent 0–51 nœuds ; rafales 12–60 nœuds.
Les contrôles de plages exécutés portent sur les coordonnées, la positivité des distances, les arrêts entiers non négatifs et les vents/rafales non négatifs. Ce ne sont pas des validations opérationnelles aéronautiques.

### Tests SPARQL réellement exécutés

Les textes et résultats complets figurent dans `technical_sparql_tests` du rapport :

1. Nombre d'aéroports : **4 662**.
2. Nombre de routes : **63 850**.
3. Nombre d'observations : **2 746**.
4. Nombre de triplets dans le graphe par défaut : **517 909**.
5. Traversée technique sur la seule route `R000001` : arrivée `airport/UWKD`, observation `weather/UWKD/2026-11-30T06%3A00%3A00.000Z`, date `2026-11-30T06:00:00.000Z`.
6. Anomalies de cardinalité des liens et dates obligatoires : **0**.
7. Incohérences entre IRI et identifiants/dates : **0**.
8. Violations des plages numériques contrôlées : **0**.

Les agrégations, sous-requêtes, `VALUES`, `HAVING` et `ENCODE_FOR_URI` ont ainsi été utilisés par le moteur.
Le SELECT autonome `counts.rq` a rendu les trois nombres attendus.
Ces résultats valident les opérations techniques exercées, pas l'intégralité de la conformité SPARQL 1.1 du moteur.

## Anomalies de qualité et limites, sans correction

Le statut `passed: true` du rapport signifie que les contrôles structurels/techniques passent. Il ne signifie pas que les données sont complètes ou que leur interprétation métier est validée.

### Impact fort sur certaines futures sélections

- **Visibilité textuelle :** 803 littéraux numériques ordinaires, 1 192 `6+` et 691 `10+` ; 60 observations sans propriété de visibilité. Une comparaison numérique complète exige de définir le sens des suffixes, sans les confondre avec des nombres RDF mal typés : le datatype actuel est bien une chaîne, conformément au mapping.
- **Perte de `NA` :** 1 346 aéroports sans continent et 14 sans pays dans le RDF. La comparaison CSV brut/préparé par ICAO, réalisée en lecture seule pendant l'audit, confirme que les valeurs brutes correspondantes sont toutes `NA`. Le script de prétraitement utilise la politique de valeurs manquantes par défaut de pandas. Ce problème de qualité ne rend pas les Turtle invalides.
- **Temporalité et couverture :** météo du 30 novembre 2026, observations de `05:20Z` à `06:30Z`, collecte à `06:31:28Z`. Seulement 2 746 des 4 662 aéroports ont une observation. Absence d'observation et absence de catégorie IFR/LIFR ne sont pas équivalentes, notamment pour la Q4 reformulée.

### Données absentes à prendre en compte

| Ressources | Propriétés absentes |
| --- | --- |
| Aéroports | 203 IATA, 126 municipalités, 48 élévations, ainsi que les pays/continents ci-dessus |
| Routes | 599 noms de compagnie ; aucun départ, arrivée, code compagnie, arrêt ou distance manquant |
| Observations | 10 températures, 14 vents, 2 557 rafales, 60 catégories, 60 visibilités |

Le détail reproductible par propriété est dans `resources` du rapport.

### Limites sémantiques et informations complémentaires

- Les ressources `schema:Flight` sont des liaisons enregistrées, sans vol daté ni preuve d'activité commerciale actuelle. La syntaxe RDF ne valide pas ce choix de classe sur le plan métier.
- Compter une liaison par compagnie, un couple orienté d'aéroports ou une destination donne des mesures différentes. Les identifiants de routes sont séquentiels.
- Les unités sont indiquées par les noms des propriétés ou des colonnes, sans modèle d'unités explicite ; élévation RDF en pieds, élévation du JSON météo en mètres.
- Le champ source `airline_iata` mélange 544 codes distincts de deux caractères et cinq de trois caractères. Cela ne bloque pas la nouvelle Q4 qui classe les liaisons.
- Certains champs météo **non projetés dans le RDF** ont des échelles suspectes, notamment `maxT_c` entre −217 et 311 malgré son suffixe. Ce constat supplémentaire vient du JSON lu pendant l'audit ; il ne concerne pas `ex:temperatureCelsius`, qui varie de −30 à 43 dans le RDF.
- Aucun capteur/procédure SOSA complet, modèle de risque ou effet des conditions sur l'exploitation d'une liaison n'est établi par les données.

Ces constats complémentaires sur les CSV/JSON ne sont pas tous recalculés par le validateur RDF : celui-ci lit uniquement les trois Turtle. Aucune validation SHACL ou preuve de conformité complète aux vocabulaires n'est revendiquée.

## Fichiers et portée

Fichiers créés uniquement sous `validation/` :

- `ValidateRdf.java` : parseur/chargement Corese, contrôles et tests techniques.
- `run-corese.ps1` : lanceur local, sans installation.
- `counts.rq` : SELECT technique autonome.
- `report.json` : résultats réels, textes des tests, empreintes SHA-256, datatypes et valeurs absentes ; remplacé à chaque exécution.
- `PROCEDURE.md` : ce document.

Les données, mappings, Turtle, scripts existants, `README.md` et `requirements.txt` restent inchangés.
Aucun commit, ajout à l'index, changement de branche ou push n'a été effectué.
Aucun blocage d'infrastructure n'a été détecté pour commencer ultérieurement l'écriture des requêtes. Les limites métier ci-dessus restent à traiter dans leur interprétation ; cette étape ne les corrige pas et ne commence pas les competency questions.
