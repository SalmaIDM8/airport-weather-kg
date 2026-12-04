# Airport Weather Knowledge Graph

Ce projet relie des aéroports et des liaisons aériennes à des observations météo
METAR. Deux sources indépendantes sont intégrées : les CSV du jeu Kaggle
[« Global Flights, Airports & Airlines »](https://www.kaggle.com/datasets/darkmatternet/global-flights-airports-airlines/versions/1)
et le cache METAR d'[Aviation Weather](https://aviationweather.gov/data/cache/metars.cache.csv.gz).
Les fichiers fournis permettent de travailler hors ligne sur l'instantané du
30 novembre 2026 pour la météo.

## Pipeline et modèle

`CSV bruts → prétraitement Python → CSV préparés + JSON météo → RMLMapper → RDF → Corese/SPARQL → prototype NL → SPARQL`

Les aéroports sont filtrés sur les types medium/large et les codes ICAO à quatre
caractères. Les codes sont normalisés ; les extrémités des routes passent d'IATA
à ICAO. Les routes non raccordables, les boucles et les doublons sont retirés.
Les codes pays/continent `NA` sont conservés ; les champs vides restent absents.

Les trois mappings construisent les mêmes IRI `http://example.org/aviation/airport/{ICAO}`.
Les routes pointent vers ces IRI avec `schema:departureAirport` et
`schema:arrivalAirport` ; les observations avec `ex:observedAtAirport`.
`schema:Flight` représente ici une liaison enregistrée, sans preuve d'activité
commerciale actuelle. `sosa:resultTime` est la date d'observation et
`ex:elevationFeet` exprime l'élévation en pieds.

Le graphe contient **519 269 triplets**, **4 662 aéroports**, **63 850 routes** et
**2 746 observations**. Il est chargé dans un graphe par défaut Corese, sans inférence RDFS.

| Question officielle | Référence | Résultat |
|---|---|---:|
| Q1 — destinations sans escale depuis LFPG, avec météo facultative | [q1.rq](queries/q1.rq) | 236 destinations, dont 222 avec observation |
| Q2 — paires orientées avec au moins une extrémité IFR/LIFR, classées par score puis distance | [q2.rq](queries/q2.rq) | 9 362 paires |
| Q3 — sans escale, distance < 1 000 km, vent < 15 kt, visibilité garantie ≥ 5 statute miles | [q3.rq](queries/q3.rq) | 8 703 paires |

Les [résultats SPARQL](queries/RESULTATS.md) expliquent les valeurs absentes,
la déduplication et la visibilité `n+`. Les anciennes références Q2/Q4/Q6 correspondent
aux nouvelles Q1/Q2/Q3 ; l'ancienne Q1 est un [complément historique](queries/history/README.md).

## Provenance des sources

Le jeu Kaggle est publié par **DarkMatterNet**, identifiant
`darkmatternet/global-flights-airports-airlines`, **version 1**. Les
[métadonnées publiques](https://www.kaggle.com/api/v1/datasets/view/darkmatternet/global-flights-airports-airlines)
datent cette version du **9 avril 2026 à 06:26:50.237 UTC** et déclarent
OurAirports et OpenFlights comme sources amont. La licence affichée est
« Database: Open Database, Contents: © Original Authors ».

La comparaison avec l'[archive de la version 1](https://www.kaggle.com/api/v1/datasets/download/darkmatternet/global-flights-airports-airlines?datasetVersionNumber=1),
effectuée le 5 décembre 2026, confirme les fichiers bruts fournis : `airports.csv`
est identique octet par octet ; `routes.csv` ne diffère que par les fins de ligne.
Ils contiennent respectivement **85 116 aéroports** et **66 379 routes**.
Le troisième fichier du jeu, `airlines.csv`, n'est pas utilisé. La date du
téléchargement initial n'est pas conservée ; la date de version ne la remplace pas.

La seconde source est le **NOAA/NWS Aviation Weather Center**. Sa
[documentation](https://aviationweather.gov/data/api/#cache) référence le cache
`metars.cache.csv.gz`, actualisé chaque minute. Le script de collecte le convertit
en JSON et le restreint aux aéroports retenus. Le JSON fourni conserve
`fetched_at = 2026-11-30T06:31:28Z` ; ses observations vont de 05:20 à 06:30 UTC
ce jour-là. Le cache distant est évolutif : c'est le fichier local fourni qui
permet de reproduire cet instantané.

## Outils et configuration

- Python 3.11+ ; `python -m pip install -r requirements.txt` pour le prétraitement et la collecte.
- [Corese GUI 5.0.1](https://github.com/corese-stack/corese-gui/releases/tag/v5.0.1), avec `app/corese-core-4.6.5.jar` et ses dépendances.
  Les essais utilisent son Java compilateur embarqué 25.0.2.
- Java 21+ et [RMLMapper 8.1.0, JAR complet r380](https://github.com/RMLio/rmlmapper-java/releases/download/v8.1.0/rmlmapper-8.1.0-r380-all.jar) pour régénérer le RDF.

Les versions pandas et NumPy sont figées dans `requirements.txt` pour conserver
la sérialisation des coordonnées des CSV préparés. Des versions plus récentes
peuvent écrire des décimales légèrement différentes.

Depuis la racine du dépôt, sous PowerShell :

```powershell
# Facultatif si Corese est installé dans Program Files/Corese GUI :
$env:CORESE_HOME = 'chemin-vers-Corese-GUI'
# Facultatif : remplace le Java embarqué, puis le Java du PATH.
$env:JAVA_EXECUTABLE = 'chemin-vers-java'
```

Les trois lanceurs Corese acceptent ces variables. Les options explicites ou
chemins de profil sont prioritaires. Aucun outil n'est téléchargé automatiquement.
La procédure principale est testée sous Windows.

## Vérifier le graphe fourni, sans LLM

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File validation/run-corese.ps1
python -B queries/verify.py
```

Le premier contrôle la structure RDF ; le second compare toutes les lignes et
cellules des trois réponses avec un calcul indépendant CSV/JSON. Les rapports
locaux sont écrits sous `validation/report.json` et `queries/results/`.
Voir la [procédure Corese](validation/PROCEDURE.md).

## Reproduire le lifting

Les données préparées et les RDF sont déjà fournis. Pour les régénérer depuis les
sources figées, placer le JAR RMLMapper à la racine et exécuter :

```powershell
python scripts/preprocess_airports.py
java -jar rmlmapper-8.1.0-r380-all.jar --mappingfile mappings/airports_mapping.ttl --outputfile output/airports.ttl --serialization turtle
java -jar rmlmapper-8.1.0-r380-all.jar --mappingfile mappings/routes_mapping.ttl --outputfile output/routes.ttl --serialization turtle
java -jar rmlmapper-8.1.0-r380-all.jar --mappingfile mappings/weather_mapping.ttl --outputfile output/weather.ttl --serialization turtle
```

`python scripts/fetch_weather.py` est une collecte facultative : elle remplace
l'instantané météo par des observations plus récentes et change donc les résultats
attendus. Elle n'est pas nécessaire pour reproduire le rendu.

## Interroger en langage naturel

Le [prototype](nl2sparql/README.md) utilise GPT-OSS 120B via un Worker Cloudflare
public, sans compte ni clé côté professeur. La question et le schéma sont transmis
au modèle ; le RDF reste local. L'usage prévu ne comporte pas de données sensibles.
Le service dépend de sa disponibilité et de son quota gratuit.

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://noisy-band-ed0d.othmanegartani.workers.dev/generate'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json doctor
# Un appel LLM réel ; doctor n'en effectue aucun :
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json ask "Combien d'aéroports contient le graphe ?"
```

La méthode et les [résultats expérimentaux](nl2sparql/EVALUATION.md) sont conservés :
Q1 et Q3 sont équivalentes après revue d'alias sur l'instantané ; Q2 révèle un échec
de déduplication. Les questions sont guidées par un schéma et des règles métier explicites.

## Tests et livrable

Les [tests locaux](nl2sparql/TESTS.md) utilisent des transports LLM simulés.
`python -B nl2sparql/package_zip.py` prépare le ZIP dans `nl2sparql/dist/`, avec les
sources, données, RDF et preuves expérimentales. Les JAR, caches, exports locaux,
notes de développement et essais temporaires en sont exclus. Le rapport final
et les captures des trois requêtes sont à joindre au rendu.
