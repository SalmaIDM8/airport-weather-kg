# Worker Cloudflare et client Python

Le Worker fournit `POST /generate` avec un corps `{"question": "..."}`. Il appelle
GPT-OSS 120B via le binding Workers AI `AI`. Le client envoie une question, reçoit
une proposition SPARQL, puis la valide localement avec Corese.

## Contrat

Le modèle est `@cf/openai/gpt-oss-120b`. Les paramètres sont fixes :
`max_tokens: 4096`, `temperature: 0`, `seed: 42`, `stream: false`,
`reasoning: {effort: "low"}`. Le client ne peut pas remplacer modèle, système ou budget.

`SYSTEM` contient `prompts/system.txt` + deux sauts de ligne + `prompts/schema.txt`.
Le prompt actif a pour SHA-256 :
`99b393262fcae3b596655492add3c5a4f5b1156684b259ca6c229eb54a1e2120`.
La compatibilité de ce prompt entre le Worker redéployé et le client a été vérifiée :
HTTP 200, empreintes identiques et SPARQL accepté par la politique AST.

Le Worker renvoie le modèle, les paramètres, les messages, l'empreinte, la réponse
brute et le SPARQL extrait. Le client vérifie le contrat et compare la requête à
la réponse finale brute. Les réponses Chat Completions et Responses sont prises
en charge ; une réponse incomplète, refusée ou limitée en tokens n'est pas exécutée.
Le raisonnement n'est pas utilisé comme réponse finale.

Après un changement volontaire des prompts, `python -B nl2sparql/cloudflare/sync_prompt.py`
actualise leur copie dans le JS. Le propriétaire doit alors redéployer manuellement
le fichier complet `worker.js` ; le client refuse les réponses dont le prompt diffère.
Les commentaires du fichier JS ne participent pas à cette empreinte.

## Configuration et utilisation

```powershell
$env:NL2SPARQL_WORKER_URL = 'https://noisy-band-ed0d.othmanegartani.workers.dev/generate'
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json doctor
# Un appel réel :
python -B -m nl2sparql --config nl2sparql/config.cloudflare.json ask "Combien d'aéroports contient le graphe ?"
```

Le profil accepte aussi `worker_url` ; la variable d'environnement est prioritaire.
L'URL doit être HTTPS, sans identifiant, query ou fragment, avec le chemin `/generate`.
Les redirections sont refusées. Le client déclare un User-Agent applicatif.
`doctor` ne contacte pas le Worker ; il vérifie uniquement la configuration locale.

La réponse brute et les métadonnées sont conservées sous `runs/` avant extraction.
Les générations de référence enregistrées utilisent leurs anciens identifiants ;
voir [l'évaluation et les preuves](../EVALUATION.md).

## Limites du service public

Corps JSON ≤ 16 384 octets, question ≤ 5 000 caractères. Le Worker répond au plus
après 60 s ; le délai total client est de 90 s, sans reprise automatique. L'inférence
amont peut continuer après un abandon. Les erreurs publiques sont structurées et
ne révèlent pas les exceptions internes.

Le binding facultatif `GENERATION_LIMITER` permet de limiter la fréquence par IP ;
sans lui, aucun contrôle de fréquence n'est revendiqué. `wrangler.example.jsonc`
fournit une configuration propriétaire d'exemple. Le compte hébergeur et le binding
`AI` sont nécessaires au déploiement ; le professeur n'a besoin que de l'URL.
Les quotas de l'offre gratuite et la disponibilité du modèle peuvent limiter la démo.
Seuls question et schéma sont transmis ; aucune donnée sensible n'est prévue.

Les [tests locaux](../TESTS.md) utilisent `env.AI.run` simulé et vérifient aussi la
concordance exacte entre les prompts et la copie embarquée. Aucun déploiement n'est
réalisé par les commandes Python du prototype.
