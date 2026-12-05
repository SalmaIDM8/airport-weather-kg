"""Package the project sources, data and selected experimental evidence."""
from pathlib import Path
import json
import zipfile

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {".py", ".java", ".rq", ".md", ".json", ".jsonc", ".js", ".mjs", ".csv", ".ttl", ".txt", ".ps1"}
LOCAL_NOTES = {"nl2sparql/FINALISATION.md", "nl2sparql/COMMIT_FILES.txt",
               "nl2sparql/HISTORIQUE.md", "nl2sparql/cloudflare/LOCAL_CHECKS.json"}


def included():
    for name in ("README.md", "requirements.txt", ".gitignore"):
        yield ROOT / name
    for name in ("data", "mappings", "output", "scripts", "validation", "queries", "nl2sparql"):
        for path in sorted((ROOT / name).rglob("*")):
            relative = path.relative_to(ROOT)
            if not path.is_file() or path.is_symlink():
                continue
            if any(part in {"runs", "results", "dist", "__pycache__", ".venv", "venv", "node_modules"} for part in relative.parts):
                continue
            if relative.as_posix() in LOCAL_NOTES | {"validation/report.json"}:
                continue
            if path.suffix in ALLOWED or path.name in {".gitignore", ".gitkeep"}:
                yield path


def main():
    for path in (ROOT / "nl2sparql").glob("config*.json"):
        config = json.loads(path.read_text(encoding="utf-8"))
        if config["corese_home"] or config["java_executable"]:
            raise SystemExit(f"Remove machine-specific paths from {path.name}; use environment variables instead.")
    destination = ROOT / "nl2sparql/dist/airport-weather-kg.zip"
    destination.parent.mkdir(exist_ok=True)
    paths = list(included())
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in paths:
            archive.write(path, "airport-weather-kg/" + path.relative_to(ROOT).as_posix())
    if destination.stat().st_size > 50_000_000:
        raise SystemExit("ZIP exceeds 50 MB; inspect contents before submission")
    print(f"ZIP: nl2sparql/dist/airport-weather-kg.zip; {len(paths)} files; {destination.stat().st_size / 1_000_000:.2f} MB")


if __name__ == "__main__":
    main()
