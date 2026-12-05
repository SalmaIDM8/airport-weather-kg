"""LLM transport, configuration and local Corese execution."""
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import build_opener, ProxyHandler, Request
from uuid import uuid4

MODULE = Path(__file__).resolve().parent
ROOT = MODULE.parent


class PrototypeError(RuntimeError):
    def __init__(self, message, stage=None):
        super().__init__(message)
        self.stage = stage


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_config(path=None):
    config = json.loads(Path(path or MODULE / "config.json").read_text(encoding="utf-8"))
    config.setdefault("backend", "ollama")
    if config["backend"] == "ollama":
        parsed = urlparse(config["ollama_url"])
        if (parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
                or parsed.username or parsed.password or parsed.path not in {"", "/"} or parsed.query or parsed.fragment):
            raise PrototypeError("L'adresse Ollama doit être une URL HTTP de boucle locale, sans identifiant.")
    elif config["backend"] == "cloudflare":
        from .cloudflare import worker_url
        config["worker_url"] = os.environ.get("NL2SPARQL_WORKER_URL", config.get("worker_url", ""))
        if config["worker_url"]:
            worker_url(config)
        if not 1 <= config["generation_timeout_seconds"] <= 120:
            raise PrototypeError("Délai client Cloudflare attendu entre 1 et 120 secondes.")
    else:
        raise PrototypeError("Backend inconnu ; choisir ollama ou cloudflare.")
    if not 1 <= config["max_rows"] <= 20000 or not 1 <= config["corese_timeout_seconds"] <= 300:
        raise PrototypeError("Limites invalides : max_rows <= 20000, Corese <= 300 secondes.")
    if not re.fullmatch(r"(?:512|768|1024|1536|2048)m", config["java_heap"]):
        raise PrototypeError("java_heap doit être compris entre 512m et 2048m parmi les valeurs documentées.")
    if config["backend"] == "ollama":
        minimum = config.get("minimum_available_gib", 7.0)
        if isinstance(minimum, bool) or not isinstance(minimum, (int, float)) or not 1 <= minimum <= 64:
            raise PrototypeError("minimum_available_gib doit être un nombre entre 1 et 64 ; adapter au modèle et au contexte.")
        config["minimum_available_gib"] = minimum
    return config


def available_gib():
    if os.name != "nt":
        return None
    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in ("total", "available", "page", "freepage", "virtual", "freevirtual", "extended")]
    memory = Memory()
    memory.length = ctypes.sizeof(memory)
    return memory.available / 2**30 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)) else None


def corese_install(config):
    configured = config.get("corese_home") or os.environ.get("CORESE_HOME")
    home = Path(configured).expanduser().resolve() if configured else Path(os.environ.get("ProgramFiles", "/opt")) / "Corese GUI"
    app = home / "app"
    if not (app / "corese-core-4.6.5.jar").is_file():
        raise PrototypeError("Corese 4.6.5 introuvable. Définir CORESE_HOME vers Corese GUI (dossier contenant app/). Aucun téléchargement automatique.")
    bundled = home / "runtime/bin" / ("java.exe" if os.name == "nt" else "java")
    java = config.get("java_executable") or os.environ.get("JAVA_EXECUTABLE") or (str(bundled) if bundled.is_file() else shutil.which("java"))
    if not java:
        raise PrototypeError("Java/JDK absent. Utiliser le runtime compilateur fourni par Corese GUI ou un JDK 17+.")
    classpath = os.pathsep.join(str(p) for p in sorted(app.glob("*.jar")) if not p.name.startswith("corese-gui-"))
    return java, classpath


def corese(config, jobs, directory, execute=True):
    directory.mkdir(parents=True, exist_ok=True)
    request_path, result_path = directory / "corese_request.json", directory / "corese_result.json"
    write_json(request_path, {"jobs": jobs, "execute": execute, "max_rows": config["max_rows"]})
    java, classpath = corese_install(config)
    command = [java, "-Xmx" + config["java_heap"], "-Dfile.encoding=UTF-8", "-Djava.awt.headless=true",
               "--class-path", classpath, str(MODULE / "CoreseBridge.java"), str(ROOT), str(request_path), str(result_path)]
    try:
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=config["corese_timeout_seconds"])
    except subprocess.TimeoutExpired as exc:
        raise PrototypeError("Délai Corese dépassé : processus Java arrêté, aucun résultat tronqué accepté.") from exc
    (directory / "corese.log").write_bytes(completed.stdout + completed.stderr)
    if completed.returncode or not result_path.exists():
        raise PrototypeError("Échec du processus Corese ; consulter corese.log (mémoire, compilateur ou installation).")
    return json.loads(result_path.read_text(encoding="utf-8"))


def ollama_json(config, path, body=None, timeout=5):
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = Request(config["ollama_url"].rstrip("/") + path, data=data, headers={"Content-Type": "application/json"})
    try:
        # Do not send local prompts through a machine-wide HTTP proxy.
        with build_opener(ProxyHandler({})).open(request, timeout=timeout) as response:
            content = response.read(2_000_001)
            if len(content) > 2_000_000:
                raise PrototypeError("Réponse Ollama trop volumineuse.")
            return json.loads(content)
    except HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", errors="replace")
        raise PrototypeError(f"Ollama HTTP {exc.code} sur {path}: {detail}") from exc
    except (URLError, TimeoutError, ValueError) as exc:
        raise PrototypeError(f"Ollama indisponible ou réponse invalide sur {path}: {exc}. Démarrer ollama serve ; aucun modèle n'est téléchargé par le prototype.") from exc


def model_info(config):
    if config.get("backend") == "cloudflare":
        from .cloudflare import MODEL, worker_url
        return {"backend": "cloudflare", "model": MODEL, "worker_url": worker_url(config),
                "status": "configured_not_contacted", "note": "Aucun appel distant effectué par doctor."}
    version = ollama_json(config, "/api/version")
    models = ollama_json(config, "/api/tags").get("models", [])
    model = next((m for m in models if config["model"] in {m.get("name"), m.get("model")}), None)
    if model is None:
        raise PrototypeError(f"Modèle absent : {config['model']}. Installer le modèle avec : ollama pull {config['model']}")
    if not model.get("digest", "").startswith(config["model_digest_prefix"]):
        raise PrototypeError("Digest du modèle différent du préfixe configuré. Vérifier la version avant de modifier explicitement la configuration.")
    return {"ollama_version": version.get("version"), "model": config["model"], "digest": model["digest"], "size_bytes": model.get("size")}


def extract_query(content):
    if not isinstance(content, str) or not content.strip():
        raise PrototypeError("Le LLM n'a fourni aucune requête.")
    text = content.strip()
    if text.startswith("```"):
        match = re.fullmatch(r"```(?:sparql)?[ \t]*\r?\n(.*?)\r?\n```", text, re.S | re.I)
        if not match:
            raise PrototypeError("Réponse ambiguë : attendre une seule requête, sans texte autour du bloc.")
        text = match[1].strip()
    if "```" in text or len(text) > 32000:
        raise PrototypeError("Réponse multiple ou trop longue ; aucune correction automatique.")
    return text


def new_run(label="ask"):
    directory = MODULE / "runs" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + label + "_" + uuid4().hex[:6])
    directory.mkdir(parents=True)
    return directory


def memory_requirement(config, info):
    # Disk size is only a lower-bound proxy for CPU resident weights, not a RAM measurement.
    # Keep at least 0.5 GiB beyond weights even if a custom profile sets a lower threshold.
    weight_gib = (info.get("size_bytes") or 0) / 2**30
    return max(config["minimum_available_gib"], weight_gib + 0.5)


def generate(config, question, directory):
    if config.get("backend") == "cloudflare":
        from .cloudflare import generate_cloudflare
        return generate_cloudflare(config, question, directory)
    if not question.strip() or len(question) > 5000:
        raise PrototypeError("La question doit contenir entre 1 et 5000 caractères.")
    corese_install(config)  # Fail before spending inference time when Corese is absent.
    info = model_info(config)
    free = available_gib()
    required = memory_requirement(config, info)
    info.update({"options": config["options"], "status": "preflight",
                 "available_gib_before": free, "required_available_gib": required})
    write_json(directory / "generation.json", info)
    if free is not None and free < required:
        raise PrototypeError(f"RAM disponible insuffisante pour {config['model']} : {free:.1f} Gio ; seuil préventif {required:.1f} Gio. Libérer de la mémoire avant de réessayer.")
    system = (MODULE / "prompts/system.txt").read_text(encoding="utf-8") + "\n\n" + (MODULE / "prompts/schema.txt").read_text(encoding="utf-8")
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    payload = {"model": config["model"], "messages": messages, "stream": False, "options": config["options"], "keep_alive": 0}
    write_json(directory / "prompt.json", payload)
    info.update({"prompt_sha256": hashlib.sha256(system.encode()).hexdigest(), "status": "request_prepared"})
    write_json(directory / "generation.json", info)
    print("Génération locale en cours avec " + config["model"] + "…", flush=True)
    response = ollama_json(config, "/api/chat", payload, config["generation_timeout_seconds"])
    write_json(directory / "ollama_response.json", response)
    info.update({"status": "response_received", "done_reason": response.get("done_reason"),
                 "total_duration_ns": response.get("total_duration"),
                 "prompt_eval_count": response.get("prompt_eval_count"), "eval_count": response.get("eval_count")})
    write_json(directory / "generation.json", info)
    if response.get("done") is not True or response.get("done_reason") == "length":
        raise PrototypeError("Génération incomplète ou arrêtée par la limite de tokens ; réponse conservée, non exécutée.")
    # keep_alive=0 requests unloading; verify it before allocating the Corese heap.
    deadline = time.monotonic() + 30
    while any(m.get("name") == config["model"] for m in ollama_json(config, "/api/ps").get("models", [])):
        if time.monotonic() > deadline:
            raise PrototypeError("Le modèle reste chargé après keep_alive=0 ; arrêter ce modèle avant de charger Corese.")
        time.sleep(0.5)
    query = extract_query(response.get("message", {}).get("content"))
    (directory / "generated.rq").write_text(query + "\n", encoding="utf-8")
    info["status"] = "query_extracted"
    write_json(directory / "generation.json", info)
    return query
