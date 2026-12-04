> **Action manuelle après le lot 1 :** déployer l'intégralité du fichier local
> `worker.js` dans le Worker existant. Le schéma du prompt utilise désormais
> `ex:elevationFeet` et indique que les codes `NA` sont conservés.
> Le client vérifie strictement le nouveau prompt et refusera une réponse de
> l'ancien Worker. Aucun déploiement ni appel distant n'a été effectué ici.
> Les traces expérimentales conservent leurs prompts et identifiants d'origine.

# Worker Cloudflare et client Python

**État final : trois questions officielles, Q1/Q2/Q3.** Les quatre essais
Cloudflare historiques Q1/Q2/Q4/Q6 ont réellement eu lieu. Les nouvelles Q1 et Q3 sont conformes après
revue d'alias ; Q2 conserve son échec de déduplication (16 793 lignes pour
9 362 paires) ; ancienne Q1 réussie reste complémentaire. Les réponses et verdicts
originaux sont conservés dans le [rapport d'évaluation](../EVALUATION.md).
Les paramètres de génération restent inchangés. Le schéma du prompt et le Worker
local sont corrigés ; le Worker distant attend le redéploiement manuel annoncé
ci-dessus. L'ancien profil Ollama n'est pas supprimé et reste le profil
sans --config ; le parcours principal documenté utilise explicitement Cloudflare.

## Réutilisation et fidélité au RDF

Le flux reste Python CLI → LLM → parseur/contrôle de sécurité Corese → exécution
sur le graphe → comparaison aux références. Seul le transport LLM change avec
le profil `../config.cloudflare.json`. Aucune bibliothèque Python supplémentaire.

Les trois mappings existants ont été lus, ainsi que des ressources des trois
Turtle : `schema:Airport`, `schema:Flight` (route enregistrée) et `sosa:Observation`.
Le préfixe `schema:` est **https://schema.org/**. Le schéma embarqué reprend
exactement `../prompts/system.txt` + deux sauts de ligne + `../prompts/schema.txt`.
Le contrôle des termes `schema:`, `ex:`, `sosa:` et `geo:` retrouve toutes les
classes/propriétés des mappings, sans terme inventé.

Les jointures utilisent `schema:departureAirport`, `schema:arrivalAirport` et
`ex:observedAtAirport`, avec les mêmes IRI `http://example.org/aviation/airport/{ICAO}`
construites séparément par les mappings. Les détails de compagnie restent des
littéraux ; il n'existe pas de relation directe route → météo. Les unités,
datatypes, dates, catégories absentes, déduplication et visibilité `n+` sont
préservés dans le contexte métier. Le Worker ne contient **aucune requête de
référence ni réponse SPARQL prédéfinie**. Il contient cependant des instructions
algorithmiques proches de Q2 et Q3 : les [réserves méthodologiques](../EVALUATION.md)
doivent accompagner l'analyse. L'exemple syntaxique liste seulement des noms d'aéroports.

## Fichier à coller et paramètres fixes

Coller **l'intégralité de `worker.js`**, un module autonome, dans l'éditeur du
Worker existant. Ce fichier exporte uniquement `fetch`, avec la route
**POST /generate**. Il remplace l'ancien code, donc supprime la route `/test`
après le remplacement effectif. L'utilisateur a déjà effectué ce déploiement
pour les expériences archivées ; aucune modification ni redéploiement pendant
l'harmonisation.

Appel interne unique :

```js
env.AI.run("@cf/openai/gpt-oss-120b", {
  messages, reasoning: { effort: "low" },
  max_tokens: 4096, temperature: 0, seed: 42, stream: false
})
```

Le [contrat actuel du modèle Cloudflare](https://developers.cloudflare.com/workers-ai/models/gpt-oss-120b/)
documente le format `messages` et ces paramètres de génération. Le raisonnement
est réglé sur **`reasoning: {effort: "low"}`**, sans désactivation ni paramètre
`reasoning_effort`. Le
[schéma officiel](https://github.com/cloudflare/cloudflare-docs/blob/production/src/content/workers-ai-models/gpt-oss-120b.json)
annonce seulement `low`, `medium`, `high`, avec raisonnement obligatoire ; sa
branche Responses utilise `reasoning.effort`. L'utilisateur a fourni l'extrait
de son appel réussi combinant `messages`, `reasoning: {effort: "low"}`,
`max_tokens: 512` et `stream: false`, avec un retour dans `choices`. Cette
confirmation rapportée justifie l'emploi de ce réglage avec `messages` ; elle
n'est pas présentée comme une nouvelle expérience exécutée ici. L'efficacité
effective du budget sur les quatre vrais appels est consignée dans leurs traces ;
tous ont produit un contenu final, sans que cela garantisse leur correction métier.

Le Worker accepte des réponses Chat Completions (`finish_reason: stop`) ou
Responses (`status: completed`, message assistant terminé, parties `output_text`).
Une réponse `length`, `incomplete`, absente, refusée, contenant un appel d'outil
ou d'un format inconnu est refusée. Le raisonnement n'est jamais utilisé comme
réponse finale. Le retrait d'un unique bloc Markdown est permis ; aucune
réparation SPARQL ni substitution par une référence.

Les erreurs publiques sont structurées et ne révèlent pas les exceptions
internes. Les codes Cloudflare documentés sont reconnus : `3036` (quota
journalier), `3040` (capacité), `3007/3008` (délai) et `5035` (accès au modèle).
Un code inconnu reste une erreur amont générique. Aucun upgrade ou paiement
automatique. [Codes Cloudflare](https://developers.cloudflare.com/workers-ai/platform/errors/)

## Protection publique et configuration propriétaire

- Corps JSON ≤ **16 384 octets**, vérifié pendant sa lecture même si
  `Content-Length` ment ou manque ; UTF-8/JSON obligatoires, pas de corps compressé.
- Objet strict `{"question": "..."}`, question non vide ≤ **5 000 caractères**.
  Les champs supplémentaires, dont modèle/messages/budget, sont rejetés.
- Modèle, système et plafond de sortie fixés côté serveur. Aucun secret,
  token ou compte dans le client Python ; aucun CORS permissif ni route de test.
- Délai de réponse Worker de **60 s**, client Python de **90 s** au total,
  sans reprise automatique. Un abandon ne garantit pas l'annulation de
  l'inférence amont et de sa consommation ; ne pas relancer en boucle.

Le propriétaire conserve son compte Cloudflare et crée/vérifie le binding
**Workers AI nommé `AI`** dans le Worker. C'est ce binding, non une clé externe,
qui autorise `env.AI.run()`. [Configuration du binding](https://developers.cloudflare.com/workers-ai/configuration/bindings/)
Le professeur utilise seulement l'URL publique. L'allocation Free est partagée
par le compte : **10 000 Neurons/jour**, réinitialisation 00:00 UTC ; sur Free,
les opérations au-delà échouent. Ne pas extrapoler le nombre de questions
possible à partir des 8,895 Neurons du petit essai rapporté : prompt et sortie
diffèrent. [Allocation Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/)

Une protection de fréquence **n'est pas activée par le simple collage du JS**.
Le code utilise le binding natif facultatif `GENERATION_LIMITER` s'il est
présent ; son absence est signalée par `generation.rate_limit_active: false`.
Si le binding est présent mais échoue, l'appel est refusé avant le LLM.

Configuration fournie dans `wrangler.example.jsonc` : binding `AI`, puis
`ratelimits` nommé `GENERATION_LIMITER`, `namespace_id: "1001"` (à choisir sans
collision avec les autres usages du compte), `simple: {limit: 5, period: 60}`.
La clé est l'IP de connexion fournie par Cloudflare, sans journalisation ici.
La [documentation du binding](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/)
demande Wrangler ≥4.36 et indique que ces bindings ne sont pas visibles dans
le tableau de bord. Les compteurs sont approximatifs et locaux à chaque
emplacement Cloudflare : ce n'est pas un plafond global strict. Les exemples
« free/paid users » concernent les utilisateurs d'une application et ne prouvent
pas à eux seuls l'éligibilité de votre compte Workers Free. Les sources
consultées ne donnent pas de garantie explicite pour ce compte : **disponibilité
effective du binding sur votre compte Free non vérifiée**. Aucune règle WAF
payante ou infrastructure supplémentaire n'a été ajoutée.

Si vous choisissez cette configuration propriétaire et disposez déjà de
Wrangler, le fichier pourra servir au déploiement manuel ultérieur avec
`wrangler deploy --config wrangler.example.jsonc`, depuis ce dossier. Cette
commande n'a pas été exécutée ; ne pas utiliser `npx` ici pour télécharger un
outil implicitement. Sans binding, les limites de corps/question/tokens et le
quota Free restent actifs, mais aucun contrôle de fréquence n'est revendiqué.

## Commandes du parcours officiel après déploiement

Depuis la racine du dépôt, remplacer le domaine d'exemple par l'URL publiée :

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://VOTRE-WORKER.VOTRE-SOUS-DOMAINE.workers.dev/generate'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json doctor
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate --only q1
# Pour le lot officiel Q1/Q2/Q3 (trois nouveaux appels réels) :
# python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate
```

`doctor` vérifie Java/Corese et la configuration de l'URL, **sans contacter le
Worker ni tester le modèle**. L'URL peut aussi être placée dans `worker_url`
du profil ; la variable d'environnement est prioritaire. HTTPS et `/generate`
sont obligatoires, sans identifiant/query/fragment ; l'API Cloudflare directe
et les redirections HTTP sont refusées. Aucun accès Ollama ni seuil mémoire
de modèle local n'est utilisé par ce profil. Corese conserve ses besoins RAM.

`cases.json` ne contient que Q1/Q2/Q3. ancienne Q1 exige explicitement
`--cases nl2sparql/cases.extra.json` et reste complémentaire (`historical_q1`).
Toute nouvelle exécution consomme le quota ; aucun appel n'est effectué pendant
l'harmonisation. Comparer les cellules, valeurs absentes et doublons, pas
seulement les effectifs (236 / 9 362 / 8 703 pour les références officielles).

Le client envoie explicitement `User-Agent: airport-weather-kg-nl2sparql/1.0`.
Les clients urllib avec leur identifiant par défaut peuvent être refusés avant
le Worker par Browser Integrity Check sur workers.dev ; Cloudflare recommande
un [User-Agent applicatif descriptif](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/).
Les nouvelles traces `request.json` conservent cet en-tête.

Les artefacts `nl2sparql/runs/.../q1_question/` comprennent question,
`request.json` (seulement la question envoyée au Worker), `worker_response.json`
(octets reçus avant parsing), `prompt.json` (messages/paramètres réellement
déclarés par le Worker), `llm_response.json`, `generation.json`, puis
`generated.rq` et les résultats Corese si les étapes réussissent. Les erreurs
et sorties incomplètes sont conservées. Le client contrôle modèle, prompt,
empreinte SHA-256 et concordance entre contenu final brut et SPARQL retourné.
Les références sont lues **après** génération, uniquement pour l'évaluation locale.

Le bilan `evaluation.json` conserve les statuts du comparateur et ajoute
`outcome` : `generation_error`, `syntax_error`, `policy_error`,
`execution_error`, `semantic_error`, `manual_review`, `reference_error` ou
`success` ou `success_after_alignment`. Tout alias non canonique exige maintenant
une correspondance explicite après inspection sémantique ; les propositions
automatiques restent en revue, sans succès fondé sur le seul effectif.
Les verdicts historiques ne sont pas réécrits. L'équivalence reste limitée à l'instantané.

## Vérifications hors ligne et portée

Python 3.11+ et Corese restent les prérequis du professeur ; Node 22 est
seulement utile au développeur pour vérifier localement le JS, pas pour appeler
le Worker déployé. Aucun SDK LLM ni nouvelle dépendance.

```powershell
node --check nl2sparql/cloudflare/worker.js
node --test nl2sparql/cloudflare/test_worker.mjs
python -B -m unittest nl2sparql.test_prototype.ExtractionTests nl2sparql.test_prototype.EvaluationTests nl2sparql.test_prototype.CoreseTests.test_ast_policy nl2sparql.test_cloudflare -v
python -B nl2sparql/package_zip.py
```

Historique de la préparation : **12 tests JS et 24 tests Python ciblés passaient**. Le contrat
croisé utilise le JSON réellement émis par le Worker sous Node, avec `env.AI.run`
**simulé**. Sont vérifiés les limites, erreurs, délais simulés, traces, dérives
du prompt/modèle et refus des fausses réponses complètes. Le comparateur/CLI
est testé sur tous les types d'issue avec des données synthétiques.

Lors de cette préparation historique, Corese a chargé **517 909 triplets** et exécuté un simple comptage
de **4 662 aéroports** ; une syntaxe invalide et un `SERVICE` interdit ont été
rejetés avec deux catégories d'erreur distinctes. Aucun garde de sécurité n'a
été assoupli. La suite actuelle exécute seulement Q1/Q2/Q3 comme références officielles.
Les [résultats de l'harmonisation](../TESTS.md) distinguent ces vérifications
des générations réelles. Ces tests ne prouvent aucune qualité de traduction de GPT-OSS.

Pour un futur changement explicite des prompts, `python -B
nl2sparql/cloudflare/sync_prompt.py` synchronise leur copie dans le JS ; il ne
génère pas de SPARQL et ne déploie rien. Le test JS détecte toute désynchronisation.
Le ZIP inclut JS, tests et configuration d'exemple, sans outils, poids,
clés, caches ni répertoires `runs/`. Les anciennes expériences sont conservées.
