# Tests locaux

Depuis la racine, avec Python 3.11+, Corese 4.6.5 et Node pour le contrat JavaScript :

```powershell
python -B -m unittest nl2sparql.test_prototype nl2sparql.test_cloudflare -v
python -B -m unittest scripts.test_preprocess_airports -v
node --check nl2sparql/cloudflare/worker.js
node --test nl2sparql/cloudflare/test_worker.mjs
python -B queries/verify.py
```

Le test de prétraitement nécessite pandas. Les autres tests Python utilisent la
bibliothèque standard, Corese et, pour le contrat croisé, Node.
`CORESE_HOME` et `JAVA_EXECUTABLE` permettent de choisir l'installation.

## Ce que les tests vérifient

- Extraction d'un seul bloc SPARQL, conservation des réponses incomplètes et erreurs.
- Seuils mémoire Ollama, délai Corese et refus des résultats dépassant le plafond.
- Politique AST, y compris les motifs interdits imbriqués et les fonctions externes.
- Comparaison des valeurs, clés métier, doublons, absences météo, bornes de visibilité et classement.
- Relecture des expériences archivées avec correspondance Q2/Q4/Q6 → Q1/Q2/Q3.
- Contrat JSON entre Worker JavaScript et client Python, paramètres et prompt communs.
- Limites HTTP, erreurs/quota et transports simulés, sans génération distante.
- Conservation de `NA`, champs réellement vides et absence d'écriture lors des imports.
- Présence du lanceur PowerShell et des preuves utiles dans la sélection du ZIP.

Les tests créent leurs artefacts dans des répertoires temporaires supprimés en fin
de test. Corese est réellement utilisé pour la syntaxe et les SELECT locaux ; les
transports LLM sont simulés. Ces tests ne mesurent pas la qualité de génération du modèle.

`queries/verify.py` charge le RDF fourni et compare toutes les réponses officielles
aux CSV/JSON. Les effectifs attendus sont 236 / 9 362 / 8 703, avec 26 cas de visibilité.
Les résultats détaillés sont régénérables sous `queries/results/` et ne sont pas suivis.
Les expériences scientifiques originales, elles, restent sous `experiments/`.
