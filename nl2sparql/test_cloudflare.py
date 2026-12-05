"""Offline Cloudflare client tests and local Corese checks. No real LLM calls."""
import copy
from email.message import Message
import hashlib
import io
import json
from pathlib import Path
from runpy import run_path
import threading
import time
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.request import HTTPSHandler
from urllib.response import addinfourl

from . import __main__ as cli
from .cloudflare import MODEL, NoRedirect, generate_cloudflare, post_worker, worker_url
from .runtime import MODULE, PrototypeError, corese, corese_install, model_info, read_config


def worker_response_fixture():
    question = "Fixture technique sans inférence distante"
    query = "PREFIX schema: <https://schema.org/>\nSELECT ?airportName WHERE { ?airport a schema:Airport ; schema:name ?airportName . }"
    prompts = MODULE / "prompts"
    system = (prompts / "system.txt").read_text(encoding="utf-8") + "\n\n" + (prompts / "schema.txt").read_text(encoding="utf-8")
    raw = {"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": query}}],
           "usage": {"total_tokens": 10}}
    generation = {
        "model": MODEL,
        "parameters": {"max_tokens": 4096, "temperature": 0, "seed": 42, "stream": False,
                       "reasoning": {"effort": "low"}},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": question}],
        "prompt_sha256": hashlib.sha256(system.encode("utf-8")).hexdigest(),
        "reasoning": "low",
        "rate_limit_active": False,
        "started_at_utc": "2026-12-05T00:00:00.000Z",
        "elapsed_ms": 1,
    }
    return {
        "contract_version": 1,
        "ok": True,
        "sparql": query,
        "sparql_validated": False,
        "generation": generation,
        "raw_response": raw,
    }, question


def profile():
    with patch.dict("os.environ", {"NL2SPARQL_WORKER_URL": "https://fixture.invalid/generate"}):
        return read_config(MODULE / "config.cloudflare.json")


class ArtifactTests(unittest.TestCase):
    def new_run(self, label):
        return Path(self.enterContext(TemporaryDirectory(prefix=label + "_")))


class WorkerClientTests(ArtifactTests):
    @classmethod
    def setUpClass(cls):
        cls.fixture, cls.question = worker_response_fixture()

    def invoke(self, response=None, status=200, raw=None):
        directory = self.new_run("mock_cloudflare")
        payload = raw if raw is not None else json.dumps(response or self.fixture).encode()
        with patch("nl2sparql.cloudflare.corese_install"), \
             patch("nl2sparql.cloudflare.post_worker", return_value=(status, {}, payload)) as transport:
            try:
                result = generate_cloudflare(profile(), self.question, directory)
                error = None
            except PrototypeError as exc:
                result, error = None, exc
        return directory, result, error, transport

    def test_worker_response_fixture_is_accepted_without_ollama(self):
        with patch("nl2sparql.runtime.ollama_json") as ollama, patch("nl2sparql.runtime.available_gib", return_value=0):
            directory, query, error, transport = self.invoke()
        self.assertIsNone(error)
        self.assertEqual(query, self.fixture["sparql"])
        self.assertEqual(json.loads(transport.call_args.args[1]), {"question": self.question})
        ollama.assert_not_called()
        self.assertEqual(json.loads((directory / "llm_response.json").read_text())["choices"][0]["finish_reason"], "stop")
        self.assertEqual(json.loads((directory / "prompt.json").read_text(encoding="utf-8"))["messages"], self.fixture["generation"]["messages"])

    def test_refused_http_response_and_raw_bytes_are_preserved(self):
        response = {"ok": False, "error": {"code": "daily_quota_exceeded", "message": "Fixture quota"}}
        directory, query, error, transport = self.invoke(response, 429)
        self.assertIsNone(query)
        self.assertEqual(error.stage, "generation_error")
        self.assertIn("429", str(error))
        self.assertEqual(json.loads((directory / "worker_response.json").read_text()), response)
        transport.assert_called_once()
        self.assertFalse((directory / "generated.rq").exists())

    def test_non_json_and_wrong_json_shape_do_not_crash(self):
        for raw in [b"not json", b"[]", b'{"ok": true, "generation": [1]}']:
            with self.subTest(raw=raw):
                directory, _, error, _ = self.invoke(raw=raw)
                self.assertIsInstance(error, PrototypeError)
                self.assertEqual((directory / "worker_response.json").read_bytes(), raw)
                self.assertFalse((directory / "generated.rq").exists())

    def test_forged_success_cannot_override_truncated_raw_output(self):
        response = copy.deepcopy(self.fixture)
        response["raw_response"]["choices"][0]["finish_reason"] = "length"
        directory, _, error, _ = self.invoke(response)
        self.assertIsNotNone(error)
        self.assertTrue((directory / "llm_response.json").exists())
        self.assertFalse((directory / "generated.rq").exists())

    def test_model_prompt_hash_and_output_drift_are_not_executed(self):
        mutations = [lambda x: x["generation"].update(model="other"),
                     lambda x: x["generation"].update(prompt_sha256="bad"),
                     lambda x: x["generation"]["messages"][0].update(content="different"),
                     lambda x: x.update(sparql="SELECT * WHERE {}")]
        for mutate in mutations:
            response = copy.deepcopy(self.fixture)
            mutate(response)
            directory, _, error, _ = self.invoke(response)
            self.assertIsNotNone(error)
            self.assertFalse((directory / "generated.rq").exists())

    def test_question_and_body_limits_block_before_network(self):
        for question in [" ", "x" * 5001, "😀" * 5000]:
            with patch("nl2sparql.cloudflare.post_worker") as transport, patch("nl2sparql.cloudflare.corese_install"):
                with self.assertRaises(PrototypeError):
                    generate_cloudflare(profile(), question, self.new_run("mock_body_limit"))
            transport.assert_not_called()

    def test_response_byte_cap_is_enforced(self):
        directory, _, error, _ = self.invoke(raw=b"x" * 512001)
        self.assertIn("volumineuse", str(error))
        self.assertEqual((directory / "worker_response.json").stat().st_size, 512001)

    def test_cli_classifies_each_experimental_outcome_without_inference(self):
        def row(code):
            return {"arrivalIcao": {"value": code, "kind": "literal", "datatype": "http://www.w3.org/2001/XMLSchema#string"}}
        reference = {"status": "ok", "row_count": 1, "columns": ["arrivalIcao"], "rows": [row("LFLL")]}
        candidates = [
            ("syntax_error", {"status": "rejected", "failure_stage": "syntax_error"}),
            ("policy_error", {"status": "rejected", "failure_stage": "policy_error"}),
            ("execution_error", {"status": "execution_error", "failure_stage": "execution_error"}),
            ("semantic_error", dict(reference, rows=[row("LFBO")])),
            ("manual_review", dict(reference, columns=["unknown"])),
            ("success", reference),
        ]
        for outcome, candidate in candidates:
            directory = self.new_run("mock_cli_cloudflare")
            with self.subTest(outcome=outcome), patch.object(cli, "read_config", return_value=profile()), \
                 patch.object(cli, "new_run", return_value=directory), patch.object(cli, "model_info"), \
                 patch.object(cli, "generate", return_value="SELECT * WHERE {}"), \
                 patch.object(cli, "corese", return_value={"jobs": [reference, candidate]}), \
                 patch("sys.argv", ["nl2sparql", "evaluate", "--only", "q1"]), patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(cli.main(), 0 if outcome == "success" else 1)
            evaluation = json.loads((directory / "evaluation.json").read_text(encoding="utf-8"))
            self.assertEqual(evaluation[0]["outcome"], outcome)
        directory = self.new_run("mock_cli_generation_error")
        with patch.object(cli, "read_config", return_value=profile()), patch.object(cli, "new_run", return_value=directory), \
             patch.object(cli, "model_info"), patch.object(cli, "generate", side_effect=PrototypeError("Fixture failure", "generation_error")), \
             patch.object(cli, "corese") as engine, patch("sys.argv", ["nl2sparql", "evaluate", "--only", "q1"]), patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(cli.main(), 1)
        engine.assert_not_called()
        self.assertEqual(json.loads((directory / "evaluation.json").read_text())[0]["outcome"], "generation_error")


    def test_cli_distinguishes_reviewed_alignment_without_inference(self):
        cell = {"value": "LFLL", "kind": "literal", "datatype": "http://www.w3.org/2001/XMLSchema#string"}
        reference = {"status": "ok", "row_count": 1, "columns": ["arrivalIcao"], "rows": [{"arrivalIcao": cell}]}
        candidate = {"status": "ok", "row_count": 1, "columns": ["destCode"], "rows": [{"destCode": cell}]}
        case = {"id": "q1", "question": "Fixture with reviewed destination role", "reference": "queries/q1.rq",
                "column_mapping": {"arrivalIcao": "destCode"}}
        directory = self.new_run("mock_cli_reviewed_alignment")
        with patch.object(cli, "read_config", return_value=profile()), patch.object(cli, "new_run", return_value=directory), \
             patch.object(cli, "model_info"), patch.object(cli, "evaluation_cases", return_value=[case]), \
             patch.object(cli, "generate", return_value="SELECT * WHERE {}"), \
             patch.object(cli, "corese", return_value={"jobs": [reference, candidate]}), \
             patch("sys.argv", ["nl2sparql", "evaluate", "--only", "q1"]), patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(cli.main(), 0)
        record = json.loads((directory / "evaluation.json").read_text(encoding="utf-8"))[0]
        self.assertEqual(record["outcome"], "success_after_alignment")


class TransportAndCoreseTests(ArtifactTests):
    def test_prompt_sync_import_does_not_write(self):
        with patch.object(Path, "write_text") as write:
            run_path(str(MODULE / "cloudflare/sync_prompt.py"), run_name="sync_prompt_import")
        write.assert_not_called()

    def test_corese_uses_environment_and_explicit_java(self):
        home = self.new_run("corese_home")
        app = home / "app"
        app.mkdir()
        (app / "corese-core-4.6.5.jar").touch()
        with patch.dict("os.environ", {"CORESE_HOME": str(home), "JAVA_EXECUTABLE": "custom-java"}):
            java, classpath = corese_install({})
            self.assertEqual(java, "custom-java")
            self.assertIn(str(app / "corese-core-4.6.5.jar"), classpath)
            self.assertEqual(corese_install({"java_executable": "explicit-java"})[0], "explicit-java")

    def test_descriptive_user_agent_at_transport_boundary(self):
        # Run the real urllib opener's request preparation, stopping before any
        # DNS/socket/TLS operation. No browser identity or network call is used.
        captured = {}
        payload = b'{"question":"offline transport fixture"}'
        def capture(request):
            captured.update(headers={k.lower(): v for k, v in request.header_items()},
                            method=request.get_method(), body=request.data, url=request.full_url,
                            timeout=request.timeout)
            response = addinfourl(io.BytesIO(b'{}'), Message(), request.full_url, 200)
            response.msg = "OK"
            return response
        with patch.object(HTTPSHandler, "https_open", side_effect=capture) as transport:
            status, _, raw = post_worker("https://fixture.invalid/generate", payload, 3)
        transport.assert_called_once()
        self.assertEqual((status, raw), (200, b'{}'))
        self.assertEqual(captured["headers"]["user-agent"], "airport-weather-kg-nl2sparql/1.0")
        self.assertEqual(captured["headers"]["content-type"], "application/json")
        self.assertEqual(captured["headers"]["accept"], "application/json")
        self.assertNotIn("authorization", captured["headers"])
        self.assertEqual(captured["body"], payload)
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["url"], "https://fixture.invalid/generate")
        self.assertEqual(captured["timeout"], 3)

    def test_https_worker_config_and_no_direct_cloudflare_api(self):
        config = profile()
        for url in ["http://fixture.invalid/generate", "https://api.cloudflare.com/generate", "https://user:pass@fixture.invalid/generate",
                    "https://fixture.invalid/test", "https://fixture.invalid/generate?token=x", "https://fixture.invalid/generate#x"]:
            with self.subTest(url=url), self.assertRaises(PrototypeError):
                worker_url(dict(config, worker_url=url))
        self.assertIsNone(NoRedirect().redirect_request(None, None, 302, "", {}, "https://other.invalid"))
        with patch("nl2sparql.runtime.ollama_json") as ollama:
            self.assertEqual(model_info(config)["status"], "configured_not_contacted")
        ollama.assert_not_called()

    def test_client_wall_clock_deadline_without_any_network(self):
        release = threading.Event()
        def delayed(*args, **kwargs):
            release.wait(5)
            raise TimeoutError("Fixture transport only")
        try:
            with patch("nl2sparql.cloudflare.build_opener") as opener:
                opener.return_value.open.side_effect = delayed
                start = time.monotonic()
                with self.assertRaisesRegex(PrototypeError, "Délai client"):
                    post_worker("https://fixture.invalid/generate", b"{}", 0.02)
                self.assertLess(time.monotonic() - start, 1)
                opener.return_value.open.assert_called_once()
        finally:
            release.set()

    def test_corese_separates_syntax_and_policy_and_still_executes_local_count(self):
        # A technical count, never a generated competency-question answer.
        jobs = [{"name": "syntax", "query": "SELECT WHERE {{{ broken"},
                {"name": "policy", "query": "SELECT * WHERE { SERVICE <http://fixture.invalid/> { ?s ?p ?o } }"},
                {"name": "count", "query": "PREFIX schema: <https://schema.org/> SELECT (COUNT(?a) AS ?count) WHERE { ?a a schema:Airport }"}]
        response = corese(profile(), jobs, self.new_run("cloudflare_local_corese"))
        self.assertEqual(response["jobs"][0]["failure_stage"], "syntax_error")
        self.assertEqual(response["jobs"][1]["failure_stage"], "policy_error")
        self.assertEqual(response["jobs"][2]["status"], "ok")
        self.assertEqual(response["jobs"][2]["rows"][0]["count"]["value"], "4662")
        self.assertEqual(response["triples"], 519269)


if __name__ == "__main__":
    unittest.main()
