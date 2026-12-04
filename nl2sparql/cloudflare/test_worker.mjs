// Offline tests only. env.AI.run is always a mock, never Workers AI.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
const source = readFileSync(new URL("worker.js", import.meta.url), "utf8");
const { default: worker } = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
const QUESTION = "Fixture technique sans inférence distante";
const QUERY = "PREFIX schema: <https://schema.org/>\nSELECT ?airportName WHERE { ?airport a schema:Airport ; schema:name ?airportName . }";
const raw = () => ({ choices: [{ finish_reason: "stop", message: { role: "assistant", content: QUERY } }], usage: { total_tokens: 10 } });
function request(body = { question: QUESTION }, headers = {}) {
  return new Request("https://fixture.invalid/generate", { method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: typeof body === "string" || body instanceof Uint8Array ? body : JSON.stringify(body) });
}
function env(result = raw()) {
  return { AI: { async run(model, payload) {
    assert.equal(model, "@cf/openai/gpt-oss-120b");
    assert.equal(payload.max_tokens, 4096);
    assert.equal(payload.temperature, 0);
    assert.equal(payload.seed, 42);
    assert.equal(payload.stream, false);
    assert.deepEqual(payload.reasoning, { effort: "low" });
    assert.ok(!Object.hasOwn(payload, "reasoning_effort"));
    assert.equal(payload.messages[0].role, "system");
    return result;
  } } };
}

if (process.argv.includes("--emit-fixture")) {
  // Used by the Python test to exercise the exact JSON emitted by this Worker.
  const response = await worker.fetch(request(), env());
  process.stdout.write(await response.text());
} else {
  test("fixed model/options, exact project prompt and no permissive CORS", async () => {
    const response = await worker.fetch(request(), env());
    const data = await response.json();
    assert.equal(response.status, 200);
    assert.equal(data.sparql, QUERY);
    assert.equal(data.sparql_validated, false);
    assert.equal(data.generation.rate_limit_active, false);
    const prompts = new URL("../prompts/", import.meta.url);
    const system = readFileSync(new URL("system.txt", prompts), "utf8") + "\n\n" + readFileSync(new URL("schema.txt", prompts), "utf8");
    assert.equal(data.generation.messages[0].content, system);
    assert.equal(data.generation.messages[1].content, QUESTION);
    assert.equal(response.headers.get("Access-Control-Allow-Origin"), null);
    assert.equal(response.headers.get("Cache-Control"), "no-store");
  });
  test("POST only and no /test route", async () => {
    for (const method of ["GET", "PUT", "OPTIONS"]) {
      assert.equal((await worker.fetch(new Request("https://fixture.invalid/generate", { method }), {})).status, 405);
    }
    for (const method of ["GET", "POST"]) {
      assert.equal((await worker.fetch(new Request("https://fixture.invalid/test", { method }), {})).status, 404);
    }
  });
  test("reject client model, prompt, messages and inference overrides before AI", async () => {
    for (const extra of [{ model: "other" }, { messages: [] }, { system: "bad" }, { max_tokens: 99999 }, { temperature: 1 }]) {
      assert.equal((await worker.fetch(request({ question: QUESTION, ...extra }), {})).status, 400);
    }
  });
  test("invalid JSON, UTF-8, type, content encoding and question length", async () => {
    for (const body of ["{", "[]", "null", { question: null }, { question: " " }, { question: "a".repeat(5001) }, new Uint8Array([255])]) {
      assert.equal((await worker.fetch(request(body), {})).status, 400);
    }
    assert.equal((await worker.fetch(request({}, { "Content-Type": "text/plain" }), {})).status, 415);
    assert.equal((await worker.fetch(request({}, { "Content-Encoding": "gzip" }), {})).status, 415);
  });
  test("body byte cap enforced independently of Content-Length", async () => {
    assert.equal((await worker.fetch(request({ question: QUESTION }, { "Content-Length": "16385" }), {})).status, 413);
    assert.equal((await worker.fetch(request(" ".repeat(16385), { "Content-Length": "1" }), {})).status, 413);
    assert.equal((await worker.fetch(request({ question: "😀".repeat(5000) }), {})).status, 413);
    assert.equal((await worker.fetch(request({ question: "a".repeat(5000) }), env())).status, 200);
  });
  test("native limiter denial or failure never calls AI", async () => {
    assert.equal((await worker.fetch(request(), { GENERATION_LIMITER: { limit: async () => ({ success: false }) } })).status, 429);
    assert.equal((await worker.fetch(request(), { GENERATION_LIMITER: { limit: async () => { throw Error("private"); } } })).status, 503);
    const allowed = env();
    allowed.GENERATION_LIMITER = { limit: async ({ key }) => { assert.equal(key, "nl2sparql:unknown"); return { success: true }; } };
    assert.equal((await (await worker.fetch(request(), allowed)).json()).generation.rate_limit_active, true);
  });
  test("missing AI binding is explicit", async () => {
    assert.equal((await (await worker.fetch(request(), {})).json()).error.code, "ai_binding_missing");
  });
  test("Cloudflare error codes mapped without leaking exception messages", async () => {
    for (const [code, status, expected] of [[3036, 429, "daily_quota_exceeded"], [3040, 429, "upstream_rate_limited"], [5035, 503, "model_access_denied"], [3007, 504, "upstream_timeout"], [1234, 502, "upstream_error"]]) {
      const response = await worker.fetch(request(), { AI: { run: async () => { throw Object.assign(Error("PRIVATE_SECRET " + code), { code }); } } });
      const text = await response.text();
      assert.equal(response.status, status);
      assert.equal(JSON.parse(text).error.code, expected);
      assert.ok(!text.includes("PRIVATE_SECRET"));
      if (code === 3036) assert.ok(Number(response.headers.get("Retry-After")) > 0);
    }
  });
  test("incomplete, missing final content, ambiguous and unknown responses are retained and rejected", async () => {
    const incomplete = raw(); incomplete.choices[0].finish_reason = "length";
    const reasoningOnly = raw(); reasoningOnly.choices[0].message = { content: null, reasoning: "not a query" };
    const ambiguous = raw(); ambiguous.choices[0].message.content = "```sparql\n" + QUERY + "\n```\nexplanation";
    for (const response of [incomplete, reasoningOnly, ambiguous, { response: QUERY }]) {
      const result = await worker.fetch(request(), env(response));
      const data = await result.json();
      assert.equal(result.status, 502);
      assert.equal(data.error.code, "unusable_generation");
      assert.deepEqual(data.raw_response, response);
      assert.equal(data.sparql, undefined);
    }
  });
  test("Responses API extraction uses only a completed assistant output_text", async () => {
    const response = { status: "completed", output: [{ type: "reasoning", summary: [] },
      { type: "message", role: "assistant", status: "completed", content: [{ type: "output_text", text: QUERY }] }] };
    assert.equal((await (await worker.fetch(request(), env(response))).json()).sparql, QUERY);
    response.status = "incomplete";
    assert.equal((await worker.fetch(request(), env(response))).status, 502);
  });
  test("exact single fence is stripped, not repaired", async () => {
    const response = raw(); response.choices[0].message.content = "```sparql\n" + QUERY + "\n```";
    assert.equal((await (await worker.fetch(request(), env(response))).json()).sparql, QUERY);
  });
  test("inference deadline is mapped using a simulated accelerated timer", async () => {
    const original = globalThis.setTimeout;
    globalThis.setTimeout = (fn, delay) => original(fn, delay === 60000 ? 5 : delay);
    try {
      const response = await worker.fetch(request(), { AI: { run: () => new Promise(() => {}) } });
      assert.equal(response.status, 504);
      assert.equal((await response.json()).error.code, "inference_deadline_exceeded");
    } finally { globalThis.setTimeout = original; }
  });
}
