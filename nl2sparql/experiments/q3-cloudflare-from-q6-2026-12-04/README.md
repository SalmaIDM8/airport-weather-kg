# Q6 réelle — Cloudflare Workers AI / GPT-OSS 120B

Le 4 décembre 2026, une seule génération Q6 a été effectuée, sans reprise ni
appel Q1/Q2/Q4. La requête est valide, autorisée en lecture seule et exécutée
avec succès par Corese. Après revue des alias de colonnes, les résultats sont
**équivalents à la référence sur l'instantané : 8 703 paires orientées distinctes**.
La génération et ses résultats n'ont pas été corrigés.

## Protocole et génération

`doctor` réussit : profil Cloudflare, Java et Corese disponibles, RAM libre
mesurée à 1,871 Gio. Il ne contacte pas le Worker ; l'appel réel HTTP 200
confirme ensuite son fonctionnement.

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://noisy-band-ed0d.othmanegartani.workers.dev/generate'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json doctor
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json evaluate --only q6
```

Relancer `evaluate` effectuerait un nouvel appel ; aucune relance n'a été faite.
Les comparaisons complémentaires exploitent uniquement les résultats enregistrés
et les CSV/JSON préparés, sans nouvelle exécution SPARQL ni appel réseau.

- Modèle inchangé : `@cf/openai/gpt-oss-120b`.
- Paramètres inchangés : `max_tokens: 4096`, `temperature: 0`, `seed: 42`,
  `stream: false`, `reasoning: {effort: "low"}`.
- Prompt et schéma inchangés, SHA-256 combiné :
  `de8018803dd5dafa6ecb00b2cbd152259120da3973d4eb8bb06a18e1c793d229`.
  Aucune requête de référence n'est transmise au modèle.
- User-Agent : `airport-weather-kg-nl2sparql/1.0`.
- HTTP **200**, durée client **21,031 s**, durée déclarée Worker **20,724 s**.
- **1 630 tokens d'entrée**, **2 395 de complétion**, **4 025 au total** ;
  **215,15875244140625 Neurons** déclarés par le service.

## Conservation des traces

Tous les fichiers de `nl2sparql/runs/20261204T213916Z_evaluate_efed9a/` sont
copiés ici avec vérification d'identité octet par octet.

- [Question](q6_question/question.json), [requête HTTP](q6_question/request.json).
- [Prompt](q6_question/prompt.json), [métadonnées et paramètres](q6_question/generation.json).
- [Réponse HTTP brute](q6_question/worker_response.json),
  [réponse du modèle](q6_question/llm_response.json).
- [Requête SPARQL générée intégrale](q6_question/generated.rq).
- [Entrée Corese](q6_question/corese_request.json),
  [résultats complets](q6_question/corese_result.json), [journal](q6_question/corese.log).
- [Évaluation automatique originale](evaluation.json),
  [revue des alias](manual_review.json), [audit détaillé](comparison_audit.json).

## Évaluation automatique et revue complémentaire

Corese **4.6.5**, Java **25.0.2**, **517 909 triplets**, graphe par défaut sans
inférence RDFS. Le véritable parseur et la politique AST de lecture seule
acceptent la génération. La référence et la génération s'exécutent avec le
statut `ok`, en **1 832 ms** et **596 ms** de requête respectivement, hors
préparation et chargement.

Le CLI termine avec le code **1**, `status: manual_review`, parce que plusieurs
noms de variables ne sont pas reconnus automatiquement. Ce statut ne traduit
ni une erreur de syntaxe ni un échec Corese. L'évaluation originale est conservée.
La lecture des motifs RDF justifie l'alignement hors ligne suivant :

| Colonne de référence | Colonne générée |
|---|---|
| departureIcao / departureName | depIcao / depName |
| arrivalIcao / arrivalName | arrIcao / arrName |
| distanceKm | distance |
| windSpeedKnots | wind |
| visibilityRaw | visRaw |
| observationTime | obsTime |

Le comparateur existant, appelé uniquement sur les résultats enregistrés avec
ces alias explicites, retourne `equivalent_on_snapshot`. Ni le comparateur,
ni `cases.json`, ni la requête n'ont été modifiés.

- **8 703 paires distinctes**, **0 doublon métier**.
- **0 paire manquante**, **0 supplémentaire**.
- **69 624 cellules typées** comparées : aucune différence sur les codes, noms,
  distances, vents, visibilités originales et dates, y compris les datatypes.
- **0 ligne** sans route source admissible sans escale, avec distance >= 1 000,
  vent >= 15, visibilité invalide ou minimum inférieur à 5.
- **0 cellule non liée** dans les huit colonnes générées.

La référence projette aussi `visibilityMinimumMiles` et `visibilityIsLowerBound`,
deux colonnes techniques que la question naturelle ne demande pas explicitement.
La génération conserve bien la visibilité originale. Le contrôle complémentaire
dérive séparément le minimum et le statut de borne à partir de cette chaîne :
aucune divergence avec les deux colonnes de référence, sans les ajouter aux
résultats du modèle.

Un calcul indépendant sur les CSV/JSON préparés retrouve **8 703 paires** et
compare leurs huit valeurs : **aucune paire ou mesure différente**.

## Visibilité

| Forme | Paires générées et de référence |
|---|---:|
| Valeurs exactes | 1 047 |
| Bornes inférieures `6+` | 5 579 |
| Bornes inférieures `10+` | 2 077 |
| Total | 8 703 |

Les valeurs exactes comprennent notamment `5` (120 paires), `5.59` (197),
`6` (140), ainsi que `7`, `8`, `9`, `12`, `14`, `15`, `20`, `25` et `30`.
La répartition complète figure dans `comparison_audit.json`.

Par inspection de la requête, la REGEX valide la totalité de la chaîne : entier
ou décimal non négatif, avec un suffixe `+` facultatif. Le suffixe final est
retiré pour calculer le minimum servant au filtre `>= 5`. La valeur numérique
n'est pas projetée comme mesure exacte ; `visRaw` reste inchangée. Un suffixe
`+` n'entraîne donc pas une admission automatique et aucune interprétation de
`-` n'est ajoutée. Les mesures et la date sont exigées par les motifs de triplets.

Ces propriétés de la règle sont une analyse statique, distincte des contrôles
effectués sur les résultats réels. Aucun jeu de valeurs synthétiques n'a été
exécuté pendant cet essai.

## Limites

Le contrôle lexical est un `FILTER` séparé. Contrairement à la recommandation
du prompt, la condition de l'`IF` protégeant les conversions ne contient pas la
REGEX : elle teste seulement le suffixe. Aucun échec Corese n'est observé sur
l'instantané, mais cet essai ne teste pas séparément son comportement sur de
nouveaux littéraux invalides ou sur d'autres moteurs.

La génération omet aussi les contraintes `a schema:Airport` de la référence,
sans effet observé ici ; un autre graphe comportant des extrémités non typées
pourrait produire des écarts. Elle ne contient pas d'`ORDER BY`, mais la question
ne demande aucun tri. Plusieurs observations futures par aéroport pourraient
produire plusieurs lignes par paire avec des mesures ou dates différentes.

L'équivalence sur cet instantané et cette génération n'établit pas une garantie
sur tous les graphes ou les générations futures. Les observations sont historiques
et les liaisons enregistrées ne prouvent pas une activité commerciale actuelle.
Le commentaire « Direct flight » du modèle ne change pas cette portée métier.

Aucun prompt, paramètre, modèle, Worker, code applicatif, donnée, mapping, RDF
ou référence n'a été modifié. Aucun nettoyage de l'ancien prototype ni choix
final de questions n'a été engagé. Seuls les nouveaux artefacts Q6 ont été créés.
