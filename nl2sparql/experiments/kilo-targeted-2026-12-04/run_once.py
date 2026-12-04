"""One saved anonymous Q2 request, without retry, repair or reference injection.

Run from the repository root. Preparation and Corese validation use no network.
Existing response files are never overwritten by another generation.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import queue
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from nl2sparql.runtime import MODULE, ROOT, corese, extract_query, read_config, write_json
from nl2sparql.evaluation import compare

BASE = Path(__file__).resolve().parent
ENDPOINT = "https://ai-gateway.kilo.ai/api/v1/chat/completions"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "send", "validate"))
    parser.add_argument("--folder", choices=("q2_flint", "q2_alternative"), default="q2_flint")
    parser.add_argument("--deadline-seconds", type=int, default=1800)
    args = parser.parse_args()
    if not 1 <= args.deadline_seconds <= 1800:
        raise SystemExit("Client deadline must be between 1 and 1800 seconds.")
    directory = BASE / args.folder
    directory.mkdir(exist_ok=True)
    if args.action == "prepare":
        if args.folder != "q2_flint" or (directory / "prompt.json").exists():
            raise SystemExit("Prepare only a new Flint attempt; never overwrite saved prompts.")
        old = json.loads((BASE.parent / "kilo-2026-12-04/q2/prompt.json").read_text(encoding="utf-8"))
        system = (MODULE / "prompts/system.txt").read_text(encoding="utf-8") + "\n\n" + (MODULE / "prompts/schema.txt").read_text(encoding="utf-8")
        case = next(c for c in json.loads((MODULE / "cases.json").read_text(encoding="utf-8")) if c["id"] == "q2")
        assert old["messages"] == [{"role": "system", "content": system}, {"role": "user", "content": case["question"]}]
        payload = dict(old, max_tokens=32768, temperature=1.0, top_p=0.95)
        write_json(directory / "prompt.json", payload)
        write_json(directory / "question.json", {"id": "q2", "question": case["question"]})
        print("Prepared identical messages; max_tokens=32768, temperature=1.0, top_p=0.95, seed=42.")
        return
    if args.action == "send":
        if (directory / "generation.json").exists():
            raise SystemExit("Attempt already started; no automatic retry or overwrite allowed.")
        payload = json.loads((directory / "prompt.json").read_text(encoding="utf-8"))
        assert payload["model"].endswith(":free")
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        meta = {"endpoint": ENDPOINT, "requested_model": payload["model"], "authorization_header_sent": False,
                "started_at_utc": datetime.now(timezone.utc).isoformat(), "status": "started",
                "prompt_sha256": hashlib.sha256(payload["messages"][0]["content"].encode()).hexdigest(),
                "timeout_seconds": args.deadline_seconds, "client_deadline_seconds": args.deadline_seconds,
                "automatic_retry": False}
        write_json(directory / "generation.json", meta)
        start = time.monotonic()
        try:
            received = queue.Queue(maxsize=1)
            def fetch():
                try:
                    request = Request(ENDPOINT, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
                    try:
                        with urlopen(request, timeout=args.deadline_seconds) as response:
                            result = (response.status, dict(response.headers), response.read(2_000_001))
                    except HTTPError as exc:
                        result = (exc.code, dict(exc.headers), exc.read(2_000_001))
                    received.put((result, None))
                except Exception as exc:
                    received.put((None, exc))
            # A stalled HTTP read cannot extend the client deadline indefinitely.
            # This daemon owns only this request; exiting touches no system service.
            threading.Thread(target=fetch, daemon=True).start()
            try:
                result, error = received.get(timeout=args.deadline_seconds)
            except queue.Empty:
                raise TimeoutError("Client wall-clock deadline exceeded; no complete response received.")
            if error is not None:
                raise error
            status, received_headers, raw = result
            (directory / "llm_response.json").write_bytes(raw)
            meta.update(http_status=status, response_headers=received_headers, elapsed_seconds=time.monotonic() - start)
            data = json.loads(raw)
            choice = (data.get("choices") or [{}])[0]
            message = choice.get("message", {})
            meta.update(returned_model=data.get("model"), provider=data.get("provider"), usage=data.get("usage"),
                        finish_reason=choice.get("finish_reason"), content_characters=len(message.get("content") or ""),
                        reasoning_characters=len(message.get("reasoning") or ""))
            meta["status"] = "response_received" if status == 200 else "http_error"
            write_json(directory / "generation.json", meta)
            if status != 200 or choice.get("finish_reason") != "stop":
                raise ValueError("HTTP error or incomplete response; no query extracted.")
            query = extract_query(message.get("content"))
            (directory / "generated.rq").write_text(query + "\n", encoding="utf-8")
            meta["status"] = "query_extracted"
        except Exception as exc:
            meta.update(error=type(exc).__name__ + ": " + str(exc), elapsed_seconds=time.monotonic() - start)
            if meta["status"] == "started":
                meta["status"] = "transport_error"
            write_json(directory / "error.json", {"error": meta["error"]})
            write_json(directory / "evaluation.json", {"status": "not_generated", "generated_query_executed": False})
        write_json(directory / "generation.json", meta)
        print(json.dumps({k: v for k, v in meta.items() if k != "response_headers"}, ensure_ascii=False))
        return
    # Read references only after generation; never repair or replace generated text.
    query = (directory / "generated.rq").read_text(encoding="utf-8")
    config = read_config()
    syntax_dir = directory / "syntax"
    validation = corese(config, [{"name": "generated", "query": query}], syntax_dir, execute=False)
    print("Syntax:", json.dumps(validation, ensure_ascii=False))
    if validation["jobs"][0]["status"] != "validated":
        write_json(directory / "evaluation.json", {"status": "not_executable", "syntax": validation})
        return
    case = next(c for c in json.loads((MODULE / "cases.json").read_text(encoding="utf-8")) if c["id"] == "q2")
    result = corese(config, [{"name": "reference", "query": (ROOT / case["reference"]).read_text(encoding="utf-8")},
                             {"name": "generated", "query": query}], directory)
    evaluation = compare("q2", result["jobs"][0], result["jobs"][1], case.get("column_mapping"))
    write_json(directory / "evaluation.json", evaluation)
    print("Evaluation:", json.dumps(evaluation, ensure_ascii=False))


if __name__ == "__main__":
    main()
