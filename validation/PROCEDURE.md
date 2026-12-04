# Validation RDF avec Corese

Depuis la racine du dépôt :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File validation/run-corese.ps1
```

Le lanceur utilise Corese 4.6.5 et ses bibliothèques dans l'installation Corese GUI.
Il parse chaque Turtle, puis charge les trois fichiers dans un même graphe par
défaut en mémoire, sans inférence RDFS. Le graphe est libéré à la fin ; aucun
serveur ni endpoint HTTP n'est nécessaire.

`CORESE_HOME` désigne le dossier contenant `app/`. `JAVA_EXECUTABLE` choisit Java ;
sinon le runtime embarqué est utilisé, puis le Java du PATH. Les options
`-CoreseHome` et `-JavaExecutable` sont prioritaires. Le JAR GUI est exclu du
classpath car sa configuration produit des journaux dans le répertoire courant.

## Contrôles

- Syntaxe Turtle, IRI absolues et motifs de nommage.
- Datatypes et formes lexicales, nombres finis, dates UTC.
- Cardinalités des liens de routes et observations, absence de cibles orphelines.
- Concordance des IRI avec les codes ICAO et dates.
- Plages des coordonnées, distances, arrêts et vents.
- Comptages et traversée SPARQL route → aéroport → observation.
- Empreintes des trois entrées RDF avant/après chargement.

Le rapport complet est écrit dans `validation/report.json` et remplacé à chaque
passage. `passed: true` signifie que ces contrôles passent ; il ne signifie pas
que toutes les propriétés sont présentes ni que le graphe représente une météo actuelle.

| Fichier | Triplets | Ressources |
|---|---:|---:|
| `airports.ttl` | 50 905 | 4 662 aéroports |
| `routes.ttl` | 446 351 | 63 850 liaisons |
| `weather.ttl` | 22 013 | 2 746 observations |
| Total | **519 269** | **71 258** |

Le modèle conserve les codes pays/continent `NA` et publie l'élévation en pieds
avec `ex:elevationFeet`. La météo couvre 2 746 des 4 662 aéroports, avec une seule
observation par station dans l'instantané du 30 novembre 2026. Les attributs
facultatifs peuvent manquer ; les visibilités sont des chaînes dont `6+` et `10+`.

## SELECT technique facultatif

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File validation/run-corese.ps1 -QueryFile validation/counts.rq
```

Cette option exécute un fichier SELECT local de confiance et ajoute ses résultats
au rapport. Elle n'applique pas la politique AST du prototype destinée aux sorties LLM.
Pour les trois questions métier et leur contrôle indépendant :

```powershell
python -B queries/verify.py
```

Les deux parcours vérifient des propriétés différentes et ne dépendent pas de leurs
rapports respectifs. Aucun appel LLM n'est effectué.
