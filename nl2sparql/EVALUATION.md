# Évaluation NL → SPARQL

Les expériences réelles du 4 décembre 2026 utilisent GPT-OSS 120B via Cloudflare
Workers AI. Une génération a été conservée pour chaque question française, sans
réparation de la requête ni substitution par une référence. Les tests techniques
et les réexécutions locales des requêtes enregistrées ne sont pas des générations.

| Question officielle | Identifiant dans les traces | Référence | Résultat LLM |
|---|---|---:|---|
| Q1 — destinations depuis LFPG | Q2 | 236 destinations | Équivalence vérifiée après revue des alias |
| Q2 — classement IFR/LIFR | Q4 | 9 362 paires | 16 793 lignes : 7 431 lignes excédentaires |
| Q3 — distance, vent, visibilité | Q6 | 8 703 paires | Équivalence vérifiée après revue des alias |
| Complément historique hors sélection | ancienne Q1 | 14 563 paires | Succès de l'évaluateur d'origine |

## Preuves originales

- Q1 : [traces](experiments/q2-cloudflare-user-agent-2026-12-04/README.md),
  [évaluation automatique](experiments/q2-cloudflare-user-agent-2026-12-04/evaluation.json),
  [revue des alias](experiments/q2-cloudflare-user-agent-2026-12-04/manual_review.json).
- Q2 : [traces](experiments/q4-cloudflare-2026-12-04/README.md),
  [évaluation automatique](experiments/q4-cloudflare-2026-12-04/evaluation.json),
  [comparaison exhaustive](experiments/q4-cloudflare-2026-12-04/comparison_audit.json).
- Q3 : [traces](experiments/q6-cloudflare-2026-12-04/README.md),
  [évaluation automatique](experiments/q6-cloudflare-2026-12-04/evaluation.json),
  [revue](experiments/q6-cloudflare-2026-12-04/manual_review.json),
  [comparaison exhaustive](experiments/q6-cloudflare-2026-12-04/comparison_audit.json).
- Ancienne Q1 : [expérience complémentaire](experiments/q1-cloudflare-2026-12-04/README.md).

Ces fichiers restent inchangés. Ils portent sur le RDF de 517 909 triplets.
Le RDF courant en contient 519 269, après restauration de `NA` et remplacement de
`schema:elevation` par `ex:elevationFeet`. Les requêtes générées enregistrées ont
été réexécutées sur le graphe corrigé sans changer leurs verdicts.
Les tentatives Ollama, OVH et Kilo restent séparées sous `experiments/` ; elles
ne sont pas fusionnées avec les quatre essais Cloudflare.

## Comparaison et analyse des erreurs

L'effectif seul n'est pas une preuve : le comparateur vérifie les clés métier,
doublons, valeurs, absences météo, dates, visibilité et tri demandé.
Une correspondance d'alias doit être justifiée par les motifs RDF et la projection,
pas par la position d'une colonne ou la ressemblance d'un nom.

Les évaluations automatiques originales de Q1 et Q3 sont `manual_review`.
Les revues séparées donnent les correspondances retenues et vérifient ensuite toutes
les valeurs. Elles ne réparent ni le SPARQL ni ses réponses. Le comparateur actuel
laisse tout alias non canonique en revue sauf correspondance explicite ; les cartes
historiques ne sont pas injectées dans les définitions de nouvelles générations.
Le succès historique de l'ancienne Q1 utilisait une règle d'alias plus permissive ;
son verdict original reste conservé.

Pour Q2, les 9 362 paires attendues, leurs scores, catégories, distances et clés de
classement sont corrects. Mais la génération ne déduplique pas les ressources de
routes des différentes compagnies. Elle retourne 16 793 lignes : **l'échec est réel**,
avec 7 431 lignes excédentaires. Le contrôle complémentaire compare chaque ligne,
y compris les doublons, à la paire de référence.

Pour Q3, les huit colonnes métier concordent. Les deux colonnes techniques de
référence, minimum numérique et indicateur de borne, ne sont pas projetées par le
modèle ; leur dérivation depuis la visibilité originale a été contrôlée.
Les 8 703 paires comprennent 1 047 visibilités exactes, 5 579 `6+` et 2 077 `10+`.

| Situation | Verdict / issue CLI |
|---|---|
| Colonnes canoniques et réponses conformes | `equivalent_on_snapshot` / `success` |
| Alignement explicite revu, puis réponses conformes | `equivalent_on_snapshot` / `success_after_alignment` |
| Alias absent, ambigu ou non revu | `manual_review` |
| Valeurs, paires, doublons ou classement incorrects | `semantic_mismatch` / `semantic_error` |
| Syntaxe, politique ou exécution rejetée | `syntax_error`, `policy_error` ou `execution_error` |

## Portée de la méthode

Le prompt fournit le vocabulaire, les unités et les propriétés absentes, mais aussi
une aide substantielle à la résolution :

- Q1 : conseils `OPTIONAL` et interdiction de confondre absence de météo et VFR.
- Q2 : déduplication des routes de compagnies et calcul du nombre d'extrémités IFR/LIFR.
- Q3 : sémantique de `n+`, expression régulière et stratégie IF/conversion/isNumeric.
- Conventions de variables proches des sorties attendues ; un exemple syntaxique
  limité à la liste des noms d'aéroports.

Il s'agit donc d'une **traduction guidée par un schéma et des règles métier explicites**.
Aucune référence, résultat chiffré attendu ou réponse prédéfinie n'est envoyé au LLM.
Le code ne lit les requêtes de référence qu'après la génération.

Le prompt historique a pour SHA-256
`de8018803dd5dafa6ecb00b2cbd152259120da3973d4eb8bb06a18e1c793d229`.
Le prompt actif décrit le schéma corrigé et a pour SHA-256
`99b393262fcae3b596655492add3c5a4f5b1156684b259ca6c229eb54a1e2120`.
Les règles algorithmiques sont identiques ; les prompts historiques sont conservés
dans les traces. Le Worker courant et le client ont été contrôlés compatibles après redéploiement.

Une génération par question et un seul instantané ne mesurent pas la stabilité du
modèle. Même avec température 0 et seed 42, une autre génération peut différer.
La sélection de trois questions intervient après quatre essais : l'ancienne Q1,
réussie, reste visible et Q2, en échec, est conservée. Aucun taux de réussite général
n'est déduit de ces quelques cas guidés.

La génération Q1 impose une date dans son bloc météo, alors que la référence la
rend facultative ; une observation sans date pourrait donc perdre ses autres
attributs. Les générations Q2/Q3 omettent les types explicites `schema:Airport`,
sans effet sur ce graphe. Q3 protège sa conversion par un filtre lexical séparé,
sans validation générale sur tous les moteurs ou formats possibles.
Plusieurs observations par station pourraient multiplier les réponses et nécessiter
une règle temporelle. Les résultats décrivent des observations historiques et des
liaisons enregistrées, pas des vols actuels ni une recommandation de sécurité.
