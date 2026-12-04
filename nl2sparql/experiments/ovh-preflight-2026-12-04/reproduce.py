"""One anonymous diagnostic call; not a replacement backend. Standard library only."""
import argparse
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description="One anonymous OVHcloud SPARQL probe; no retries or API key")
    parser.add_argument("--dry-run", action="store_true", help="Print the request without making a network call")
    args = parser.parse_args()
    saved = json.loads((Path(__file__).parent / "sparql_request.json").read_text(encoding="utf-8"))
    url = "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions"
    payload = saved["request_body"]
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if args.dry_run:
        print(json.dumps({"url": url, "headers": headers, "body": payload}, ensure_ascii=False, indent=2))
        return 0
    request = Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urlopen(request, timeout=120) as response:
            status, received_headers, body = response.status, response.headers, response.read(2_000_000)
    except HTTPError as exc:
        status, received_headers, body = exc.code, exc.headers, exc.read(2_000_000)
    except (URLError, TimeoutError) as exc:
        print("Network error:", exc)
        return 1
    print("HTTP", status)
    for name in ("ratelimit-limit", "ratelimit-remaining", "ratelimit-reset",
                 "x-ratelimit-limit-year", "x-ratelimit-remaining-year", "retry-after"):
        if received_headers.get(name) is not None:
            print(name + ":", received_headers[name])
    data = json.loads(body)
    if status == 200:
        # Never treat the optional reasoning field as the generated answer.
        print(data["choices"][0]["message"].get("content"))
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0 if status == 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
