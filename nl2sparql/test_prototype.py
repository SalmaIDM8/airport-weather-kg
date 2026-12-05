"""Tests for extraction, result comparison and local Corese execution."""
import json
from pathlib import Path
import subprocess
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .evaluation import compare
from .__main__ import evaluation_cases
from .package_zip import included
from .runtime import (ROOT, PrototypeError, corese, extract_query, generate, read_config,
                      memory_requirement, write_json)


class ArtifactTests(unittest.TestCase):
    def new_run(self, label):
        return Path(self.enterContext(TemporaryDirectory(prefix=label + "_")))


class ExtractionTests(ArtifactTests):
    def test_package_contains_runner_and_evidence_without_local_notes(self):
        paths = {path.relative_to(ROOT).as_posix() for path in included()}
        self.assertIn("validation/run-corese.ps1", paths)
        self.assertIn("queries/q3.rq", paths)
        self.assertIn("nl2sparql/experiments/q2-cloudflare-from-q4-2026-12-04/evaluation.json", paths)
        self.assertNotIn("nl2sparql/FINALISATION.md", paths)
        self.assertNotIn("nl2sparql/HISTORIQUE.md", paths)
        self.assertNotIn("nl2sparql/cloudflare/LOCAL_CHECKS.json", paths)
        self.assertFalse(any("runs" in Path(path).parts or "results" in Path(path).parts for path in paths))

    def test_memory_threshold_depends_on_profile_and_weights(self):
        light = read_config()
        heavy = read_config(ROOT / "nl2sparql/config.7b.json")
        self.assertEqual(memory_requirement(light, {"size_bytes": 1_900_000_000}), 3.0)
        self.assertEqual(memory_requirement(heavy, {"size_bytes": 4_683_087_561}), 7.0)
        self.assertGreater(memory_requirement(light, {"size_bytes": 5 * 2**30}), 5)

    def test_low_memory_blocks_before_chat(self):
        directory = self.new_run("mock_low_memory")
        with patch("nl2sparql.runtime.corese_install"), \
             patch("nl2sparql.runtime.model_info", return_value={"size_bytes": 1_900_000_000}), \
             patch("nl2sparql.runtime.available_gib", return_value=2.9), \
             patch("nl2sparql.runtime.ollama_json") as transport:
            with self.assertRaisesRegex(PrototypeError, "seuil préventif 3.0"):
                generate(read_config(), "Fixture question", directory)
        transport.assert_not_called()
        metadata = json.loads((directory / "generation.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["required_available_gib"], 3.0)
        self.assertEqual(metadata["status"], "preflight")

    def test_bad_model_response_keeps_version_metadata(self):
        directory = self.new_run("mock_generation_metadata")
        response = {"done": True, "done_reason": "stop", "message": {"content": "```sparql\nSELECT * WHERE {}\n```\nextra"}}
        info = {"model": "fixture", "digest": "fixture-digest", "ollama_version": "fixture-version"}
        with patch("nl2sparql.runtime.corese_install"), patch("nl2sparql.runtime.model_info", return_value=info), \
             patch("nl2sparql.runtime.available_gib", return_value=8), patch("nl2sparql.runtime.ollama_json", return_value=response):
            with self.assertRaises(PrototypeError):
                generate(read_config(), "Fixture question, not real inference", directory)
        metadata = json.loads((directory / "generation.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["digest"], "fixture-digest")
        self.assertEqual(metadata["status"], "response_received")
        self.assertTrue((directory / "ollama_response.json").is_file())
        self.assertFalse((directory / "generated.rq").exists())

    def test_exact_fence_only(self):
        query = 'SELECT ("SERVICE INSERT" AS ?message) WHERE {}'
        self.assertEqual(extract_query("```sparql\n" + query + "\n```"), query)
        self.assertEqual(extract_query(query), query)
        with self.assertRaises(PrototypeError):
            extract_query("Explanation\n```sparql\n" + query + "\n```")
        with self.assertRaises(PrototypeError):
            extract_query("```sparql\n" + query + "\n```\nmore")

    def test_no_remote_config(self):
        config = read_config()
        directory = self.new_run("unit_config")
        config["ollama_url"] = "https://example.com"
        path = directory / "config.json"
        write_json(path, config)
        with self.assertRaises(PrototypeError):
            read_config(path)

    def test_process_timeout_is_explicit(self):
        with patch("nl2sparql.runtime.subprocess.run", side_effect=subprocess.TimeoutExpired("java", 1)):
            with self.assertRaisesRegex(PrototypeError, "processus Java arrêté"):
                corese(read_config(), [{"name": "x", "query": "SELECT * WHERE {}"}], self.new_run("timeout"))


def result(rows):
    return {"status": "ok", "row_count": len(rows), "columns": list(rows[0]), "rows": rows}


class EvaluationTests(unittest.TestCase):
    def test_official_cases_and_explicit_history(self):
        path = ROOT / "nl2sparql/cases.json"
        self.assertEqual([c["id"] for c in evaluation_cases(path)], ["q1", "q2", "q3"])
        self.assertEqual([c["id"] for c in evaluation_cases(ROOT / "nl2sparql/cases.extra.json")], ["historical_q1"])
        with self.assertRaisesRegex(PrototypeError, "cases.extra.json"):
            evaluation_cases(path, "historical_q1")

    def test_equal_counts_are_insufficient(self):
        ref = result([dict(arrivalIcao="LFLL", arrivalName="Lyon", windSpeedKnots="3")])
        candidate = result([dict(arrivalIcao="LFBO", arrivalName="Toulouse", windSpeedKnots="3")])
        self.assertEqual(compare("q1", ref, candidate)["status"], "semantic_mismatch")

    def test_aliases_and_resource_iris(self):
        ref = result([dict(arrivalIcao="LFLL", arrivalName="Lyon", windSpeedKnots="3.0")])
        candidate = result([dict(destination="http://example.org/aviation/airport/LFLL", destinationName="Lyon", wind="3")])
        self.assertEqual(compare("q1", ref, candidate)["status"], "manual_review")
        reviewed = compare("q1", ref, candidate, {"arrivalIcao": "destination", "arrivalName": "destinationName", "windSpeedKnots": "wind"})
        self.assertEqual(reviewed["status"], "equivalent_on_snapshot")
        self.assertEqual(reviewed["comparison_basis"], "reviewed_column_mapping")

    def test_ambiguous_or_shared_columns_need_review(self):
        ref = result([dict(arrivalIcao="LFLL", arrivalName="Lyon")])
        candidate = result([dict(arrivalIcao="LFLL", destination="LFBO", arrivalName="Lyon")])
        self.assertEqual(compare("q1", ref, candidate)["status"], "manual_review")
        self.assertEqual(compare("q1", ref, candidate, {"arrivalIcao": "arrivalIcao"})["status"], "equivalent_on_snapshot")
        shared = compare("q1", ref, candidate, {"arrivalIcao": "arrivalIcao", "arrivalName": "arrivalIcao"})
        self.assertTrue(shared["shared_output_columns"])
        self.assertEqual(shared["status"], "manual_review")

    def test_recorded_official_experiments_keep_their_verdicts(self):
        experiments = ROOT / "nl2sparql/experiments"
        cases = [("q2", "q1-cloudflare-from-q2-2026-12-04"),
                 ("q4", "q2-cloudflare-from-q4-2026-12-04"),
                 ("q6", "q3-cloudflare-from-q6-2026-12-04")]
        current_ids = {"q2": "q1", "q4": "q2", "q6": "q3"}
        for name, folder in cases:
            with self.subTest(case=name):
                path = experiments / folder
                jobs = json.loads((path / (name + "_question/corese_result.json")).read_text(encoding="utf-8"))["jobs"]
                if name == "q4":
                    compared = compare(current_ids[name], *jobs)
                    self.assertEqual(compared["status"], "semantic_mismatch")
                    self.assertEqual(compared["generated_rows"], 16793)
                    self.assertEqual(compared["business_duplicates"], 7431)
                else:
                    review = json.loads((path / "manual_review.json").read_text(encoding="utf-8"))
                    mapping = review["comparison"]["column_mapping"]
                    self.assertIsNotNone(mapping)
                    compared = compare(current_ids[name], *jobs, mapping)
                    self.assertEqual(compared["status"], "equivalent_on_snapshot")
                    self.assertEqual(compared["comparison_basis"], "reviewed_column_mapping")

    def test_duplicates(self):
        ref = result([dict(arrivalIcao="LFLL", arrivalName="Lyon")])
        candidate = result(ref["rows"] * 2)
        self.assertEqual(compare("q1", ref, candidate)["business_duplicates"], 1)

    def test_visibility_bound_not_exact(self):
        ref = result([dict(departureIcao="LFPG", arrivalIcao="LFLL", visibilityRaw="6+")])
        wrong = result([dict(departureIcao="LFPG", arrivalIcao="LFLL", visibilityRaw="6")])
        self.assertEqual(compare("q3", ref, wrong)["status"], "semantic_mismatch")

    def test_ranking_and_ties(self):
        rows = [dict(departureIcao="LFPG", arrivalIcao="LFLL", score="2", distanceKm="400"),
                dict(departureIcao="LFPG", arrivalIcao="LFBO", score="1", distanceKm="600")]
        ref = result(rows)
        self.assertEqual(compare("q2", ref, result(rows[::-1]))["status"], "semantic_mismatch")

    def test_ranked_links_keep_both_departures_for_one_arrival(self):
        rows = [dict(departureIcao="LFPG", arrivalIcao="LFLL", score="2", distanceKm="400"),
                dict(departureIcao="LFBO", arrivalIcao="LFLL", score="1", distanceKm="300")]
        ref = result(rows)
        self.assertEqual(compare("q2", ref, result(rows))["status"], "equivalent_on_snapshot")
        self.assertEqual(compare("q2", ref, result(rows + rows[:1]))["status"], "semantic_mismatch")

    def test_missing_optional_weather_is_preserved(self):
        ref = result([dict(arrivalIcao="DBBB", arrivalCategory=None)])
        wrong = result([dict(arrivalIcao="DBBB", arrivalCategory="VFR")])
        self.assertEqual(compare("q1", ref, wrong)["status"], "semantic_mismatch")


class CoreseTests(ArtifactTests):
    def test_ast_policy(self):
        allowed = {name: (ROOT / "queries" / (name + ".rq")).read_text(encoding="utf-8") for name in ("q1", "q2", "q3")}
        allowed["literal_keywords"] = 'SELECT ("INSERT DELETE LOAD CLEAR DROP CREATE SERVICE" AS ?text) WHERE {}'
        denied = {
            "insert": "INSERT DATA { <urn:a> <urn:b> <urn:c> }",
            "delete": "DELETE WHERE { ?s ?p ?o }",
            "load": "LOAD <http://127.0.0.1:1/data>",
            "clear": "CLEAR ALL", "drop": "DROP ALL", "create": "CREATE GRAPH <urn:g>",
            "service": "SELECT * WHERE { SERVICE <http://127.0.0.1:1/> { ?s ?p ?o } }",
            "nested_service": "SELECT * WHERE { { SELECT * WHERE { SERVICE <http://127.0.0.1:1/> { ?s ?p ?o } } } }",
            "optional_service": "SELECT * WHERE { ?s ?p ?o OPTIONAL { SERVICE <http://127.0.0.1:1/> { ?a ?b ?c } } }",
            "from": "SELECT * FROM <http://127.0.0.1:1/data> WHERE { ?s ?p ?o }",
            "graph": "SELECT * WHERE { GRAPH <urn:g> { ?s ?p ?o } }",
            "custom_select": 'SELECT (<http://ns.inria.fr/sparql-extension/read>("file:///bad") AS ?x) WHERE {}',
            "custom_bind": 'SELECT ?x WHERE { BIND(<http://ns.inria.fr/sparql-extension/read>("file:///bad") AS ?x) }',
            "custom_order": 'SELECT ?s WHERE { ?s ?p ?o } ORDER BY <http://ns.inria.fr/sparql-extension/read>("file:///bad")',
            "spoof_xsd": 'PREFIX xsd: <http://ns.inria.fr/sparql-extension/> SELECT (xsd:read("file:///bad") AS ?x) WHERE {}',
            "metadata": '@import <http://127.0.0.1:1/bad> SELECT * WHERE { ?s ?p ?o }',
            "path": 'SELECT * WHERE { ?s <https://schema.org/arrivalAirport>+ ?o }',
            "exists_service": 'SELECT * WHERE { ?s ?p ?o FILTER EXISTS { SERVICE <http://127.0.0.1:1/> { ?a ?b ?c } } }',
            "invalid": "SELECT WHERE {{{ broken",
        }
        jobs = [{"name": name, "query": query} for name, query in {**allowed, **denied}.items()]
        response = corese(read_config(), jobs, self.new_run("policy_tests"), execute=False)
        for job in response["jobs"]:
            with self.subTest(job=job["name"]):
                self.assertEqual(job["status"], "validated" if job["name"] in allowed else "rejected", job)

    def test_existing_references_and_row_cap(self):
        jobs = [{"name": name, "query": (ROOT / "queries" / (name + ".rq")).read_text(encoding="utf-8")}
                for name in ("q1", "q2", "q3")]
        response = corese(read_config(), jobs, self.new_run("reference_bridge"))
        self.assertEqual(response["triples"], 519269)
        for job, expected in zip(response["jobs"], (236, 9362, 8703)):
            with self.subTest(job=job["name"]):
                self.assertEqual(job["status"], "ok", job.get("error"))
                self.assertEqual(job["row_count"], expected)
        # Test cap independently on the already existing dataset, with a cheap bounded query.
        config = read_config()
        config["max_rows"] = 1
        capped = corese(config, [{"name": "cap", "query": "SELECT ?x WHERE { VALUES ?x { 1 2 } }"}], self.new_run("row_cap"))
        self.assertEqual(capped["jobs"][0]["status"], "execution_error")
        self.assertIn("max_rows", capped["jobs"][0]["error"])


if __name__ == "__main__":
    unittest.main()
