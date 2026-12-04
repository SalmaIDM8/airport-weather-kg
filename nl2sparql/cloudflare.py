"""Anonymous Worker client. Standard library only, no direct Workers AI call."""
from datetime import datetime, timezone
import hashlib
import json
import queue
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import build_opener, HTTPRedirectHandler, Request

from .runtime import MODULE, PrototypeError, corese_install, extract_query, write_json

MODEL = "@cf/openai/gpt-oss-120b"
MAX_RESPONSE_BYTES = 512_000
USER_AGENT = "airport-weather-kg-nl2sparql/1.0"
HTTP_HEADERS = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": USER_AGENT}


def worker_url(config):
    value = config.get("worker_url", "")
    parsed = urlparse(value)
    if not value:
        raise PrototypeError("Configurer NL2SPARQL_WORKER_URL ou worker_url avec l'URL HTTPS complète /generate.", "configuration_error")
    if (parsed.scheme != "https" or not parsed.hostname or parsed.hostname == "api.cloudflare.com"
            or parsed.username or parsed.password or parsed.port not in {None, 443}
            or parsed.path != "/generate" or parsed.query or parsed.fragment):
        raise PrototypeError("URL attendue : https://<votre-worker>/generate, sans identifiant, query ou fragment ; pas l'API Cloudflare directe.", "configuration_error")
    return value


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def post_worker(url, payload, timeout):
    """One POST with a wall-clock deadline, no redirects or automatic retries."""
    received = queue.Queue(maxsize=1)
    def fetch():
        try:
            request = Request(url, data=payload, headers=HTTP_HEADERS, method="POST")
            opener = build_opener(NoRedirect())
            try:
                response = opener.open(request, timeout=timeout)
            except HTTPError as exc:
                response = exc
            with response:
                result = (response.code, dict(response.headers), response.read(MAX_RESPONSE_BYTES + 1))
            received.put((result, None))
        except Exception as exc:
            received.put((None, exc))
    # This thread owns only this request. A stalled transport cannot extend the
    # caller's deadline; on CLI exit no model/service/process is stopped by us.
    threading.Thread(target=fetch, daemon=True).start()
    try:
        result, error = received.get(timeout=timeout)
    except queue.Empty as exc:
        raise PrototypeError("Délai client Worker dépassé ; aucune reprise automatique. L'inférence distante peut continuer.", "generation_error") from exc
    if error is not None:
        raise PrototypeError("Échec de transport Worker : " + str(error), "generation_error") from error
    return result


def generate_cloudflare(config, question, directory):
    info = {"backend": "cloudflare", "model": MODEL, "status": "preflight",
            "user_agent": USER_AGENT,
            "started_at_utc": datetime.now(timezone.utc).isoformat(), "automatic_retry": False}
    write_json(directory / "generation.json", info)
    start = time.monotonic()
    try:
        if not isinstance(question, str) or not question.strip() or len(question) > 5000:
            raise PrototypeError("La question doit contenir entre 1 et 5000 caractères.", "generation_error")
        corese_install(config)
        endpoint = worker_url(config)
        payload = json.dumps({"question": question}, ensure_ascii=False).encode("utf-8")
        if len(payload) > 16384:
            raise PrototypeError("Corps JSON supérieur à 16384 octets.", "generation_error")
        info.update(endpoint=endpoint, status="request_prepared", timeout_seconds=config["generation_timeout_seconds"])
        write_json(directory / "request.json", {"url": endpoint, "headers": HTTP_HEADERS, "body": {"question": question}})
        write_json(directory / "generation.json", info)
        print("Génération via le Worker Cloudflare en cours (sans reprise)…", flush=True)
        status, headers, raw = post_worker(endpoint, payload, config["generation_timeout_seconds"])
        # Preserve received bytes before parsing, including errors and invalid JSON.
        (directory / "worker_response.json").write_bytes(raw)
        info.update(http_status=status, elapsed_seconds=time.monotonic() - start,
                    retry_after=headers.get("Retry-After") or headers.get("retry-after"), status="response_received")
        write_json(directory / "generation.json", info)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise PrototypeError("Réponse Worker trop volumineuse ; octets reçus conservés jusqu'à la borne.", "generation_error")
        try:
            response = json.loads(raw)
        except (ValueError, UnicodeError) as exc:
            raise PrototypeError("Réponse Worker non JSON ; consulter worker_response.json.", "generation_error") from exc
        if not isinstance(response, dict):
            raise PrototypeError("Réponse Worker JSON attendue sous forme d'objet.", "generation_error")
        if isinstance(response.get("generation"), dict):
            write_json(directory / "prompt.json", response["generation"])
        if "raw_response" in response:
            write_json(directory / "llm_response.json", response["raw_response"])
        if status != 200 or response.get("ok") is not True:
            error = response.get("error") or {}
            if not isinstance(error, dict):
                error = {}
            raise PrototypeError(f"Worker HTTP {status} : {error.get('code', 'unknown_error')} — {error.get('message', 'Réponse refusée')}", "generation_error")
        generation = response.get("generation") or {}
        if not isinstance(generation, dict):
            raise PrototypeError("Métadonnées Worker invalides.", "generation_error")
        system = (MODULE / "prompts/system.txt").read_text(encoding="utf-8") + "\n\n" + (MODULE / "prompts/schema.txt").read_text(encoding="utf-8")
        messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
        prompt_hash = hashlib.sha256(system.encode("utf-8")).hexdigest()
        if (response.get("contract_version") != 1 or generation.get("model") != MODEL
                or generation.get("messages") != messages or generation.get("prompt_sha256") != prompt_hash):
            raise PrototypeError("Contrat, modèle ou prompt Worker différent du profil local ; redéployer manuellement cloudflare/worker.js après mise à jour du schéma. Aucune requête exécutée.", "generation_error")
        # Do not trust a successful envelope to override an incomplete raw response.
        raw_model = response.get("raw_response")
        content = final_content(raw_model)
        query = extract_query(content)
        if response.get("sparql") != query:
            raise PrototypeError("Le SPARQL retourné ne correspond pas au contenu final brut du modèle.", "generation_error")
        (directory / "generated.rq").write_text(query + "\n", encoding="utf-8")
        info.update(status="query_extracted", prompt_sha256=prompt_hash,
                    server_generation=generation, usage=raw_model.get("usage"))
        write_json(directory / "generation.json", info)
        return query
    except (PrototypeError, ValueError, TypeError, KeyError) as exc:
        info.update(status="error", error=str(exc), elapsed_seconds=time.monotonic() - start)
        write_json(directory / "generation.json", info)
        write_json(directory / "error.json", {"stage": getattr(exc, "stage", None) or "generation_error", "error": str(exc)})
        raise PrototypeError(str(exc), getattr(exc, "stage", None) or "generation_error") from exc


def final_content(response):
    if not isinstance(response, dict):
        raise PrototypeError("Réponse brute du modèle absente.", "generation_error")
    choices = response.get("choices")
    if isinstance(choices, list) and len(choices) == 1:
        choice = choices[0]
        if not isinstance(choice, dict):
            raise PrototypeError("Choix du modèle invalide.", "generation_error")
        message = choice.get("message") or {}
        if isinstance(message, dict) and choice.get("finish_reason") == "stop" and not message.get("tool_calls") and not message.get("refusal"):
            return message.get("content")
    elif (response.get("status") == "completed" and not response.get("error") and not response.get("incomplete_details")
          and isinstance(response.get("output"), list) and all(isinstance(item, dict) for item in response["output"])):
        messages = [item for item in response["output"] if item.get("type") != "reasoning"]
        if len(messages) == 1 and messages[0].get("type") == "message" and messages[0].get("role") == "assistant" and messages[0].get("status") == "completed":
            parts = messages[0].get("content", [])
            if isinstance(parts, list) and parts and all(isinstance(p, dict) and p.get("type") == "output_text" and isinstance(p.get("text"), str) for p in parts):
                return "".join(p["text"] for p in parts)
    raise PrototypeError("Réponse brute incomplète ou de format inconnu ; aucune extraction du raisonnement.", "generation_error")
