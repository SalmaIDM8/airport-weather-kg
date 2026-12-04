# Prototype NL → SPARQL → Corese

**Premier Q2 réel Cloudflare réussi, 4 décembre 2026.** Après identification
explicite du client par `User-Agent: airport-weather-kg-nl2sparql/1.0`, l'appel
GPT-OSS 120B reçoit HTTP 200 et génère un SPARQL exécuté par Corese : 236
destinations, dont 222 avec météo. Une revue de l'alias `obsTime` confirme toutes
les valeurs de référence, sans modifier la requête ; le statut automatique
`manual_review` est conservé. [Traces, comparaison et limite structurelle](experiments/q2-cloudflare-user-agent-2026-12-04/README.md).
Le Worker, les prompts, paramètres d'inférence, données et références n'ont pas
été modifiés. Q1/Q4/Q6 n'ont pas été lancées ; le profil Ollama reste disponible
et demeure le profil par défaut.

**Préparation Cloudflare du 4 décembre 2026 : intégration locale prête pour un premier essai Q2 après déploiement manuel.** Le nouveau profil `config.cloudflare.json` passe uniquement par un Worker public, sans clé côté professeur, avec le modèle fixe `@cf/openai/gpt-oss-120b`. Le [Worker autonome, sa configuration et la procédure](cloudflare/README.md) sont fournis. Aucun déploiement ni appel distant des competency questions n'a été effectué pendant cette préparation. Le test simple GPT-OSS rapporté par l'utilisateur n'est pas présenté comme un résultat Q2. Le profil Ollama par défaut, ses prompts et ses expériences restent conservés jusqu'à validation réelle du remplacement.

**Vérification Kilo du 4 décembre 2026 : migration non validée, backend conservé.** Le premier appel de génération a directement soumis Q2 et le prompt existant à `recursive/flint-v1.1:free`, sans compte ni clé. Il a reçu HTTP 200 et un coût déclaré nul, mais aucun contenu final (`finish_reason: length`). Un second candidat gratuit orienté code, `particle-ai/particle-1:free`, a reçu HTTP 429 sur le pool partagé amont, puis le même refus lors de son unique reprise après Retry-After. Aucun SPARQL distant n'a été validé ou exécuté et Q1/Q4/Q6 n'ont pas été lancées avec Kilo. Les [preuves et commandes de reproduction](experiments/kilo-2026-12-04/README.md) sont séparées des expériences précédentes. L'accès anonyme ponctuel ne suffit pas à valider la génération NL → SPARQL ni une livraison distante reproductible.

**Vérification OVHcloud du 4 décembre 2026 : migration arrêtée avant remplacement du backend.** L'API OpenAI-compatible a répondu anonymement `OK` avec `laguna-xs-2.1`, mais le test SPARQL réduit et sa seule reprise après 65 secondes ont reçu HTTP 429. La passerelle indique un quota annuel de 1, aucun appel restant et `Retry-After: 2390471` secondes (environ 27,7 jours), malgré la limite publique annoncée de 2 requêtes/minute/IP/modèle. Aucun SPARQL distant ni essai distant des competency questions n'est validé. Le [diagnostic, les preuves et la reproduction sans clé](experiments/ovh-preflight-2026-12-04/README.md) sont conservés séparément. Le code ci-dessous reste le prototype Ollama ; aucun composant local n'a été retiré et le ZIP ne constitue pas une version distante finalisée.

Prototype pédagogique en CLI : avec le profil par défaut, une question française ou anglaise est envoyée à un **vrai modèle local Ollama**, avec un prompt de schéma. Le profil Cloudflare préparé utilise un Worker intermédiaire. La sortie du modèle est conservée, validée par l'AST Corese puis exécutée sur les trois Turtle existants. Aucun choix dans un catalogue de requêtes, aucune réparation automatique.

Le statut réel des essais est consigné séparément dans `TESTS.md`. Les tests techniques ou les requêtes de référence exécutées directement ne constituent pas une génération LLM.

**État du 4 décembre 2026 :** deux générations réelles Q2 ont été effectuées avec le même modèle 3B et les mêmes options, sans réparation. La première mélange SQL et SPARQL ; la seconde, après ajout d'une explication syntaxique générique et d'un exemple listant les noms des aéroports, utilise des variables et des motifs mais reste invalide (quatre termes dans un motif). Corese rejette les deux sorties ; seule la référence Q2 est exécutée, avec 236 destinations dont 222 avec météo. Les traces distinctes sont dans `experiments/q2-3b-2026-12-04/` et `experiments/q2-3b-syntax-v2-2026-12-04/`, avec le diff exact des prompts dans le second dossier. Le blocage mémoire précédent est conservé sous `experiments/3b-2026-12-04/`. Q1/Q4/Q6 n'ont pas été tentées avec le modèle. Le détail et les limites de comparaison sont dans `TESTS.md`.

## Prérequis et modèle

- Python **3.11+**, bibliothèque standard uniquement : aucun `pip install` pour ce module.
- **[Corese GUI 5.0.1](https://github.com/corese-stack/corese-gui/releases/tag/v5.0.1)** : choisir l'installateur Windows x64 dans les assets de cette version. Il fournit `app/corese-core-4.6.5.jar` et les bibliothèques nécessaires. Le Java compilateur **25.0.2 embarqué** est privilégié ; sinon JDK 17+ avec cette bibliothèque. Aucune copie des JAR dans le projet.
- Ollama installé localement, sans compte ni clé API.
- Modèle par défaut **`qwen2.5-coder:3b-instruct-q4_K_M`**, 3,09 milliards de paramètres, quantification Q4_K_M ; téléchargement environ **1,93 Go**, hors ZIP. Le digest complet vérifié et épinglé est `f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225` ; le digest réellement utilisé et la version d'Ollama sont enregistrés pour chaque essai. Le précédent profil 7B est conservé dans `config.7b.json`.
- Prévoir de la place disque pour Ollama lui-même, le modèle et les artefacts. La documentation Windows d'Ollama indique au moins 4 Go pour l'installation logicielle, en plus des modèles.

Choix : conserver un modèle spécialisé code/instructions tout en réduisant les besoins mémoire pour expérimenter la méthode, sans chercher à maximiser le score. La machine de développement possède un Ryzen 5 7530U, 15,3 Gio de RAM et une Radeon intégrée déclarant 512 Mio dédiés ; l'accélération GPU n'est pas présumée. `num_gpu: 0` force le CPU. Le profil 3B demande **3 Gio de RAM disponibles** sous Windows : environ 1,8 Gio de poids, puis une marge pour le cache de contexte, les calculs et le fonctionnement du système. C'est une estimation préventive, pas une consommation mesurée ni une garantie de chargement.

`minimum_available_gib` est configurable selon le modèle et le contexte ; le programme retient au minimum la taille des poids plus 0,5 Gio. Cette borne simple ne remplace pas un dimensionnement précis. Le profil 7B garde son seuil de 7 Gio ; il n'est plus appliqué au 3B. Aucun processus utilisateur n'est fermé. Si la mémoire libre reste inférieure au seuil, l'essai est explicitement bloqué avant l'appel LLM. Le contexte est réduit à 4 096 tokens et le batch à 128 pour limiter les allocations. Les deux moteurs travaillent successivement, avec déchargement du modèle avant Corese.

Sources officielles : [modèle exact](https://ollama.com/library/qwen2.5-coder:3b-instruct-q4_K_M), [mémoire et longueur de contexte](https://docs.ollama.com/context-length), [installation Windows](https://docs.ollama.com/windows), [API chat](https://docs.ollama.com/api/chat), [FAQ locale](https://docs.ollama.com/faq).

## Installation manuelle sur une autre machine

Les outils et poids ne sont jamais téléchargés par le prototype. Installer Python et Corese séparément, puis Ollama depuis [l'installateur officiel Windows](https://ollama.com/download/windows). Sur la machine du projet, toute installation/téléchargement doit avoir été explicitement autorisé.

Dans PowerShell, après installation d'Ollama :

```powershell
ollama --version
ollama pull qwen2.5-coder:3b-instruct-q4_K_M
ollama list
```

Ouvrir un nouveau terminal après l'installation pour actualiser le PATH. Si `ollama` n'est pas reconnu dans un terminal déjà ouvert, utiliser le chemin relatif au compte Windows, sans modifier la configuration portable :

```powershell
$ollamaExecutable = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
& $ollamaExecutable --version
# Remplacer de même ollama par & $ollamaExecutable pour pull ou serve.
```

Ollama Windows peut déjà fonctionner en arrière-plan. Sinon, dans un terminal réservé :

```powershell
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_NO_CLOUD = '1'
ollama serve
```

Depuis un autre terminal, à la racine du dépôt extrait du ZIP :

```powershell
$env:CORESE_HOME = 'C:\Program Files\Corese GUI'
python -B -m nl2sparql doctor
python -B -m nl2sparql ask "Depuis LFPG, quelles destinations sont enregistrées sans escale, avec leur météo si disponible ?"
```

`CORESE_HOME` est une configuration de la machine, pas un chemin personnel à intégrer au ZIP. Par défaut, le programme cherche aussi l'installation Corese GUI sous `%ProgramFiles%`. `config.json` contient des chemins vides ; une configuration externe peut être fournie avec `python -B -m nl2sparql --config chemin-config.json ask "..."`. Pour les accents sous un shell ancien, utiliser un fichier UTF-8 :

```powershell
python -B -m nl2sparql ask --question-file question.txt
```

Le profil précédent reste utilisable, sans nouveau téléchargement automatique : `python -B -m nl2sparql --config nl2sparql/config.7b.json doctor`. Changer de modèle demande d'adapter explicitement son nom, son digest attendu, son seuil mémoire et ses options ; les prompts et questions n'ont pas besoin de changer.

Le programme affiche la question, la requête réellement produite, le nombre total de lignes et les premières lignes. L'affichage est limité à 10 lignes, **sans ajouter de LIMIT à la requête** ; les résultats complets sont conservés. Une erreur de génération, syntaxe, politique ou exécution est explicite et ne déclenche pas de tentative de correction cachée.

## Fichiers et flux

- `config.json` : modèle précis, digest attendu, URL de boucle locale, paramètres d'inférence et limites de ressources.
- `prompts/system.txt` et `prompts/schema.txt` : instructions et schéma lisibles/modifiables. Ils contiennent les prédicats réellement présents, les unités, les IRI ICAO, les observations datées, les valeurs absentes et la sémantique de `n+`.
- Le prompt système distingue maintenant explicitement SQL et SPARQL et montre un exemple générique valide (noms des aéroports), indépendant des quatre competency questions. Le schéma métier et la question utilisateur n'ont pas été modifiés pour le second essai.
- `runtime.py`, `__main__.py` : client HTTP Ollama avec la bibliothèque standard et CLI.
- `CoreseBridge.java` : reprend les appels de chargement utilisés dans `validation/` et `queries/`, sans modifier ces fichiers. Un seul graphe par défaut explicite, sans inférence RDFS ; aucun serveur Corese supplémentaire.
- `cases.json`, `evaluation.py` : questions et comparateur des résultats.
- `test_prototype.py` : tests techniques et de politique ; pas de fausse génération présentée comme réelle.

Le profil 3B appelle le modèle avec `temperature=0`, `seed=42`, `num_ctx=4096`, `num_predict=2048`, `num_batch=128`, `num_thread=6`, CPU. Le contexte contient le schéma, la question et la réponse ; une réponse atteignant la limite de génération est conservée et refusée comme incomplète. `keep_alive=0` demande son déchargement après chaque réponse ; l'API `/api/ps` est contrôlée avant le chargement du graphe Corese. Génération et graphe ne doivent donc pas occuper volontairement la RAM simultanément. Ces paramètres améliorent la reproductibilité, sans garantir une sortie identique entre matériels et versions d'Ollama.

## Validation et limites de sécurité

Le parseur Corese construit d'abord un AST, sans exécuter la requête. Un visiteur contrôle aussi les sous-requêtes, projections, filtres, expressions BIND et tri. Seul un sous-ensemble SELECT est accepté : patterns ordinaires, OPTIONAL, UNION, MINUS, VALUES, sous-requêtes et fonctions standard expressément autorisées.

Sont refusés : mises à jour, SERVICE y compris imbriqué, FROM, GRAPH, métadonnées/pragma Corese, définitions de fonctions, fonctions externes/Java/Corese et chemins de propriétés. Les fonctions de conversion XSD sont résolues avec leur namespace réel : changer le préfixe `xsd:` ne permet pas de contourner cette vérification. Un mot comme `INSERT` dans une chaîne littérale n'est pas refusé à tort. La vérification ne repose donc pas sur une simple recherche de mots-clés.

Limites : texte de requête ≤32 000 caractères, AST ≤5 000 éléments visités, heap Java 1 536 Mo, délai total du processus Corese 120 s, maximum 20 000 lignes retournées. Un dépassement n'est pas transformé en résultat tronqué. Le délai couvre aussi la compilation Java et le chargement RDF. Les résultats sont matérialisés par Corese avant le contrôle du nombre de lignes ; le heap et le délai bornent ce travail. Il n'y a pas de quota CPU précis ni de sandbox système : ce prototype local n'est pas destiné à exposer un endpoint à des utilisateurs hostiles.

Pour tester une requête locale sans solliciter le LLM :

```powershell
python -B -m nl2sparql check queries/q6.rq
python -B -m nl2sparql check queries/q6.rq --execute
```

Cette commande est un contrôle technique, pas une preuve de traduction NL → SPARQL.

## Évaluation d'une génération par question

```powershell
python -B -m nl2sparql evaluate
python -B -m nl2sparql evaluate --only q2
python -B -m nl2sparql evaluate --paraphrases
```

Une seule génération par question est effectuée, sans boucle d'optimisation ou de réparation. Les reformulations anglaises sont facultatives. Les requêtes de référence et les effectifs attendus **ne sont jamais transmis au modèle** : les références sont lues après la génération et exécutées par Corese sur le même graphe que la requête générée.

Le comparateur contrôle les clés métier, doublons, valeurs utiles, absences météo, dates et tri demandé pour Q4. Il reconnaît quelques alias explicites de colonnes et peut identifier un aéroport par son IRI ou son code ICAO. Pour Q6, il distingue une valeur exacte d'une borne inférieure. Une correspondance du seul nombre de lignes ne suffit jamais.

Une disposition inconnue des colonnes reçoit `manual_review`. Une correspondance explicite `nom_canonique: nom_colonne_générée` peut être ajoutée dans `cases.json` pour l'analyser, sans modifier la requête ou ses résultats. Une sortie utilisant d'autres représentations peut être correcte et nécessiter cette revue. Un statut `equivalent_on_snapshot` signifie seulement équivalence des résultats contrôlés sur cet instantané, pas une preuve pour tous les graphes futurs. Les biais possibles sont notamment des erreurs de requête masquées par la distribution actuelle des données.

Chaque essai crée un dossier ignoré sous `nl2sparql/runs/` : question, prompt exact, réponse Ollama brute, requête extraite inchangée, digest/version/options, résultats Corese typés et comparaison. Les seules transformations de sortie du modèle sont le retrait d'un éventuel bloc Markdown unique et d'espaces périphériques. Les réponses ambiguës, multiples ou tronquées sont refusées.

```powershell
python -B -m unittest nl2sparql.test_prototype -v
```

## ZIP léger

```powershell
python -B nl2sparql/package_zip.py
```

L'archive est créée dans `nl2sparql/dist/airport-weather-kg.zip`. Elle contient le code, la documentation, les données existantes, les Turtle et les traces sélectionnées sous `experiments/`. Les poids, Ollama, JAR, environnements, caches, `.git`, dossiers temporaires `runs/` et anciens dossiers `results/`, ainsi que les chemins de configuration locaux sont exclus ; taille vérifiée sous 50 Mo. Les téléchargements initiaux de logiciels et poids nécessitent Internet, l'expérience ensuite ne demande ni déploiement Internet, ni compte, ni clé API.

## Limites scientifiques à discuter après les essais

Le petit modèle peut produire des prédicats inexistants, des erreurs d'OPTIONAL ou de déduplication, un score météo incorrect ou confondre visibilité exacte et borne inférieure. Les prompts documentent ces points mais ne garantissent pas la justesse. Les erreurs sont enregistrées, pas forcées vers les références. Les données restent l'instantané du 30 novembre 2026 ; les liaisons enregistrées ne sont pas des vols commerciaux actuellement disponibles. La qualité sur quatre questions ne mesure pas une capacité générale de traduction NL → SPARQL.
