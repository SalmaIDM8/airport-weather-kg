# Q2 réelle — Cloudflare GPT-OSS 120B et User-Agent applicatif

Le 4 décembre 2026, un seul nouvel appel Q2 a été effectué après les tests
locaux, sans nouvelle tentative automatique. **HTTP 200, SPARQL accepté et
exécuté par Corese, résultats équivalents à la référence sur l'instantané.**

## Changement de transport et protocole

L'ancien client n'explicitait pas `User-Agent`. L'opener réel de Python 3.11.9
prépare `Python-urllib/3.11`, reproduit hors ligne en interceptant le transport
HTTPS avant tout réseau. Les traces de l'ancien appel 403/1010 ne contenaient
pas de capture des en-têtes reçus par le serveur : cette identification est
une reconstruction vérifiée du comportement du client.

Le nouveau client envoie `User-Agent: airport-weather-kg-nl2sparql/1.0`, sans
identité de navigateur. Content-Type, Accept, méthode POST, JSON de question,
URL, délais, absence d'authentification et refus des redirections restent
inchangés. L'en-tête est désormais conservé dans `request.json` et
`generation.json`. Le test de régression intercepte l'en-tête après préparation
effective par urllib, et vérifie aussi le corps et les autres paramètres.

[Cloudflare workers.dev](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/)
documente le blocage de certains clients par défaut et recommande cet
identifiant descriptif. Aucune protection ni aucun Worker n'a été modifié.
[Erreur 1010](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-1xxx-errors/error-1010/)

**11 tests Python ciblés hors ligne passent avant l'appel**, puis `doctor`
réussit avec le profil Cloudflare (Java/Corese disponibles). Les mocks des
tests ne sont pas présentés comme des générations LLM. Le seul appel réel :

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://noisy-band-ed0d.othmanegartani.workers.dev/generate'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate --only q2
```

Le modèle demandé par le Worker est `@cf/openai/gpt-oss-120b` ; les paramètres
déclarés sont inchangés : `max_tokens: 4096`, `temperature: 0`, `seed: 42`,
`stream: false`, `reasoning: {effort: "low"}`. Le prompt déclaré correspond
exactement aux fichiers du projet, empreinte
`de8018803dd5dafa6ecb00b2cbd152259120da3973d4eb8bb06a18e1c793d229`.
Le modèle n'a reçu aucune référence SPARQL. Le retour signale
`rate_limit_active: false` pour le binding de fréquence facultatif.

## Réponse et exécution réelles

- HTTP **200**, durée client **25,438 s**, durée déclarée Worker **25,098 s**.
- `finish_reason: stop` ; **1 580 tokens d'entrée**, **1 169 tokens de
  complétion**, **2 749 tokens au total** ; **129,97695922851562 Neurons** déclarés.
- La requête réelle, inchangée, est dans [generated.rq](q2_question/generated.rq).
  Réponse brute et messages réellement déclarés sont dans le même dossier.
- Corese **4.6.5**, Java **25.0.2**, graphe de **517 909 triplets**, sans
  inférence RDFS. Validation syntaxique et politique SELECT réussies ; référence
  et génération exécutées, avec respectivement 1 159 ms et 432 ms de requête.

## Comparaison, sans correction de la génération

Le CLI termine avec le code **1** et `status: manual_review`, parce que
`obsTime` n'est pas un alias automatiquement reconnu d'`observationTime`.
Ce n'est pas une erreur HTTP, syntaxique ou d'exécution. Le fichier
[evaluation.json](evaluation.json) original est conservé tel quel.

La lecture du SPARQL confirme `?obs sosa:resultTime ?obsTime`. La revue
[manual_review.json](manual_review.json) aligne explicitement cette seule
colonne, puis compare les identifiants et **toutes les cellules** avec le
comparateur existant, sur les résultats déjà enregistrés : aucun nouvel appel
LLM, aucune réexécution ni modification de requête, de cas ou du comparateur.

| Mesure | Référence | Génération |
|---|---:|---:|
| Destinations distinctes | 236 | 236 |
| Catégorie, vent et date renseignés | 222 | 222 |
| Destinations sans météo | 14 | 14 |
| Température renseignée | 220 | 220 |
| Doublons métier | 0 | 0 |

La revue retrouve **0 destination manquante, 0 supplémentaire et 0 ligne avec
des valeurs différentes**. Le résultat est `equivalent_on_snapshot`.
Le départ LFPG, le filtre `stops = 0`, les jointures RDF, les valeurs absentes
et DISTINCT sont correctement traités. Aucun tri n'est demandé par Q2.

Limite structurelle : le modèle exige une date dans le bloc météo OPTIONAL,
alors que la référence rend cette date elle-même facultative. Aucune ligne
de référence Q2 de cet instantané n'a de météo sans date, donc aucune différence
n'est observée. Sur des données comportant une observation sans date, les
autres champs de cette observation pourraient être perdus par la génération.
L'équivalence sur l'instantané n'est pas une preuve sur tous les graphes possibles.

Les artefacts sont une copie fidèle de
`nl2sparql/runs/20261204T211239Z_evaluate_c7ee19/`, sélectionnée pour conservation
dans le ZIP. Q1/Q4/Q6 n'ont pas été appelées. Le profil Ollama et l'architecture
existante restent conservés ; aucune migration globale ou suppression n'a été
effectuée pendant cet essai.
