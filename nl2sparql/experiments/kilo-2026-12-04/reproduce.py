"""One real Q2 request from the saved prompt, no credentials, retries or fallback."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description="Reproduce one anonymous Kilo Q2 experiment")
    parser.add_argument("--attempt", choices=("flint", "particle"), default="flint")
    parser.add_argument("--dry-run", action="store_true", help="Prepare the request without network access")
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    case = directory / ("q2" if args.attempt == "flint" else "q2_particle")
    payload = json.loads((case / "prompt.json").read_text(encoding="utf-8"))
    if not payload["model"].endswith(":free"):
        raise SystemExit("Only the saved :free models are allowed")
    endpoint = "https://ai-gateway.kilo.ai/api/v1/chat/completions"
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if args.dry_run:
        print(json.dumps({"endpoint": endpoint, "headers": headers, "payload": payload}, ensure_ascii=False, indent=2))
        return 0
    # Keep replays separate from the original observations; only this experiment's folder is written.
    output = directory.parents[1] / "runs" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_kilo_replay_" + uuid4().hex[:6])
    output.mkdir(parents=True)
    (output / "prompt.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    request = Request(endpoint, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urlopen(request, timeout=240) as response:
            status, received_headers, raw = response.status, response.headers, response.read(2_000_000)
    except HTTPError as exc:
        status, received_headers, raw = exc.code, exc.headers, exc.read(2_000_000)
    except (URLError, TimeoutError) as exc:
        (output / "error.json").write_text(json.dumps({"error": str(exc)}) + "\n", encoding="utf-8")
        print("Network error:", exc)
        return 1
    (output / "llm_response.json").write_bytes(raw)
    print("HTTP", status, "Artifacts:", output)
    data = json.loads(raw)
    if status != 200:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 1
    choice = data["choices"][0]
    print("finish_reason:", choice.get("finish_reason"))
    print(choice.get("message", {}).get("content"))
    # Never extract or execute the optional reasoning field as a final answer.
    return 0 if choice.get("finish_reason") == "stop" and choice.get("message", {}).get("content") else 1


if __name__ == "__main__":
    raise SystemExit(main())
