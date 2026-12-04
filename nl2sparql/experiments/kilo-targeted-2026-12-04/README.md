# Dernière vérification ciblée de Kilo — 4 décembre 2026

Ce dossier conserve une expérience Q2 distincte de `../kilo-2026-12-04/`.
Le backend du prototype, les prompts, les références et les données restent inchangés.
**Décision finale : tests arrêtés, aucune migration. Aucun SPARQL final obtenu.**

## Diagnostic de la première tentative Flint

La requête initiale fixait `max_tokens: 4096`, `temperature: 0`, `seed: 42`,
`stream: false`, sans paramètre de raisonnement. La réponse HTTP 200 annonçait
`finish_reason: length`, `content: null`, 4 096 tokens de complétion, coût 0.
Les champs `reasoning` et `reasoning_details` contiennent du raisonnement, mais
aucune réponse finale. Ils sont conservés dans la trace initiale et ne sont
jamais transformés en requête à exécuter. Le compteur de raisonnement annoncé
(4 873) dépasse celui de complétion : ces métriques amont incohérentes ne sont
pas corrigées. Le premier essai démontre une génération tronquée, pas une
erreur de syntaxe SPARQL ni une incapacité générale du modèle.

Sources officielles consultées :

- [Fiche du modèle Recursive](https://huggingface.co/RecursiveSI/flint-v1.1) :
  budget recommandé pour les problèmes difficiles d'au moins 32 768 tokens,
  raisonnement inclus ; température 1, top-p 0,95, top-k 20.
- [Kit de service officiel, « Chat format and API usage »](https://huggingface.co/RecursiveSI/flint-v1.1/blob/main/sglang/README.md) :
  le modèle décide de raisonner ; aucun interrupteur ni budget séparé ;
  `thinking` et `enable_thinking` dans `chat_template_kwargs` n'ont aucun effet.
  Le raisonnement compte dans `max_tokens`. Le décodage glouton n'est pas validé.
- [API Kilo](https://kilo.ai/docs/gateway/api-reference) : `max_tokens`,
  `temperature`, `top_p` et `seed` sont documentés. Le catalogue initial déclare
  `reasoning` et `include_reasoning`, ce qui ne prouve pas qu'on puisse désactiver
  la génération du raisonnement pour Flint. Aucun paramètre de ce type n'est envoyé.
- [Accès anonyme Kilo](https://kilo.ai/docs/gateway/authentication) : réservé
  aux modèles gratuits, 200 requêtes/heure/IP ; les capacités amont restent variables.

Le runtime exact, la révision des poids servis par Kilo et la valeur effective
du top-k omis ne sont pas vérifiés. Les informations du kit officiel ne sont
pas présentées comme une inspection de l'infrastructure du fournisseur.

## Configuration du nouvel essai

Un seul POST client Flint, sans authentification ni reprise :

```json
{
  "model": "recursive/flint-v1.1:free",
  "max_tokens": 32768,
  "temperature": 1.0,
  "top_p": 0.95,
  "seed": 42,
  "stream": false
}
```

Le top-k recommandé n'est pas envoyé : il ne figure pas dans les paramètres
pris en charge du catalogue Kilo inspecté. L'augmentation du budget et le
changement d'échantillonnage sont documentés ; cet essai ne permet donc pas
d'isoler l'effet causal du seul budget.

Les messages sont exactement ceux de l'essai initial : `system.txt`, deux
sauts de ligne, `schema.txt`, puis la question Q2 de `cases.json`. L'empreinte
du message système combiné est
`de8018803dd5dafa6ecb00b2cbd152259120da3973d4eb8bb06a18e1c793d229`.
Aucune référence ni effectif attendu n'est transmis au LLM.

`flint_diagnostic.json` décrit les observations et leurs sources. Dans chaque
sous-dossier d'essai, `prompt.json` contient le corps exact de la requête ;
`generation.json` conserve les paramètres de transport, dates, durée, en-têtes,
compteurs de tokens et état ; `llm_response.json` conserve les octets reçus.

## Vérification locale et garde contre les reprises accidentelles

`run_once.py` est un instrument d'expérience autonome, pas un nouveau backend.
Sa préparation et sa validation locale n'appellent aucun modèle. `send` fait
un seul POST, refuse d'écraser une tentative commencée et ne réessaie pas.
Il extrait uniquement le contenu final, sans réparation. La validation utilise
le parseur et le contrôle de sécurité existants de Corese, puis exécute la
référence et la requête générée dans le même graphe si la validation réussit.
Les références sont lues par cette étape locale, après génération.

Commandes utilisées depuis la racine du dépôt :

```powershell
python -B nl2sparql/experiments/kilo-targeted-2026-12-04/run_once.py prepare
python -B nl2sparql/experiments/kilo-targeted-2026-12-04/run_once.py send
# Uniquement si generated.rq existe :
python -B nl2sparql/experiments/kilo-targeted-2026-12-04/run_once.py validate
```

Les deux premières commandes refusent une réexécution sur les artefacts
historiques existants. Pour une nouvelle expérimentation explicitement décidée,
utiliser un dossier séparé sous `nl2sparql/experiments/` contenant le script et le `q2_flint/prompt.json`
enregistré, sans y copier `generation.json`. Aucun téléchargement, SDK, compte,
clé ou modèle local n'est nécessaire au POST. Python et l'installation Corese
existante suffisent aux étapes locales. La disponibilité future du modèle
gratuit et l'identité des réponses ne sont pas garanties.

## Résultat de la vérification ciblée

| Essai Q2 | Paramètres envoyés | Observation réelle |
|---|---|---|
| Flint, nouvel essai unique | Configuration ci-dessus ; timeout réseau 1 800 s | `TimeoutError: The read operation timed out`, **1 801,109 s** ; aucune réponse complète sauvegardée |
| ERNIE, alternative unique | `baidu/ernie-5.5-flash-preview:free`, `temperature: 0`, `max_tokens: 4096`, `stream: false`, `reasoning: {"enabled": false, "effort": "none"}` ; plafond client 120 s | **HTTP 429**, **0,797 s**, `tpm_rate_limit_exceeded`, `upstream_provider_shared_pool`, fournisseur Baidu |

Flint a terminé sur le timeout réseau de Python avant qu'une interruption
manuelle ait eu à agir. Aucun statut HTTP complet, texte final, compteur de
tokens ou coût de ce nouvel appel n'est disponible dans les traces : ces
valeurs sont **inconnues**, pas nulles ou égales à zéro. L'absence de fichier
`llm_response.json` dans `q2_flint/` reflète cette absence de réponse complète.
La durée observée inclut l'attente réseau et le traitement éventuel en amont ;
elle ne mesure pas séparément la génération. Le plafond de 30 minutes avait
été choisi par extrapolation grossière du premier essai, puis marge ; il
n'était pas imposé par Kilo et s'est révélé trop généreux pour un usage pratique.

Après cet échec, un seul GET du catalogue public actuel a retourné HTTP 200 :
467 modèles, dont les mêmes neuf identifiants `:free`. Le catalogue et les
métadonnées de lecture sont conservés dans `models_response.json` et
`models_request.json`. ERNIE a été choisi pour sa description orientée notamment
code et pour sa variante `none`, explicitement annoncée dans
`opencode.variants` et `reasoning_options` du catalogue officiel. Les deux prix
annoncés sont zéro. Cela ne garantit pas la disponibilité effective de son pool.
Le seed n'a pas été envoyé à ERNIE : il ne figure pas dans ses paramètres pris
en charge. Ses messages restent identiques à ceux des deux essais Flint.

L'erreur Baidu annonce une limite de tokens par minute dans le pool partagé
amont ; elle ne permet pas de déduire le quota chiffré ni de l'attribuer à
l'utilisateur. Aucun `Retry-After` n'a été reçu et aucune reprise n'a été faite.
La compatibilité de la variante `none` est annoncée par le catalogue, mais son
application effective n'a pas été observée puisque le fournisseur a refusé
l'admission de cet appel. Le coût et les tokens consommés ne sont pas fournis.
Les suggestions BYOK/routage de l'erreur n'ont pas été suivies.

Pour borner effectivement l'alternative, le pilote a reçu une option de délai
client global : un thread daemon effectue le seul POST et le client abandonne
l'attente au délai configuré. Ce garde s'ajoute au timeout réseau ; il n'était
pas présent dans le premier appel Flint de ce dossier. Il ne lance aucune
reprise et ne manipule aucun service système. La commande alternative réelle :

```powershell
python -B nl2sparql/experiments/kilo-targeted-2026-12-04/run_once.py send --folder q2_alternative --deadline-seconds 120
```

**Bilan : deux POST Q2, un GET du catalogue, zéro reprise, zéro appel Particle.**
Aucun autre modèle, Q1, Q4 ou Q6 n'a été appelé. Les lectures web des documents
officiels servent uniquement au diagnostic. Aucun `generated.rq` n'existe dans
ces deux tentatives. Aucune validation syntaxique ou exécution Corese n'a donc
été lancée, et aucune comparaison sémantique n'est possible. Les 236 destinations
dont 222 avec météo restent des résultats de référence précédemment vérifiés,
pas des résultats obtenus ici ni une référence réexécutée pour cet essai.

## Interprétation et décision

- **Configuration initiale Flint** : budget atteint et réponse tronquée ; le
  kit officiel justifie un budget plus élevé et un autre échantillonnage.
- **Nouvel essai Flint** : échec d'obtention d'une réponse dans le délai ; les
  traces ne permettent pas de départager réseau, saturation, traitement long
  ou autre problème du fournisseur. Aucune erreur SPARQL du modèle n'est démontrée.
- **ERNIE** : indisponibilité explicite du pool partagé amont. Ce n'est pas un
  échec de traduction NL → SPARQL observé, ni la preuve d'une erreur de paramètre.

L'objectif d'obtenir une requête directement générée, exécutable et équivalente
à Q2 reste non atteint. L'accès anonyme documenté et les prix annoncés à zéro ne
suffisent pas à établir une solution reproductible pour le professeur. Nous
arrêtons ces tests et conservons le backend existant, sans conclure que tous
les modèles Kilo échoueraient à générer du SPARQL. Aucune inférence locale,
installation, téléchargement de logiciel/modèle, modification de données,
mapping, RDF, référence, prompt métier, branche, commit ou push n'a eu lieu.

Le contrôle SHA-256 final retrouve les **122 fichiers préexistants inchangés**
(hors `.git`, caches, `runs/` et `dist/`). Les **19 fichiers créés** sont tous
dans ce dossier ; leur liste exacte figure dans `file_audit.json`. Les traces
des expériences précédentes sont incluses dans ce contrôle et restent intactes.
