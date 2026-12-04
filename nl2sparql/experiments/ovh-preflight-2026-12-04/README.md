# Vérification OVHcloud avant migration — 4 décembre 2026

**Décision : migration arrêtée avant toute modification du backend.** Un appel anonyme minimal a réussi, mais la génération SPARQL préalable est bloquée par un quota signalé par la passerelle. Le prototype Ollama existant et ses expériences sont conservés ; aucune version distante fonctionnelle n'est revendiquée.

## Service, modèle et documentation officielle

- Catalogue et URL OpenAI-compatible : [catalogue OVHcloud](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/), base `https://oai.endpoints.kepler.ai.cloud.ovh.net/v1`.
- Modèle candidat : [`laguna-xs-2.1`](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/laguna-xs-2-1/), spécialisé code/raisonnement, MoE de 33B paramètres dont 3B actifs, contexte 128k. Le catalogue contient aussi notamment Mistral-Small-3.2-24B-Instruct-2506 et Qwen3.8-27B. Aucun de ces autres modèles n'a été appelé pour contourner le quota.
- [Capacités et limites](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities) : API compatible OpenAI, limite anonyme annoncée de **2 requêtes/minute/IP/modèle**, contre 400 en mode authentifié, corps généralement limité à 2 Mo. La page annonce ne pas imposer d'autre limite d'usage à cette date.
- [Facturation et cycle de vie](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-billing) : tarification par modèle et possibilités de retrait de modèles. Le catalogue affiche des tarifs ; cela ne prouve pas une gratuité illimitée et pérenne de l'accès anonyme.
- [Page Free AI API](https://www.ovhcloud.com/en/public-cloud/free-ai-api/) : distingue les essais et les offres avec compte/crédits ; elle ne constitue pas une garantie d'accès anonyme permanent. Aucun compte, clé, moyen de paiement ou offre payante n'a été utilisé ici.

## Vérifications réellement effectuées

| Étape | Heure Europe/Paris (UTC+1) | Résultat |
|---|---|---|
| GET `/v1/models`, sans authentification | 08:55:52 | HTTP 200 ; identifiant `laguna-xs-2.1` présent |
| POST minimal : « Reply with exactly OK. » | 08:56:48 environ | HTTP 200, contenu `OK`, modèle `laguna-xs-2.1` |
| POST question simple avec schéma réduit | 08:57:45 | HTTP 429, `API rate limit exceeded` |
| Une seule nouvelle tentative, après au moins 65 secondes | 08:58:50 | HTTP 429, même message |

Les requêtes POST ne portent aucun en-tête `Authorization`, aucun cookie de session ni clé. La génération demandée au test réduit porte seulement sur les codes ICAO et les noms des aéroports en France ; aucune requête de référence ni réponse prédéfinie n'est fournie. Le schéma réduit et le texte envoyé sont dans `sparql_request.json`.

Le deuxième HTTP 429 contient notamment :

```text
ratelimit-limit: 1
ratelimit-remaining: 0
x-ratelimit-limit-year: 1
x-ratelimit-remaining-year: 0
retry-after: 2390471
```

`Retry-After` correspond à environ **27,7 jours**. Cette réponse signale une restriction supplémentaire à la seule limite documentée de 2 appels/minute. La portée exacte du compteur (IP, modèle, passerelle, autre politique) n'est pas établie ; nous ne généralisons pas ce comportement à tous les utilisateurs. L'origine de l'écart documentaire n'est pas démontrée.

L'accès anonyme ponctuel est donc confirmé ; **la génération distante de SPARQL et sa reproductibilité sans compte ne sont pas validées**. Aucun SPARQL distant n'a été obtenu, aucune nouvelle requête distante n'a été exécutée dans Corese, et Q2/Q1/Q4/Q6 n'ont pas été lancées avec OVHcloud. Les résultats des expériences Ollama précédentes restent distincts.

Le premier accès réseau depuis le sandbox Codex était bloqué par `WinError 10013`. Les appels HTTP rapportés ci-dessus ont ensuite été effectués avec l'accès réseau hors sandbox autorisé. Le HTTP 429 est une réponse réelle de la passerelle distante, pas cette erreur locale de socket.

## Reproduction minimale

Python 3.11+ et sa bibliothèque standard suffisent ; aucun `pip install`, SDK, compte ou clé n'est requis pour le diagnostic. Internet doit permettre l'accès HTTPS au domaine officiel.

```powershell
# Vérifier la requête préparée sans aucun appel réseau :
python -B nl2sparql/experiments/ovh-preflight-2026-12-04/reproduce.py --dry-run

# Une seule requête anonyme de génération, sans reprise automatique :
python -B nl2sparql/experiments/ovh-preflight-2026-12-04/reproduce.py
```

La seconde commande peut consommer le quota disponible. Elle est fournie pour une reproduction décidée par l'utilisateur ; ne pas la répéter face au long délai reçu. Elle n'exécute pas la réponse dans Corese, n'écrit aucun fichier et ne migre pas le prototype.

Les fichiers `minimal_*`, `sparql_*` et `sparql_retry_*` conservent les requêtes, réponses brutes et métadonnées mesurées. Le résultat minimal inclut les champs retournés par le fournisseur ; seul `choices[0].message.content` constitue la réponse finale.

Aucun composant Ollama, contrôle mémoire, prompt existant, test, référence, dataset, mapping ou Turtle n'a été retiré ou modifié. Aucun processus ou service n'a été arrêté. Le ZIP reste celui du prototype local, enrichi de ce diagnostic, et ne doit pas être présenté comme une livraison distante finalisée.
