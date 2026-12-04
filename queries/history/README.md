# Références historiques du 4 décembre 2026

Les quatre fichiers `.rq` sont les références originales, conservées sans
modification. `cases.extra.json` conserve également la définition originale de
l'ancienne Q1 ; ses chemins décrivent l'organisation de l'époque.

| Parcours actuel | Identifiant historique | Référence actuelle |
|---|---|---|
| Q1 — destinations depuis LFPG | Q2 | `../q1.rq` |
| Q2 — classement IFR/LIFR | Q4 | `../q2.rq` |
| Q3 — distance, vent, visibilité | Q6 | `../q3.rq` |
| Complément historique uniquement | Q1 | `q1.rq` |

Les dossiers `nl2sparql/experiments/` conservent leurs noms, prompts, requêtes,
réponses, résultats et empreintes d'origine. Leurs identifiants ne sont pas ceux
du parcours officiel actuel. La correspondance est appliquée explicitement
lorsque les tests relisent ces expériences.

Pour vérifier aussi l'ancienne Q1 localement, sans LLM :

```powershell
python -B queries/verify.py --include-historical-q1 --results-dir queries/results/lot1-with-history
```

Les nouveaux exports utilisent le nom `historical_q1.json`, distinct de Q1 officielle.
