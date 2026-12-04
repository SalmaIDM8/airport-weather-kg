# airport-weather-kg

## Rendu universitaire : trois competency questions officielles

Les trois questions officielles sont **Q1, Q2 et Q3** (anciennes Q2, Q4 et Q6). Les trois sources sont intégrées
en RDF par RMLMapper, puis interrogées ensemble dans Corese. Les données météo
sont l'instantané du 30 novembre 2026 ; les routes sont des liaisons enregistrées,
sans preuve d'activité commerciale actuelle.

| Question | Référence vérifiée | Résultat sur l'instantané |
|---|---|---:|
| Q1 — Destinations sans escale depuis LFPG, avec météo facultative | [q1.rq](queries/q1.rq) | 236 destinations, dont 222 avec météo |
| Q2 — Liaisons orientées avec 1 ou 2 extrémités IFR/LIFR, dédupliquées et classées | [q2.rq](queries/q2.rq) | 9 362 paires : 919 de score 2 et 8 443 de score 1 |
| Q3 — Sans escale, distance < 1 000 km, vent < 15 kt, visibilité garantie >= 5 statute miles | [q3.rq](queries/q3.rq) | 8 703 paires |

[Vérification indépendante des références](queries/RESULTATS.md) :
`python -B queries/verify.py` exécute uniquement ces trois questions par défaut.
L'ancienne Q1 et sa requête restent conservées dans `queries/history/`, hors rendu
des trois questions officielles ; `--include-historical-q1` permet de la vérifier séparément.

Le [prototype NL → SPARQL](nl2sparql/README.md) utilise le profil Cloudflare
Workers AI / GPT-OSS 120B pour le parcours documenté, sans compte ni clé côté
utilisateur du Worker déjà déployé. L'ancien backend Ollama est conservé.
Le schéma du prompt a changé dans le lot 1 : le propriétaire doit remplacer
manuellement le code du Worker par `nl2sparql/cloudflare/worker.js` avant toute
nouvelle génération. Le client refuse explicitement l'ancien prompt ; aucun
déploiement ni nouvel appel LLM n'a été effectué pour ce lot.
Les [résultats expérimentaux et réserves sur le prompt](nl2sparql/EVALUATION.md)
distinguent les succès après revue d'alias (Q1 et Q3) de l'échec réel de Q2
(16 793 lignes pour 9 362 paires). L'expérience ancienne Q1 reste archivée ; aucune
requête générée n'a été réparée pour améliorer ces résultats.

## Airport & Route Data Preprocessing

The raw Kaggle dataset (`Global Flights, Airports & Airlines`) is preprocessed offline via `scripts/preprocess_airports.py` to produce clean, RML-ready files in `data/airports/`:

- **Scope & Filtering:** Restricted `airports.csv` to `large_airport` and `medium_airport` entries with valid 4-character ICAO codes (required to join with METAR weather observations).
- **Redundancy Removal:** Dropped the standalone `airlines.csv` table, keeping airline details (`airline_iata`, `airline_name`) only where tied to a recorded route in `routes.csv`, and removed unused metadata columns.
- **Identifier Harmonization:** Standardized airport codes to uppercase and mapped route endpoints from IATA (`src_iata`, `dst_iata`) to ICAO (`src_icao`, `dst_icao`) so all graph entities share a consistent ICAO-based IRI strategy.
- **Integrity & Deduplication:** Removed routes referencing filtered-out/missing airports, dropped self-loops and duplicates, and generated a unique `route_id` for each route.

### Usage
Place the raw Kaggle CSVs in `data/raw_airports_data/`, then run:
```bash
python scripts/preprocess_airports.py
```

## Generate the RDF Graph

From the project root, run RMLMapper with Java 21 or later to generate the airport, route, and weather data:

La version utilisée est [RMLMapper 8.1.0, JAR complet r380](https://github.com/RMLio/rmlmapper-java/releases/download/v8.1.0/rmlmapper-8.1.0-r380-all.jar).
Placer ce JAR à la racine (il est ignoré par Git). Les trois commandes réutilisent
les CSV/JSON fournis et remplacent les sorties ; elles ne contactent aucun LLM.

```powershell
java -jar .\rmlmapper-8.1.0-r380-all.jar --mappingfile .\mappings\airports_mapping.ttl --outputfile .\output\airports.ttl --serialization turtle
java -jar .\rmlmapper-8.1.0-r380-all.jar --mappingfile .\mappings\routes_mapping.ttl --outputfile .\output\routes.ttl --serialization turtle
java -jar .\rmlmapper-8.1.0-r380-all.jar --mappingfile .\mappings\weather_mapping.ttl --outputfile .\output\weather.ttl --serialization turtle
```

All three mappings use the airport IRI pattern `http://example.org/aviation/airport/{icao_code}`. Routes link their departure and arrival airports to these IRIs; weather observations link to the same airport IRIs with `ex:observedAtAirport`.

Le prétraitement conserve `NA` comme code pays/continent et garde les champs
vides manquants. L'élévation source est exprimée par `ex:elevationFeet`, en pieds,
sans modifier les valeurs. Le graphe corrigé compte **519 269 triplets**.
Les archives LLM décrivent toujours leur instantané original de 517 909 triplets.
