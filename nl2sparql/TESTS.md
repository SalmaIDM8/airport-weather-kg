# Lot 1 — 5 décembre 2026

Les références actuelles sont Q1/Q2/Q3 (anciennes Q2/Q4/Q6).
Les tests relisent les archives avec une correspondance locale explicite ; les
archives ne sont pas modifiées. Le volume RDF attendu après correction est
519 269 triplets. Les résultats du lot sont dans `queries/RESULTATS.md`.
Résultats : 31 tests Python du prototype, 1 test de prétraitement et 12 tests JS
réussis. Les transports LLM sont simulés ; Corese charge réellement le RDF corrigé.

```powershell
python -B -m unittest nl2sparql.test_prototype nl2sparql.test_cloudflare -v
python -B -m unittest scripts.test_preprocess_airports -v  # Python avec pandas
node --test nl2sparql/cloudflare/test_worker.mjs
python -B queries/verify.py --results-dir queries/results/lot1-2026-12-05
```

Les sections suivantes sont les comptes rendus historiques, avec les anciens
identifiants, volumes et prompts. Elles ne décrivent pas le contrat actif corrigé.

---

# État des vérifications du prototype

Cette fiche technique distingue les tests du code d'une vraie traduction par le modèle. Elle n'est pas le rapport universitaire final.

## Harmonisation finale — Q2, Q4, Q6 officielles

La suite `python -B -m unittest nl2sparql.test_prototype nl2sparql.test_cloudflare -v`
passe : **30 tests en 79,752 s**. `node --check` réussit et `node --test
nl2sparql/cloudflare/test_worker.mjs` passe **12 tests**. Aucun appel LLM : les
transports et `env.AI.run` sont simulés, tandis que le parseur, la politique AST
et les exécutions Corese sont réels.

Le test des références charge **517 909 triplets** et exécute seulement Q2/Q4/Q6,
avec **236 / 9 362 / 8 703 lignes**. Les tests supplémentaires vérifient le
périmètre officiel, l'accès explicite à Q1 complémentaire, les alias nécessitant
une revue, les correspondances ambiguës et l'issue `success_after_alignment`.
La relecture hors ligne des résultats archivés confirme les revues Q2 et Q6
et conserve l'échec Q4 (**16 793 lignes**, **7 431 lignes excédentaires**).

Le lanceur indépendant `python -B queries/verify.py --results-dir
queries/results/harmonisation-2026-12-04` a ensuite réellement exécuté les trois
références, sans écraser les anciens exports : mêmes effectifs, aucune paire
ou cellule différente, aucun doublon, tri correct et **26 cas de visibilité
validés dans Corese**. Les 28 fichiers protégés contrôlés par ce script restent
inchangés. Ses résultats et empreintes sont dans ce dossier local ignoré par Git.

Le [rapport d'évaluation actuel](EVALUATION.md) décrit les trois questions
officielles et Q1 complémentaire, avec les réserves sur le prompt. Les prompts,
le Worker, les paramètres, les références et les expériences restent inchangés.

**Les sections ci-dessous sont l'historique des étapes précédentes.** Leurs
comptes de tests et mentions de questions non encore tentées décrivent chacune
leur phase, et ne remplacent pas le bilan actuel ci-dessus.

## Q2 réelle Cloudflare après correction du User-Agent — 4 décembre 2026

L'ancien opener urllib prépare `Python-urllib/3.11` (reproduit hors ligne,
sans capture serveur de l'ancien appel). Le client déclare désormais
`airport-weather-kg-nl2sparql/1.0`, sans modifier les autres paramètres HTTP.
**11 tests Python ciblés passent avant le seul nouvel appel**, dont une
interception de l'en-tête après préparation effective d'urllib, sans réseau.

Le véritable appel Q2 reçoit **HTTP 200**, `finish_reason: stop`, **2 749 tokens**
et **129,97695922851562 Neurons** déclarés. Corese accepte et exécute la génération
et la référence : **236 destinations, dont 222 avec météo**, 14 sans météo et
220 températures renseignées. Le CLI conserve `manual_review` et son code 1,
car `obsTime` est un alias de date inconnu. La revue séparée aligne cette
colonne selon le SPARQL généré, puis retrouve toutes les valeurs identiques,
sans doublon ni destination manquante/supplémentaire. Aucun code du comparateur
ni aucune requête n'ont été modifiés pour obtenir ce constat.

[Traces complètes, commande et limite sur les observations sans date](experiments/q2-cloudflare-user-agent-2026-12-04/README.md).
Le Worker, les paramètres d'inférence, les prompts et les données restent
inchangés. Aucun autre appel LLM ni Q1/Q4/Q6 dans cette phase.

## Préparation Cloudflare GPT-OSS — vérifications du 4 décembre 2026

Le [profil Cloudflare et sa procédure](cloudflare/README.md) sont préparés
localement ; aucun déploiement ni appel distant de génération n'a eu lieu dans
cette phase. L'essai simple rapporté par l'utilisateur n'est pas assimilé à Q2.
Ollama et ses tests restent conservés.

- `node --check nl2sparql/cloudflare/worker.js` réussit ; **12 tests JS hors
  ligne passent** avec `env.AI.run` simulé (routes, tailles, paramètres fixes,
  erreurs/quota, réponses complètes/incomplètes, délai simulé et prompt exact).
- **24 tests Python ciblés passent**, dont les tests Ollama d'extraction/mémoire,
  le comparateur, la politique AST existante, le contrat JSON réellement émis
  sous Node et les nouvelles catégories d'issue du CLI sur fixtures.
- Corese a réellement chargé **517 909 triplets**, compté **4 662 aéroports**,
  distingué erreur de syntaxe et refus de politique, sans assouplissement des
  règles. Le test historique exécutant les quatre références complètes n'a
  pas été relancé ici ; aucun lot de competency questions n'a été exécuté.
- Les premiers tests ont révélé deux défauts dans les fixtures : cellules
  Corese synthétiques non typées et lecture d'un fichier UTF-8 avec l'encodage
  Windows implicite. Ils ont été corrigés dans le test ; la relance ciblée
  complète réussit. Ces résultats ne sont pas des réponses d'un LLM.
- La disponibilité effective du binding natif de fréquence sur le compte Free
  n'a pas été vérifiée. Le JS ne l'annonce actif que si le binding est présent.
- Après réception de l'extrait d'appel réussi fourni par l'utilisateur, le
  Worker a été réglé sur `reasoning: {effort: "low"}` avec `messages`. Les
  **12 tests JS et les 8 tests Python de contrat concernés ont repassé** après
  cet ajustement. Cette confirmation rapportée n'ajoute aucun appel réel ici.

Commande Python réellement exécutée :

```powershell
python -B -m unittest nl2sparql.test_prototype.ExtractionTests nl2sparql.test_prototype.EvaluationTests nl2sparql.test_prototype.CoreseTests.test_ast_policy nl2sparql.test_cloudflare -v
```

Les anciennes validations et expériences ci-dessous restent historiques.

## Kilo : premier appel directement sur Q2, migration non validée

La documentation officielle a confirmé l'accès anonyme aux modèles gratuits et la limite de 200 requêtes/heure/IP. Le catalogue public a répondu HTTP 200 avec 466 modèles, dont neuf identifiants `:free`. Les variantes GLM/MiniMax gratuites citées en exemple dans la documentation n'étaient pas présentes ; les identifiants réellement observés et leurs prix sont conservés dans `experiments/kilo-2026-12-04/models_response.json`.

Le **premier appel de génération Kilo a été une vraie demande Q2**, avec le prompt système, le schéma et la question existants, sans référence ni requête prédéfinie. Le candidat code `recursive/flint-v1.1:free`, à prix zéro dans le catalogue, a répondu HTTP 200 en **171,779 secondes**, avec un coût déclaré de **0**, mais `content: null` et `finish_reason: length`. Aucun SPARQL final n'a donc été extrait. Les 4 096 tokens de complétion annoncés atteignent le budget ; le compteur de raisonnement de 4 873 est incohérent avec ce total et n'est pas corrigé. Le raisonnement brut n'a pas été interprété comme une réponse finale.

Le candidat `particle-ai/particle-1:free`, choisi ensuite pour sa description de modèle de code économe en tokens (pas pour contourner un quota), a reçu HTTP 429, `admission_queue_timeout`, `limit_source: upstream_provider_shared_pool`, avec un délai de reprise explicite de 1 seconde. Une seule reprise sur le même identifiant a commencé **77,83 secondes après le début du précédent appel**, et a reçu la même erreur. Aucun autre fournisseur ni clé personnelle n'a été utilisé.

Les trois requêtes reprennent exactement les mêmes messages que l'essai local syntax-v2 ; les paramètres distants et leurs différences sont enregistrés dans chaque `prompt.json`. Il ne s'agit pas d'une comparaison contrôlée de modèles : le but était de vérifier une première génération réellement exploitable. L'effet d'un budget plus grand pour Flint n'a pas été mesuré. Aucun test artificiel « OK » n'a été effectué sur Kilo.

**Aucun fichier SPARQL final, aucune validation syntaxique de sortie Kilo ni exécution Corese n'est disponible.** Aucun résultat généré ne peut être comparé aux 236 destinations / 222 avec météo de la référence Q2. Q1/Q4/Q6 n'ont pas été lancées avec Kilo. Ces essais ne prouvent pas que tous les modèles Kilo échoueraient ; ils ne valident pas la viabilité et la reproductibilité de la solution envisagée dans les conditions observées.

La migration est donc arrêtée avant toute modification du backend. Le code Ollama, les contrôles mémoire, les prompts, la validation Corese, l'évaluation, les données et les références sont conservés. Le diagnostic, les réponses brutes et les commandes de reproduction se trouvent dans `experiments/kilo-2026-12-04/README.md`. Les modes `--dry-run` du script ont été testés sans appel supplémentaire ; aucune répétition automatique ni changement de routage n'est prévu. Le ZIP reste le prototype local enrichi des diagnostics, pas une livraison distante finalisée. Aucun compte, clé, paiement, installation, commit, push ou arrêt de processus n'a eu lieu.

## Vérification OVHcloud avant migration

Le 4 décembre 2026, le catalogue officiel et la documentation ont été consultés. L'URL `https://oai.endpoints.kepler.ai.cloud.ovh.net/v1` et le candidat `laguna-xs-2.1` ont été découverts dans ces sources, puis le catalogue `/v1/models` a été interrogé sans authentification : HTTP 200. Un POST minimal sans compte, clé ni Authorization a renvoyé HTTP 200 et le contenu final `OK`.

Le POST suivant, limité à une question sur les aéroports en France et à un schéma réduit, a renvoyé HTTP 429. Une seule reprise, **65,001 secondes après ce POST**, a reçu le même statut. Les en-têtes sont `x-ratelimit-limit-year: 1`, `x-ratelimit-remaining-year: 0`, `ratelimit-limit: 1` et `retry-after: 2390471` (environ 27,7 jours). La portée exacte du quota est inconnue ; cette restriction observée ne se réduit pas aux 2 appels/minute/IP/modèle annoncés dans la documentation.

**Décision : ne pas migrer une solution non vérifiée.** Aucun SPARQL distant n'a été obtenu, aucun résultat Corese distant ni comparaison de competency question n'est disponible. Le backend, sa configuration, les prompts et tests existants sont préservés ; aucune expérience Ollama ou donnée n'est supprimée. Aucun autre modèle, clé, compte ou service payant n'a été utilisé pour contourner ce blocage.

Les requêtes, réponses brutes, métadonnées et le diagnostic sont dans `experiments/ovh-preflight-2026-12-04/`. Le script de reproduction y prépare ou envoie une seule requête anonyme, sans reprise automatique ; seul son mode `--dry-run` a été testé après constat du long délai, sans nouvel appel réseau. Les tests techniques Corese précédents ne constituent pas une preuve du fonctionnement distant. Le ZIP reste une livraison du prototype local enrichie de ce diagnostic, pas la solution distante demandée.

## Second essai Q2 : explication syntaxique et exemple générique

### Inspection du premier échec : faits et hypothèses

L'inspection de `experiments/q2-3b-2026-12-04/prompt.json` confirme que le message système demandait déjà SPARQL 1.1, interdisait notamment FROM, imposait le vocabulaire fourni et précisait que les noms des variables de résultat n'étaient pas des propriétés RDF. Les cinq préfixes exacts et les relations étaient présents dans le schéma. La question utilisateur demandait explicitement de préserver les destinations sans météo. Il serait donc faux d'attribuer l'échec à une absence de ces informations.

En revanche, le contexte ne contenait aucun exemple complet de SELECT/WHERE ni illustration des variables `?nom`. Le schéma utilisait une description textuelle et des flèches pour les relations. **Hypothèse :** un modèle de code peut interpréter ce contexte de manière trop relationnelle, ou accorder trop de poids aux noms de colonnes suggérés. Un exemple concret et une opposition explicite à SQL pourraient aider. Ces causes ne sont pas démontrées ; les essais ne permettent pas d'isoler leurs effets respectifs.

La première réponse était complète (`done_reason: stop`), avec 1 328 tokens d'entrée et 296 de sortie, sous les limites de contexte et de génération. Aucune troncature de sortie n'a été observée : les contraintes de tokens n'expliquent pas directement le mélange SQL/SPARQL constaté.

### Modification minimale transmise au modèle

Seul `prompts/system.txt` a été enrichi : SPARQL 1.1 explicitement opposé à SQL ; utilisation des préfixes exacts déjà fournis par `schema.txt` ; variables commençant par `?` ; motifs sujet/prédicat/objet terminés par un point ; jointures par partage de variables ; projection de variables plutôt que de prédicats ; interdiction des formes SQL JOIN/ON, FROM table, projections avec virgules et table.colonne. Un rappel général d'OPTIONAL complète les règles existantes sur les données absentes.

L'exemple ajouté est uniquement `SELECT ?airportName WHERE { ?airport a schema:Airport . ?airport schema:name ?airportName . }`, précédé de `PREFIX schema: <https://schema.org/>`. Il liste des noms d'aéroports, sans routes, météo ni restriction sur LFPG ; il ne répond à aucune des quatre competency questions. Sa validation AST par Corese a réussi, sans exécution sur les données, dans `runs/20261204T071603Z_prompt_example_3872cd/`.

Le message utilisateur, `schema.txt`, le modèle/digest, les options d'inférence, le seuil mémoire, Corese et la politique de sécurité sont inchangés. Aucune requête de référence n'est fournie au LLM. Le diff intégral du contexte est conservé dans `experiments/q2-3b-syntax-v2-2026-12-04/prompt_change.txt` ; le message exact envoyé est dans `prompt.json`.

### Résultat réel et comparaison

Le contrôle a mesuré **3,592 Gio disponibles**, puis **3,601 Gio juste avant l'appel**, pour le seuil maintenu de 3 Gio. Une seule nouvelle génération a été lancée : `python -B -m nl2sparql evaluate --only q2`. Le modèle 3B a produit une réponse complète en **64,680 secondes**, avec **1 572 tokens d'entrée et 298 de sortie** (`done_reason: stop`). Aucun nouvel essai automatique ni réparation n'a été effectué.

| Observation | Premier prompt | Prompt enrichi |
|---|---|---|
| Variables SPARQL, bloc WHERE et motifs | Absents | Présents |
| SQL JOIN/ON et FROM table | Présents | Absents |
| Météo rattachée à la destination dans le texte | Non | Oui |
| Champs météo individuels dans OPTIONAL | Non | Oui |
| Syntaxe valide | Non : ligne 2, colonne 3 | Non : ligne 9, colonne 49 |
| Sortie générée exécutée | Non | Non |
| Référence Q2 exécutée | 236 destinations, dont 222 avec météo | 236 destinations, dont 222 avec météo |

Le motif rejeté est exactement `?route schema:departureAirport ex:airportType "large_airport" .` : il contient quatre termes. Le parseur échoue sur le littéral à la ligne 9, colonne 49 ; le statut reste `not_executable`. La validation structurelle complète et l'exécution de la sortie générée n'ont pas eu lieu. **Aucun résultat n'est disponible pour comparaison ligne à ligne ; il ne s'agit pas de zéro destination.**

L'inspection du texte révèle aussi `ex:Flight` au lieu de `schema:Flight`, l'usage de `sosa:` sans déclaration PREFIX, et l'absence de restriction sur LFPG. Le pattern d'observation reste obligatoire : même si les autres erreurs étaient corrigées, il ne préserverait pas les destinations sans observation. Ces conséquences sont une lecture de la requête ; aucune variante corrigée n'a été exécutée pour en mesurer l'effet.

Les formes utilisées sont donc plus proches de SPARQL, mais cet enrichissement ne suffit pas à obtenir une requête valide ou une réponse correcte à Q2. Deux générations, une par prompt, ne constituent ni une mesure générale de réussite ni une preuve de l'effet causal de chaque ajout. La validation continue de détecter les erreurs avant exécution ; les références ne sont pas utilisées pour forcer la sortie vers le résultat attendu.

Les traces locales sont dans `runs/20261204T071610Z_evaluate_37a4f7/`. La copie portable indépendante **`experiments/q2-3b-syntax-v2-2026-12-04/`** contient le nouveau système, le prompt envoyé, la question, la réponse brute, la requête extraite inchangée, les métadonnées, les entrées/sorties Corese, l'évaluation, la validation de l'exemple, le diff et `comparison.json`. Le premier essai et le blocage initial sont conservés sans modification. Q1/Q4/Q6 n'ont pas été lancées ; données, mappings et références sont inchangés.

## Premier essai réel : Q2 avec le modèle 3B

Le 4 décembre 2026 à 08:08 (Europe/Paris), la procédure existante a mesuré **3,285 Gio disponibles**, puis **3,296 Gio juste avant l'appel**. Le modèle configuré est resté `qwen2.5-coder:3b-instruct-q4_K_M`, avec le digest complet épinglé, le contexte de 4 096 tokens et le seuil de 3 Gio inchangés.

La seule commande d'expérimentation lancée est **`python -B -m nl2sparql evaluate --only q2`** : **un appel réel au LLM**, réponse complète (`done_reason: stop`), **1 328 tokens d'entrée et 296 tokens de sortie**, en **56,595 secondes** selon Ollama. Le bloc Markdown unique a été retiré par l'extracteur existant ; aucune correction de requête et aucune régénération n'ont eu lieu.

La sortie est **rejetée par le parseur Corese**, dès `ex:destinationIcao` en ligne 2, colonne 3. Elle utilise des constructions SQL (`JOIN … ON`, `table.colonne`, projections `IRI AS nom`) au lieu de patterns SPARQL avec variables. La validation structurelle complète et l'exécution de cette sortie n'ont donc pas eu lieu. Le statut d'évaluation est `not_executable`, pas un résultat de zéro ligne.

La **référence Q2 a été réellement exécutée** par Corese sur le graphe de **517 909 triplets** : **236 lignes et 236 ICAO de destination distincts**, dont **222 avec date d'observation et 14 sans météo**. Catégorie et vent sont présents pour 222 destinations ; la température est présente pour 220. Les résultats du LLM ne peuvent pas être comparés ligne à ligne, car sa requête est inexécutable.

L'inspection de la sortie révèle également des erreurs sémantiques potentielles, distinctes du rejet syntaxique : propriétés inventées `ex:destinationIcao` et `ex:observationTime` ; rattachement météo au départ au lieu de l'arrivée ; jointure obligatoire sans `OPTIONAL`, qui ne préserverait pas les destinations sans météo ; filtre sur le nom `Charles-de-Gaulle` au lieu du code LFPG. Le nom RDF réel est `Charles de Gaulle International Airport` (`output/airports.ttl`, ressource LFPG). Ces constats portent sur le texte généré : aucune version réparée n'a été exécutée pour en mesurer l'effet.

Les traces complètes sont dans `runs/20261204T070826Z_evaluate_64d75a/`. La copie portable sous **`experiments/q2-3b-2026-12-04/`** conserve question, prompt exact, réponse Ollama, requête extraite, métadonnées, requêtes transmises à Corese, résultats/erreurs Corese et évaluation. Son manifeste contient les paramètres, compteurs, comparaisons de référence et empreintes des fichiers copiés. Le journal Corese original reste dans le dossier local `runs/`.

**Portée :** l'appel LLM et le rejet d'une sortie réelle sont maintenant observés. Cet essai unique montre une confusion SQL/SPARQL et des erreurs de vocabulaire et de relations ; il ne mesure pas un taux général de réussite. Les 14 tests techniques restent distincts de cette expérimentation. Q1/Q4/Q6 n'ont pas été lancées ; données, mappings, références, prompts et paramètres sont inchangés.

## Historique : adaptation au modèle 3B

Le profil par défaut utilise désormais `qwen2.5-coder:3b-instruct-q4_K_M`, officiellement disponible à environ 1,9 Go. Le profil précédent est conservé dans `config.7b.json` avec son digest et son seuil de 7 Gio ; les prompts et questions sont préservés.

Le contrôle mémoire n'est plus une constante commune aux modèles : le seuil du profil 3B est de 3 Gio, avec un plancher supplémentaire de taille des poids + 0,5 Gio. `generation.json` conserve le seuil effectif et la mémoire libre avant l'appel. Le contexte passe à 4 096 tokens, le batch à 128, avec six threads CPU et au plus 2 048 tokens générés. Ce sont des estimations préventives, pas une consommation mesurée.

Lors de cette reprise, Windows indiquait 15,31 Gio physiques au total, environ 1,02 Gio disponibles et 10,54 Gio de capacité d'engagement disponible (limite totale 34,31 Gio, incluant la pagination). Cette dernière valeur n'est pas de la RAM physique libre et n'est pas utilisée pour contourner le contrôle mémoire. Le processeur est un Ryzen 5 7530U, avec 12 threads logiques. Ollama 0.40.19 était actif, aucun modèle chargé et seul le 7B présent sur disque.

Les six tests de la classe `ExtractionTests` ont réussi après l'adaptation, dont deux nouveaux : seuils différents pour les profils 3B/7B et refus avant appel HTTP lorsque la mémoire est insuffisante. Ils utilisent des réponses simulées et ne prouvent aucune traduction LLM.

La suite complète `python -B -m unittest nl2sparql.test_prototype -v` a ensuite réussi : **14 tests en 53,165 secondes**, incluant les 12 tests préservés. Corese a de nouveau obtenu **14 563 / 236 / 9 362 / 8 703 lignes** pour les quatre requêtes de référence, sur **517 909 triplets**. Ces nombres ne sont pas des résultats du modèle 3B.

Initialement, `python -B -m nl2sparql doctor` avait confirmé Corese, Ollama et le seuil du profil, puis signalé explicitement l'absence du modèle 3B. L'utilisateur a ensuite autorisé son téléchargement et libéré manuellement de la mémoire, en interdisant toute intervention sur les applications et services existants.

### Téléchargement autorisé et tentative réelle de lancement

Le téléchargement via `ollama pull qwen2.5-coder:3b-instruct-q4_K_M` est **terminé avec succès**, après vérification SHA-256 par Ollama. `/api/tags` confirme **1 929 912 626 octets** et le digest complet **`f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225`**, désormais épinglé dans `config.json`. `/api/show` confirme un modèle Qwen2, Q4_K_M, avec **3 085 938 688 paramètres** (libellé arrondi `3.1B` dans l'API). Ollama reste en version 0.40.19. Le profil 7B et ses poids sont conservés.

Après téléchargement, `doctor` a réussi et affiché 2,581 Gio de RAM libre. La commande **`python -B -m nl2sparql evaluate --only q2`** a ensuite été exécutée : elle a renvoyé un code de sortie 1, avec **2,585712432861328 Gio disponibles pour un seuil de 3 Gio**. L'utilisateur a explicitement demandé de conserver ce seuil et de documenter le blocage si nécessaire. Il n'a pas été abaissé. Aucun processus ou service existant n'a été arrêté, fermé ou modifié.

| Question | État de l'expérimentation 3B | Résultats générés |
|---|---|---|
| Q2 | Bloquée par le contrôle mémoire avant l'appel LLM | Aucun ; ce n'est pas un résultat vide |
| Q1 | Non tentée après le blocage Q2 | Non mesurés |
| Q4 | Non tentée après le blocage Q2 | Non mesurés |
| Q6 | Non tentée après le blocage Q2 | Non mesurés |

**Zéro appel réel `/api/chat`, zéro requête générée et zéro exécution Corese d'une sortie du 3B.** `generation.json` est au statut `preflight` ; aucun `prompt.json`, `ollama_response.json` ou `generated.rq` n'a été créé dans cet essai. L'API `/api/ps` confirmait ensuite qu'aucun modèle n'était chargé. Cela ne constitue pas un échec du modèle, ni une erreur SPARQL, ni un dépassement mémoire observé dans Ollama : le contrôle préventif du prototype a empêché l'essai.

Les traces locales complètes sont dans `runs/20261204T065307Z_evaluate_908817/`. Une copie portable incluse dans le ZIP est conservée sous **`experiments/3b-2026-12-04/`** : `manifest.json`, `model_info.json`, `evaluation.json`, `q2/generation.json`, `q2/question.json`. Le manifeste contient les paramètres, les empreintes des deux prompts préservés et la distinction entre la tentative Q2 et les questions non tentées.

### Portée pédagogique des observations actuelles

Le protocole prévoit une génération par question française originale, avec le schéma et les conventions RDF, sans requêtes de référence dans le prompt ni réparation automatique. Les références ne sont lues qu'après la génération. Les tests techniques valident le transport simulé, le contrôle d'accès SPARQL, le moteur Corese et le comparateur ; ils ne mesurent pas la capacité du LLM à traduire les questions.

À ce stade, **la compréhension du vocabulaire RDF, les jointures entre sources, les filtres, les données absentes et les agrégations par le 3B ne sont pas évaluables**. Il serait incorrect de transformer le blocage matériel en score d'échec du modèle ou de présenter les comptes des références comme ses résultats. Une fois la mémoire suffisante, les requêtes inchangées produites par le modèle permettront de distinguer erreurs de vocabulaire, syntaxe/politique, relations, filtres, déduplication et classement. Une équivalence constatée restera limitée à cet instantané ; une différence de texte SPARQL ne suffit pas à conclure à une erreur.

Pour reprendre, avec au moins 3 Gio disponibles : `python -B -m nl2sparql evaluate --only q2`, puis `python -B -m nl2sparql evaluate` si les ressources le permettent. Cette seconde commande relancera les quatre questions, y compris Q2 : les essais resteront séparés sous `runs/`, sans écraser les traces conservées.

Les vérifications ci-dessous décrivent l'étape précédente avec le 7B ; elles sont conservées comme historique.

## Historique : tests techniques avec le profil 7B

Commande : `python -B -m unittest nl2sparql.test_prototype -v`.

**12 tests réussis**, en environ 88 secondes lors du dernier passage sur la machine de développement.

- Le contrôle AST réel de Corese a accepté les quatre références et une chaîne contenant des mots comme `INSERT`/`SERVICE`.
- Dans le même lot de **24 requêtes**, **19 formes interdites ou invalides ont été rejetées** : mises à jour, accès SERVICE directs/imbriqués, FROM, GRAPH, fonctions externes en projection/BIND/tri, détournement du préfixe XSD, métadonnées Corese, chemins de propriétés et syntaxe invalide. Ce lot est validé sans exécution des entrées interdites.
- Les quatre références ont été exécutées par le nouveau passage Corese, dans un graphe par défaut unique de **517 909 triplets**, sans inférence RDFS : **14 563**, **236**, **9 362**, **8 703** lignes. Il s'agit de requêtes déjà connues, **pas de requêtes produites par un LLM**.
- Une requête de deux bindings avec `max_rows=1` a été refusée comme résultat trop volumineux, sans renvoyer un résultat tronqué.
- Le traitement du délai maximal a été testé en simulant `subprocess.TimeoutExpired`. Aucun test de charge réellement lancé jusqu'au délai n'est revendiqué.
- Le comparateur détecte : mêmes effectifs avec mauvaises ressources, doublons, mauvais classement Q4, remplacement d'une catégorie absente par VFR et confusion visibilité exacte/bornée.
- Il accepte les alias reconnus et l'identité d'un aéroport représentée par son IRI plutôt que son ICAO.
- L'extraction conserve une requête brute ou un seul bloc Markdown ; les réponses ambiguës sont rejetées.
- Un appel Ollama simulé vérifie qu'une réponse ambiguë conserve sa réponse brute et les métadonnées de version/digest, sans produire de requête exécutable. Ce test n'est pas une génération réelle.
- Les URL Ollama distantes sont refusées. Le transport des prompts est limité à la boucle locale, sans proxy système.

`python -B -m nl2sparql --help` fonctionne dans PowerShell ; `doctor` a correctement signalé l'absence du service Ollama lors de son premier essai. Corese et Java étaient disponibles.

## Historique : installation et génération reportée avec le 7B

Ollama était absent au départ. L'utilisateur a **autorisé explicitement l'installation et le téléchargement** de `qwen2.5-coder:7b-instruct-q4_K_M`. L'installateur officiel a passé le contrôle de signature Authenticode (Ollama Inc.). **Ollama 0.40.19** est maintenant installé : le binaire et l'API `/api/version` ont confirmé cette version. Le service a été démarré sur `127.0.0.1:11434`, fonctions cloud désactivées et une seule inférence parallèle.

Le téléchargement du modèle 7B est **terminé**. `/api/tags` a confirmé **4 683 087 561 octets**, quantification Q4_K_M et digest complet **`dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`**, désormais conservé dans `config.7b.json`. `doctor` a confirmé la présence de Corese et de ce modèle sur Ollama 0.40.19.

Un premier transfert a été interrompu lorsque l'attente de l'installateur a aussi arrêté son application de fond ; le service a été relancé séparément et le téléchargement relancé, puis terminé. L'installateur temporaire a été supprimé ; logiciel et poids sont conservés hors dépôt.

La commande **`python -B -m nl2sparql evaluate` a été réellement lancée** après ce téléchargement. Pour chacune des quatre questions, le dernier contrôle préalable a constaté environ **2,4 Gio de RAM disponibles** et a renvoyé une erreur explicite. Les quatre erreurs sont conservées dans `runs/20261204T014934Z_evaluate_c957af/evaluation.json` (artefact local exclu du ZIP), avec les métadonnées du modèle au statut `preflight` dans chaque sous-dossier. Un contrôle `doctor` ultérieur indiquait environ 2,1 Gio disponibles.

**Aucun appel `/api/chat` n'a été exécuté, aucune requête n'a été générée par le LLM et aucune précision sémantique du modèle n'est mesurée.** Il s'agit d'un blocage du contrôle préventif du prototype, pas d'un échec de génération observé dans Ollama ni d'une preuve qu'Ollama a épuisé sa mémoire. Le seuil de 7 Gio est une estimation prudente, pas une consommation mesurée du modèle.

Pour valider la génération, il faut libérer de la mémoire, puis relancer l'évaluation et obtenir une réponse réellement enregistrée dans `runs/*/ollama_response.json`, sa requête dans `generated.rq`, puis un résultat Corese `status: ok`. Les comparaisons éventuelles seront dans `evaluation.json`. Les références exécutées pendant les tests techniques ne doivent pas être présentées comme des résultats de traduction LLM.

Le matériel total est compatible avec un essai CPU de ce modèle, mais seulement environ 2 Gio de RAM étaient disponibles lors de l'inspection initiale. Le prototype demande de libérer environ 7–8 Gio avant chargement ; il ne ferme pas les applications et ne contourne pas cette condition en changeant d'architecture.

## Reproductibilité et limites

Le modèle précis, son digest complet, la version effective d'Ollama et les options sont enregistrés dès le contrôle préalable. L'empreinte du prompt est ajoutée avant l'appel ; la réponse brute est enregistrée avant son extraction, même si celle-ci échoue. Les questions, réponses et résultats complets sont conservés sans réparation automatique. Les comptes de référence ne sont pas dans les prompts du modèle.

Les équivalences calculées restent limitées à l'instantané actuel. Les sorties qui demandent un mapping de colonnes différent sont signalées pour revue humaine plutôt que déclarées correctes sur la seule base de leur effectif.

Le ZIP est construit par `python -B nl2sparql/package_zip.py`. Les outils, poids, JAR, caches et dossiers temporaires d'essais sont exclus ; les traces sélectionnées sous `experiments/` sont incluses. L'outil affiche la taille et le nombre de fichiers et refuse une archive dépassant 50 Mo. Le contrôle CRC réussit ; aucune configuration personnelle absolue, poids ou logiciel n'est inclus. Un premier emballage avait été extrait dans un autre répertoire : `python -B -m nl2sparql check queries/q6.rq` y avait réussi avec la configuration portable inchangée. Le paquet a ensuite été régénéré pour inclure le profil 3B et ses traces.

Les **46 fichiers préexistants** du dépôt, y compris les références et leurs anciens résultats, ont des empreintes SHA-256 inchangées lors du contrôle final. Aucun fichier n'a été ajouté hors du module `nl2sparql/`.

Le ZIP du profil 3B a également été extrait dans un autre dossier : `python -B -m nl2sparql check queries/q6.rq` y a réussi avec `status: validated` et la configuration portable inchangée. Ce contrôle vérifie le chargement du module et la validation AST ; il n'appelle pas le LLM et n'exécute pas la requête sur les données.
