"""Synchronize the Worker copy of the active prompt."""
import json
from pathlib import Path
import re


def main():
    directory = Path(__file__).resolve().parent
    prompts = directory.parent / "prompts"
    system = (prompts / "system.txt").read_text(encoding="utf-8") + "\n\n" + (prompts / "schema.txt").read_text(encoding="utf-8")
    worker = directory / "worker.js"
    text = worker.read_text(encoding="utf-8")
    text, count = re.subn(r"// BEGIN PROJECT PROMPT\n.*?// END PROJECT PROMPT", lambda _: "// BEGIN PROJECT PROMPT\nconst SYSTEM = " + json.dumps(system, ensure_ascii=False) + ";\n// END PROJECT PROMPT", text, flags=re.S)
    if count != 1:
        raise SystemExit("Expected exactly one embedded prompt block.")
    worker.write_text(text, encoding="utf-8", newline="\n")
    print("Worker prompt synchronized; no network call.")


if __name__ == "__main__":
    main()
