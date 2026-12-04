> État du 5 décembre 2026 : Q1 = ancienne Q2, Q2 = ancienne Q4, Q3 = ancienne Q6.
> Les preuves ci-dessous restent celles du 4 décembre, sur le RDF de 517 909 triplets.
> Le schéma actif a depuis été corrigé (`ex:elevationFeet`, codes `NA` préservés).
> Son prompt local et le Worker local sont synchronisés ; un redéploiement manuel est requis.
> Aucun nouvel appel LLM n'a été effectué. L'empreinte `de8018…` mentionnée plus bas
> est celle des expériences originales, pas celle du prompt actif corrigé.

# Évaluation officielle : Q1, Q2, Q3

Décision finale : exactement **trois competency questions officielles**, numérotées Q1/Q2/Q3. Les identifiants historiques Q2/Q4/Q6 restent dans les archives. Le fichier `cases.json` ne contient que Q1, Q2 et Q3.
`cases.extra.json` conserve l'ancienne Q1 comme expérience complémentaire ; sa référence
`queries/history/q1.rq` et toutes les traces historiques restent inchangées.

Les résultats ci-dessous proviennent des générations réelles du 4 décembre
2026. **Aucun nouvel appel LLM pendant l'harmonisation.** Les tests techniques
et les références réexécutées localement ne sont pas des générations du modèle.

## Résultats réels et preuves

| Cas | Référence | Sortie originale du LLM | Verdict documenté |
|---|---:|---|---|
| **Q1 officielle** | 236 destinations, 222 avec météo | 236 destinations et toutes les valeurs conformes | Équivalence vérifiée après revue des alias ; évaluation automatique originale `manual_review` conservée |
| **Q2 officielle** | 9 362 paires : 919 de score 2, 8 443 de score 1 | 16 793 lignes, 9 362 paires distinctes ; 7 431 lignes excédentaires | **Écart sémantique réel : déduplication absente**, malgré des paires, scores, catégories, distances et un classement corrects |
| **Q3 officielle** | 8 703 paires | 8 703 paires, valeurs conformes, aucun doublon | Équivalence vérifiée après revue des alias ; évaluation automatique originale `manual_review` conservée |
| ancienne Q1 complémentaire | 14 563 paires | 14 563 paires et valeurs conformes | Succès de l'évaluateur d'origine ; deux alias de date alors reconnus automatiquement, confirmés par le contrôle complémentaire |

Les nombres seuls ne suffisent pas : les contrôles vérifient les identifiants,
les valeurs, les absences, les doublons et le classement demandé.

- [Q1 : traces et revue](experiments/q2-cloudflare-user-agent-2026-12-04/README.md),
  [évaluation originale](experiments/q2-cloudflare-user-agent-2026-12-04/evaluation.json),
  [revue d'alias](experiments/q2-cloudflare-user-agent-2026-12-04/manual_review.json).
- [Q2 : traces et analyse](experiments/q4-cloudflare-2026-12-04/README.md),
  [évaluation originale](experiments/q4-cloudflare-2026-12-04/evaluation.json),
  [audit de chaque ligne et des CSV/JSON](experiments/q4-cloudflare-2026-12-04/comparison_audit.json).
- [Q3 : traces et analyse](experiments/q6-cloudflare-2026-12-04/README.md),
  [évaluation originale](experiments/q6-cloudflare-2026-12-04/evaluation.json),
  [revue d'alias](experiments/q6-cloudflare-2026-12-04/manual_review.json).
- [ancienne Q1 complémentaire : traces inchangées](experiments/q1-cloudflare-2026-12-04/README.md).

Pour Q3, **1 047** paires ont une visibilité exacte, **5 579** une borne `6+`
et **2 077** une borne `10+`. Le minimum numérique est utilisé pour le seuil,
sans présenter `n+` comme une mesure exacte ; la chaîne originale est conservée.
Les huit valeurs métier sont comparées. Les deux colonnes techniques de référence
`visibilityMinimumMiles` et `visibilityIsLowerBound` ne sont pas projetées par le
modèle, mais leur dérivation depuis la visibilité originale a été contrôlée.

## Ce que valide le comparateur actuel

Le comparateur ne répare jamais le SPARQL ni ses résultats. Il reconnaît les
rôles canoniques et propose quelques alias, mais **un alias différent exige une
correspondance explicite après inspection sémantique** des motifs RDF et de la
projection. Un nom familier, l'ordre des colonnes ou un effectif égal ne justifient
pas cet alignement. Des correspondances ambiguës ou partageant une colonne entre
plusieurs rôles restent `manual_review`.

Une revue doit conserver : le résultat automatique original, les correspondances
retenues et leur justification, puis la comparaison exhaustive des résultats
enregistrés. Une carte ne vaut que pour la requête examinée : ne pas la réutiliser
aveuglément pour une nouvelle génération. Les cartes des revues Q1 et Q3 restent
dans leurs fichiers d'expérience ; elles ne sont pas injectées dans `cases.json`.

| Situation | Résultat de comparaison / issue CLI |
|---|---|
| Rôles canoniques, paires et valeurs conformes | `equivalent_on_snapshot` / `success` |
| Alignement explicite préalablement justifié, puis comparaison conforme | `equivalent_on_snapshot`, base `reviewed_column_mapping` / `success_after_alignment` |
| Alias absent, proposé mais non revu, ou ambigu | `manual_review` |
| Paires, valeurs, doublons ou classement incorrects | `semantic_mismatch` / `semantic_error` |
| Syntaxe, politique ou exécution rejetée | `syntax_error`, `policy_error` ou `execution_error` |

« Succès » signifie équivalence des résultats sur l'instantané contrôlé, pas
identité textuelle du SPARQL ni preuve de correction sur tous les graphes.
La règle plus prudente sur les alias s'applique aux futures comparaisons ; elle
ne réécrit pas les verdicts historiques, notamment celui de l'ancienne Q1. Les tests relisent
les revues Q1/Q3 et confirment que Q2 demeure un échec.

## Réserves méthodologiques sur le prompt des expériences

Le prompt des quatre appels Cloudflare archivés a pour SHA-256
`de8018803dd5dafa6ecb00b2cbd152259120da3973d4eb8bb06a18e1c793d229`.
Ses messages restent dans les traces originales. Le prompt actif corrigé a pour
SHA-256 `99b393262fcae3b596655492add3c5a4f5b1156684b259ca6c229eb54a1e2120`.
La copie `SYSTEM` du Worker local correspond au prompt actif ; le Worker distant
n'a pas été redéployé ni sollicité pendant le lot 1. Les réserves algorithmiques
ci-dessous s'appliquent aux deux versions, dont les règles métier sont identiques.

Le contexte contient du vocabulaire RDF et des unités, mais aussi des instructions
qui guident substantiellement la résolution :

- **Q1** : `system.txt`, lignes 13–14 et 34–36, recommande OPTIONAL, interdit
  d'inventer des mesures et de traiter une météo absente comme VFR. C'est utile
  au-delà de Q1, mais cela facilite sa difficulté centrale. Le prompt système
  et le schéma ne codent pas LFPG ; ce paramètre vient de la question naturelle.
- **Q2** : `system.txt`, lignes 38–43, demande explicitement la déduplication des
  routes de compagnies et le comptage des extrémités IFR/LIFR connues. Il donne
  donc une partie de l'algorithme de score, au-delà d'une simple description RDF.
- **Q3** : `schema.txt`, lignes 40–49, donne la sémantique des bornes, le test
  `n >= t`, une REGEX précise et une stratégie IF/conversion/isNumeric. Les
  unités et le sens de `+` sont des connaissances nécessaires ; les conseils
  de construction SPARQL apportent une aide algorithmique supplémentaire.
- La liste de variables conseillées (`system.txt`, lignes 45–50) est alignée
  sur les sorties attendues. L'exemple SPARQL ne liste que les noms d'aéroports
  et ne répond à aucune question officielle.

Il faut présenter l'expérience comme une **traduction guidée par un schéma et
des règles métier explicites**, avec aide à la construction de certaines règles,
et non comme une traduction autonome à partir du seul vocabulaire. Aucune
requête de référence, aucun résultat chiffré attendu ni réponse prédéfinie n'est
fourni au modèle. Le prompt et ses paramètres sont communs aux quatre appels
Cloudflare ; les références ne sont lues qu'après la génération.

La sélection finale de trois questions intervient **après** quatre expériences.
L’ancienne Q1, pourtant réussie, reste visible comme complément ; Q2, en échec, est conservée
dans les trois officielles. Il ne faut ni masquer cette chronologie ni calculer
un taux de réussite général à partir de ces quelques cas guidés.

## Limites de généralisation et reproductibilité

- Un appel par question et une seule distribution de données ne mesurent pas
  la stabilité du modèle. Même avec température 0 et seed 42, une nouvelle
  génération distante peut différer.
- Q1 impose une date dans son bloc météo OPTIONAL, contrairement à la référence
  qui la rend facultative. Pas d'écart ici ; une observation sans date pourrait
  perdre ses autres attributs dans la sortie du modèle.
- Les générations omettent les contraintes explicites de type `schema:Airport`,
  sans effet observé sur ce graphe. Q3 utilise un FILTER lexical séparé plutôt
  qu'un IF conditionné par la REGEX avant conversion ; aucun échec Corese ici,
  sans validation générale sur tous les littéraux ou moteurs.
- L'instantané comprend une observation par station ; plusieurs observations
  pourraient multiplier les résultats et imposeraient de préciser la temporalité.
  Les routes ne prouvent pas une activité commerciale actuelle.
- Le professeur n'a pas besoin de compte ou clé pour appeler le Worker public
  existant. Son maintien, son quota et son accès au modèle dépendent du compte
  Cloudflare de l'hébergeur. Recréer son propre Worker nécessiterait un compte.
- Les anciennes tentatives Ollama, OVH et Kilo restent archivées avec leurs
  limites. Elles ne sont pas fusionnées avec les quatre essais Cloudflare.
