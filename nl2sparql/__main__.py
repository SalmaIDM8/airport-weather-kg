import argparse
import json
from pathlib import Path
import sys

from .evaluation import compare
from .runtime import (MODULE, ROOT, PrototypeError, available_gib, corese, corese_install,
                      generate, model_info, new_run, read_config, write_json)


def evaluation_cases(path, only=None):
    cases = json.loads(path.read_text(encoding="utf-8"))
    selected = [case for case in cases if not only or case["id"] == only]
    if not selected:
        raise PrototypeError(f"Aucun cas {only!r} dans {path.name}. Q1 complémentaire : --cases nl2sparql/cases.extra.json --only q1.")
    return selected


def show_result(result, limit):
    print("\nÉtat Corese :", result["status"])
    if result["status"] == "validated":
        return
    if result["status"] != "ok":
        print("Erreur :", result.get("error"))
        return
    print("Nombre total de lignes :", result["row_count"])
    print("Colonnes :", ", ".join(result["columns"]))
    for row in result["rows"][:limit]:
        print(json.dumps({k: None if v is None else v["value"] for k, v in row.items()}, ensure_ascii=False))
    if result["row_count"] > limit:
        print(f"Affichage limité à {limit} lignes ; résultats complets conservés, requête inchangée.")


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description="Prototype NL → LLM (Ollama ou Worker Cloudflare) → SPARQL SELECT → Corese")
    parser.add_argument("--config", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("ask")
    ask.add_argument("question", nargs="?")
    ask.add_argument("--question-file", type=Path)
    check = sub.add_parser("check", help="Validation AST sans LLM, exécution locale facultative")
    check.add_argument("query_file", type=Path)
    check.add_argument("--execute", action="store_true")
    evaluation = sub.add_parser("evaluate")
    evaluation.add_argument("--cases", type=Path, default=MODULE / "cases.json",
                            help="Q2/Q4/Q6 par défaut ; cases.extra.json pour Q1 complémentaire")
    evaluation.add_argument("--paraphrases", action="store_true")
    evaluation.add_argument("--only", choices=["q1", "q2", "q4", "q6"],
                            help="Q1 nécessite --cases nl2sparql/cases.extra.json")
    sub.add_parser("doctor")
    args = parser.parse_args()
    directory = None
    try:
        config = read_config(args.config)
        if args.command == "doctor":
            print("RAM libre (Gio, si Windows) :", available_gib())
            if config["backend"] == "ollama":
                print("Seuil RAM configuré (Gio) :", config["minimum_available_gib"])
            corese_install(config)
            print("Corese 4.6.5 et Java trouvés.")
            print(json.dumps(model_info(config), ensure_ascii=False, indent=2))
            return 0
        directory = new_run(args.command)
        if args.command == "check":
            response = corese(config, [{"name": "query", "query": args.query_file.read_text(encoding="utf-8")}], directory, args.execute)
            show_result(response["jobs"][0], config["display_rows"])
            print("Artefacts :", directory.relative_to(ROOT))
            return 0 if response["jobs"][0]["status"] in {"ok", "validated"} else 1
        if args.command == "ask":
            question = args.question_file.read_text(encoding="utf-8") if args.question_file else args.question
            if not question:
                raise PrototypeError("Fournir une question ou --question-file.")
            print("Question :", question)
            write_json(directory / "question.json", {"question": question})
            query = generate(config, question, directory)
            print("\nRequête réellement générée :\n" + query)
            response = corese(config, [{"name": "generated", "query": query}], directory)
            show_result(response["jobs"][0], config["display_rows"])
            print("Artefacts :", directory.relative_to(ROOT))
            return 0 if response["jobs"][0]["status"] == "ok" else 1
        # References are read ONLY after generation and are never passed to any LLM.
        cases = evaluation_cases(args.cases, args.only)
        results = []
        model_info(config)  # Fail explicitly before attempting a batch without a model.
        for case in cases:
            for variant in (["question", "paraphrase"] if args.paraphrases else ["question"]):
                case_dir = directory / (case["id"] + "_" + variant)
                case_dir.mkdir()
                record = {"id": case["id"], "variant": variant, "question": case[variant]}
                write_json(case_dir / "question.json", record)
                print("\nQuestion :", case[variant], flush=True)
                stage = "generation_error"
                try:
                    query = generate(config, case[variant], case_dir)
                    print("Requête réellement générée :\n" + query, flush=True)
                    stage = "execution_error"
                    jobs = [{"name": "reference", "query": (ROOT / case["reference"]).read_text(encoding="utf-8")},
                            {"name": "generated", "query": query}]
                    response = corese(config, jobs, case_dir)
                    record["comparison"] = compare(case["id"], *response["jobs"], case.get("column_mapping"))
                    comparison = record["comparison"]
                    record["outcome"] = comparison.get("failure_stage") or {
                        "equivalent_on_snapshot": ("success_after_alignment" if comparison.get("comparison_basis") == "reviewed_column_mapping" else "success"),
                        "semantic_mismatch": "semantic_error",
                        "manual_review": "manual_review", "reference_error": "reference_error",
                    }.get(comparison["status"], "execution_error")
                    show_result(response["jobs"][1], config["display_rows"])
                except PrototypeError as exc:
                    record["outcome"] = exc.stage or stage
                    record["comparison"] = {"status": "error", "failure_stage": record["outcome"], "error": str(exc)}
                    write_json(case_dir / "error.json", {"stage": record["outcome"], "error": str(exc)})
                results.append(record)
                write_json(directory / "evaluation.json", results)
                print("Évaluation :", json.dumps(record["comparison"], ensure_ascii=False), flush=True)
        print("Artefacts :", directory.relative_to(ROOT))
        return 0 if results and all(r["comparison"]["status"] == "equivalent_on_snapshot" for r in results) else 1
    except (PrototypeError, OSError, ValueError, KeyError) as exc:
        if directory:
            write_json(directory / "error.json", {"error": str(exc)})
        print("ERREUR :", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
