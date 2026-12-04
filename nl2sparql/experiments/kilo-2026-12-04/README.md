# Essais anonymes Kilo AI Gateway — 4 décembre 2026

**Décision : migration arrêtée avant remplacement d'Ollama.** L'accès anonyme gratuit fonctionne, mais ces essais Q2 n'ont fourni aucun SPARQL final à valider ou exécuter. Ils ne démontrent ni la qualité NL → SPARQL ni l'incapacité générale des autres modèles Kilo. Aucun « OK » ni autre test artificiel n'a été envoyé.

## Documentation et catalogue réellement vérifiés

- [Authentification](https://kilo.ai/docs/gateway/authentication) : accès sans clé ni compte aux modèles gratuits, identifiés notamment par le suffixe `:free` ; limite annoncée de **200 requêtes/heure/IP**.
- [Modèles et fournisseurs](https://kilo.ai/docs/gateway/models-and-providers) : catalogue public `GET https://ai-gateway.kilo.ai/api/v1/models`, disponibilité des modèles gratuits variable. Les exemples GLM/MiniMax de la page ne sont pas une liste garantie.
- [Usage et facturation](https://kilo.ai/docs/gateway/usage-and-billing) : les modèles `:free` ont un coût nul ; l'usage reste comptabilisé. Des limites du fournisseur amont peuvent s'ajouter à celles de la passerelle.
- [API](https://kilo.ai/docs/gateway/api-reference) : `POST https://ai-gateway.kilo.ai/api/v1/chat/completions`, format compatible OpenAI. Aucun SDK n'est nécessaire.

Le GET public a renvoyé HTTP 200, avec **466 modèles**, dont neuf identifiants `:free`. La liste et les prix sont conservés dans `models_response.json`. Elle comprend notamment Flint 1.1, Particle-1, ERNIE-5.5-Flash-Preview, LFM3-1.7B et quatre modèles NVIDIA ; ScaleDown Toolcall est contraint aux appels d'outils et ne convient pas à notre génération libre de texte SPARQL. Les modèles gratuits peuvent disparaître ou changer de fournisseur. Certains fournisseurs gratuits peuvent conserver les entrées/sorties ; les conditions NVIDIA sont explicitement signalées dans la documentation. Aucun modèle NVIDIA n'a été appelé ici.

## Modèles choisis et protocole

Le premier candidat **`recursive/flint-v1.1:free`** est décrit dans le catalogue comme un modèle MoE orienté code, avec 39,8B paramètres totaux et 2,5B actifs. Son prix d'entrée et de sortie est zéro. Le premier appel de génération Kilo a porté directement sur **Q2**, avec le message système et le schéma exacts du prototype et la question de `cases.json`, sans requête de référence ni réponse prédéfinie.

Après la réponse finale absente de Flint, le second candidat **`particle-ai/particle-1:free`** a été choisi pour sa description de modèle de code économe en tokens. Il ne s'agit pas d'un changement destiné à contourner une limite : Flint avait répondu HTTP 200, sans erreur de quota. Particle a ensuite reçu une unique reprise sur le même identifiant et le même fournisseur, après son délai de reprise explicite. Aucun routage alternatif, compte ou BYOK n'a été utilisé.

Les trois appels ont transmis exactement les mêmes messages système/utilisateur que l'essai local syntax-v2. Les paramètres distants et leurs différences sont intégralement conservés dans chaque `prompt.json` : température 0, seed 42, mode non streaming ; budget 4 096 pour Flint, puis 8 192 et `reasoning_effort: low` pour Particle. Ils ne sont pas présentés comme une comparaison contrôlée de modèles : l'objectif était d'obtenir un premier SPARQL réellement exploitable.

## Résultats réellement observés

| Tentative Q2 | Résultat HTTP | Résultat utile |
|---|---|---|
| Flint 1.1 | 200, coût déclaré 0, environ 171,8 s | `content: null`, `finish_reason: length`, aucun SPARQL final |
| Particle-1 | 429, environ 8,6 s | `admission_queue_timeout`, pool partagé du fournisseur amont |
| Particle-1, unique reprise | 429, environ 8,7 s | Même erreur amont |

Flint annonce 4 096 tokens de complétion, égaux au budget, et un compteur de raisonnement de 4 873 : ces deux métriques fournies sont incohérentes, elles ne sont pas corrigées ni utilisées pour déduire une mesure exacte du raisonnement. Les faits décisifs sont `finish_reason: length` et l'absence de contenu final. Une limite plus élevée pourrait changer ce résultat ; cela n'a pas été vérifié avec Flint. Le champ de raisonnement brut ne constitue pas une requête finale et n'a jamais été extrait pour exécution.

Pour Particle, l'erreur déclare explicitement :

```text
provider_error_code: admission_queue_timeout
limit_source: upstream_provider_shared_pool
retry_after_seconds: 1
```

La reprise a commencé **77,83 secondes après le début du précédent appel**, donc après son délai demandé. Elle n'a pas contourné le quota ni changé de fournisseur. Les suggestions de l'erreur proposant une clé personnelle ou un autre routage n'ont pas été suivies. La portée de l'indisponibilité future n'est pas établie : cette erreur ne prouve pas une indisponibilité permanente ou générale du service.

**Aucun fichier `generated.rq` n'a été produit, aucune validation syntaxique de sortie Kilo ni exécution Corese n'a eu lieu.** Les résultats ne sont pas de zéro destination ; aucun résultat généré n'existe à comparer à la référence Q2. Les comptes de référence 236 destinations / 222 avec météo restent ceux des validations précédentes, pas des résultats Kilo. Q1/Q4/Q6 n'ont pas été lancées avec Kilo.

Les sous-dossiers `q2/`, `q2_particle/`, `q2_particle_retry/` conservent questions, prompts, réponses brutes, métadonnées et états d'évaluation. `manifest.json` sépare les limites de génération et l'indisponibilité amont. L'identifiant `user_id` retourné dans l'erreur provient de la passerelle ; aucun compte utilisateur n'a été créé par le prototype.

## Reproduction sans clé, compte ni modèle local

Le diagnostic utilise Python 3.11+ et sa bibliothèque standard, avec un accès HTTPS. Aucune installation de bibliothèque, compte, clé ou téléchargement de modèle n'est nécessaire pour l'appel de diagnostic. Corese n'est pas requis pour reproduire une réponse HTTP ; le prototype complet reste local tant que la génération distante n'est pas validée.

```powershell
# Voir le vrai prompt Q2 sans aucun appel réseau :
python -B nl2sparql/experiments/kilo-2026-12-04/reproduce.py --dry-run

# Une seule génération Q2 avec le candidat initial, sans reprise automatique :
python -B nl2sparql/experiments/kilo-2026-12-04/reproduce.py

# Choisir explicitement le second candidat, toujours sur Q2 :
python -B nl2sparql/experiments/kilo-2026-12-04/reproduce.py --attempt particle
```

Le script ne réutilise aucune réponse enregistrée comme réponse du LLM. Il envoie le prompt enregistré, conserve toute nouvelle réponse dans un nouveau dossier `nl2sparql/runs/`, et n'exécute rien dans Corese. Il n'effectue aucune reprise automatique, recherche d'autre fournisseur ou création de compte. Ne pas répéter les appels face aux limitations : respecter Retry-After et le quota partagé par IP. Seuls les modes `--dry-run` ont été testés pour ce script après les trois appels réels décrits ci-dessus ; aucun appel supplémentaire n'a été fait pour le tester.

Même avec température et seed fixes, aucune identité future des résultats n'est garantie : implémentation du fournisseur, routage de l'identifiant gratuit, capacité partagée et modèle servi peuvent évoluer. Les essais actuels justifient de **conserver l'architecture existante**, pas de présenter au professeur une solution distante finalisée. Aucun backend, configuration, prompt existant, test, référence, donnée, mapping ou Turtle n'a été modifié ; aucune ancienne expérience n'a été supprimée et aucun processus n'a été arrêté.
