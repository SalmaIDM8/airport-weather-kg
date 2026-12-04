# Harmonisation finale — 4 décembre 2026

## État Git

Branche initiale et finale : `feature/sparql-queries`. Au départ : aucun fichier
suivi modifié ou indexé, uniquement `?? nl2sparql/`. À la fin :

```text
 M README.md
 M queries/RESULTATS.md
 M queries/RunQueries.java
 M queries/verify.py
?? nl2sparql/
```

Aucun ajout à l'index, commit, push ni changement de branche. Le module entier
était déjà non suivi avant l'harmonisation ; il comprend donc du travail antérieur
en plus des changements de cette phase.

## Modifications de cette phase

- `README.md`, `queries/RESULTATS.md`, `nl2sparql/README.md`,
  `nl2sparql/TESTS.md`, `nl2sparql/cloudflare/README.md` : état actuel, trois
  questions officielles, historique séparé et commandes cohérentes.
- `nl2sparql/cases.json` : seulement Q2/Q4/Q6, textes et numéros inchangés.
  Q1 est conservée à l'identique dans le nouveau `cases.extra.json`.
- `nl2sparql/__main__.py` : sélection explicite de Q1 complémentaire, erreur
  explicative si le fichier de cas ne contient pas la question ; distinction
  `success` / `success_after_alignment`.
- `nl2sparql/evaluation.py` : les alias ne sont que des propositions ; une
  correspondance explicite après revue est requise, sans choix arbitraire entre
  colonnes ambiguës ou partage d'une colonne entre plusieurs rôles.
- `nl2sparql/test_prototype.py`, `nl2sparql/test_cloudflare.py` : régressions sur
  la sélection, la prudence des alias, les verdicts archivés et leur classification.
- `queries/RunQueries.java`, `queries/verify.py` : seulement Q2/Q4/Q6 par défaut,
  Q1 avec `--include-q1`. `--results-dir` permet de vérifier sans écraser d'anciens
  exports ; le passage réel utilise un nouveau sous-dossier ignoré par Git.
- Nouveaux documents : `EVALUATION.md` (preuves et réserves), `HISTORIQUE.md`
  (ancien README copié octet par octet), le présent bilan et `COMMIT_FILES.txt`.

Les empreintes de **175 fichiers préexistants protégés** sont inchangées :
données, mappings, RDF, scripts de prétraitement, validation, quatre références,
prompts, Worker, profils de configuration et expériences archivées. Les anciens
exports locaux sont conservés. Douze fichiers préexistants ont été adaptés,
tous énumérés ci-dessus ; les autres créations sont les documents et cas séparés.

## Vérifications réellement effectuées, sans appel LLM

```powershell
python -B -m unittest nl2sparql.test_prototype nl2sparql.test_cloudflare -v
node --check nl2sparql/cloudflare/worker.js
node --test nl2sparql/cloudflare/test_worker.mjs
python -B queries/verify.py --results-dir queries/results/harmonisation-2026-12-04
```

- **30 tests Python réussis**, 79,752 s ; **12 tests JS réussis** et syntaxe JS valide.
- Corese 4.6.5 / Java 25.0.2 : **517 909 triplets**, uniquement trois références
  officielles exécutées par défaut ; Q2 **236**, Q4 **9 362**, Q6 **8 703** lignes.
- Comparaison exhaustive indépendante CSV/JSON : aucune paire ou cellule différente,
  aucun doublon, tri correct ; **26 cas de visibilité** passent dans Corese.
- `git diff --check` passe. Aucune génération réelle ni appel au Worker pendant
  cette phase. Les mentions de génération dans les tests sont des transports simulés.

## Bilan expérimental et limites

Q2 : équivalence vérifiée après revue d'alias, 236 destinations dont 222 avec météo.
Q4 : échec réel de déduplication, **16 793 lignes**, **9 362 paires**, **7 431 lignes
excédentaires** ; les paires et leurs autres valeurs sont correctes.
Q6 : équivalence vérifiée après revue d'alias, **8 703 paires**, avec les bornes `6+`
et `10+` correctement incluses. Q1 reste une réussite complémentaire archivée.
Les verdicts et résultats originaux ne sont pas réécrits.

Le [rapport d'évaluation](EVALUATION.md) décrit les limites : instructions de
score Q4 et de visibilité Q6 déjà détaillées dans le prompt, seul instantané et
seule génération par question, observations historiques, disponibilités et quotas
du Worker. Il faut présenter une traduction guidée, sans revendiquer une capacité
générale. Le prompt déployé n'est pas modifié.

Le profil sans `--config` reste Ollama pour préserver l'ancien prototype ; les
commandes principales indiquent explicitement `config.cloudflare.json`.
L'ancien ZIP sous `dist/` n'a pas été reconstruit et ne représente pas ce nouvel
état ; il est ignoré et ne fait pas partie du commit proposé.

## Premier commit proposé, non effectué

La [liste exacte des chemins](COMMIT_FILES.txt) comprend les quatre fichiers
suivis modifiés et tous les fichiers non ignorés du module `nl2sparql/`, y compris
les quatre expériences Cloudflare et les diagnostics antérieurs. Aucun fichier
déjà suivi et inchangé n'a besoin d'être ajouté de nouveau. Sont exclus :
`runs/`, `dist/`, `queries/results/`, caches, poids, outils/JAR et journaux `.log`.
Les JSON complets de réponse et de résultats constituent les preuves conservées.
Les fichiers proposés représentent environ 102 Mo non compressés, surtout les
résultats JSON archivés ; aucun poids de modèle n'est inclus.

Message recommandé :

```text
feat: finaliser Q2/Q4/Q6 et intégrer le prototype NL-SPARQL

Conserver Q1 et les expériences historiques, exiger la revue des alias,
documenter l'échec Q4 et les limites du prompting, vérifier les références
dans Corese sans nouvelle génération LLM.
```
