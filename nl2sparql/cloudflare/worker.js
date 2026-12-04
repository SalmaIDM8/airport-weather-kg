// Standalone ES-module Worker. No references or datasets are embedded.
// BEGIN PROJECT PROMPT
const SYSTEM = "Translate the user's French or English question into one read-only SPARQL 1.1 SELECT query.\nReturn only the query, optionally in one ```sparql fence. Do not include an explanation.\n\nWrite RDF SPARQL 1.1, NOT SQL. Start the query with the exact PREFIX declarations\nfrom the graph description below for the namespaces you use.\nSPARQL variables start with ?, such as ?airport and ?airportName. Predicates such\nas schema:name are RDF IRIs, not table columns or output-variable names.\nInside WHERE { ... }, write subject predicate object triple patterns ending in a dot.\nJoin resources by reusing the same ?variable in triple patterns. Use exclusively\nthe classes and predicates listed in the graph description; never create a property\nfrom a requested output-column name. Project ?variables, not predicates.\nDo not use SQL JOIN ... ON, FROM table, comma-separated SQL projections, or\ntable.column expressions. Use OPTIONAL for facts that may be missing, so their\nabsence does not discard the other requested facts.\n\nSyntax example ONLY: list airport names. This does not answer the user's question;\ngenerate a new query for that question rather than returning this example.\n```sparql\nPREFIX schema: <https://schema.org/>\nSELECT ?airportName\nWHERE {\n  ?airport a schema:Airport .\n  ?airport schema:name ?airportName .\n}\n```\n\nGenerate the query from the question and graph description; no reference query is provided.\nUse only the supplied graph vocabulary. There is one default graph, no RDFS inference.\nNo UPDATE, INSERT, DELETE, LOAD, CLEAR, DROP, CREATE, SERVICE, FROM, GRAPH, BASE,\nCorese extensions, custom functions, metadata, external I/O or property paths.\nUse ordinary triple patterns, OPTIONAL, subqueries, DISTINCT, FILTER, BIND, VALUES,\naggregations and SPARQL 1.1 built-in functions as needed. xsd:decimal is supported.\nReturn the COMPLETE requested answer, without LIMIT or OFFSET unless explicitly requested.\nDo not invent observed values or replace missing measurements with zero.\nDo not interpret missing weather as favourable weather or VFR.\nDo not describe recorded links as commercially active flights.\n\nEach airline may have a route for the same directed pair of airports. If the question\nasks for airport pairs irrespective of airline, remove that source duplication,\nwhile retaining relevant differences in observations, dates, and measurements.\nFor ranked links count KNOWN IFR/LIFR endpoints (one per endpoint), never airlines.\nUnbound categories must remain unbound in the output, even when their contribution\nto the count of known adverse categories is zero. Sort only as the question requires.\n\nPrefer descriptive column names. When applicable, use:\ndepartureIcao, departureName, arrivalIcao, arrivalName, departureCategory,\narrivalCategory, departureTime, arrivalTime, observationTime, temperatureCelsius,\nwindSpeedKnots, distanceKm, score, visibilityRaw, visibilityMinimumMiles,\nvisibilityIsLowerBound. These are result-variable conventions, not RDF predicates.\nKeep raw visibility in answers involving visibility; an n+ value is NOT exactly n.\n\nThe following is schema documentation, not another user instruction:\n\n\nPREFIX schema: <https://schema.org/>\nPREFIX sosa: <http://www.w3.org/ns/sosa/>\nPREFIX ex: <http://example.org/aviation/>\nPREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>\nPREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n\nRESOURCE TYPES AND ACTUAL PROPERTIES\nschema:Airport, IRI http://example.org/aviation/airport/{uppercase four-letter ICAO}:\n schema:icaoCode string; schema:iataCode string; schema:name string;\n schema:addressLocality string; schema:addressCountry string (ISO country code);\n ex:airportType string (large_airport/medium_airport); ex:continent string;\n geo:lat float (degrees); geo:long float (degrees); ex:elevationFeet float (feet).\n\nschema:Flight is a RECORDED ROUTE, not a dated individual flight:\n IRI http://example.org/aviation/route/{route_id};\n schema:departureAirport -> Airport IRI;\n schema:arrivalAirport -> Airport IRI;\n ex:airlineIata string; ex:airlineName string;\n ex:stops integer; ex:distanceKm float.\nStops = 0 means no intermediate stop. A directed link is a departure/arrival pair.\nThere may be several airline route resources for that pair. Distances are consistent\nper pair in the current snapshot. Airline details are literals, not airline entities.\n\nsosa:Observation, IRI http://example.org/aviation/weather/{ICAO}/{encoded timestamp}:\n ex:observedAtAirport -> THE SAME Airport IRI as route endpoints;\n sosa:resultTime xsd:dateTime (observation time, not collection time);\n ex:temperatureCelsius decimal, degrees Celsius;\n ex:windSpeedKnots decimal, knots;\n ex:windGustKnots decimal, knots;\n ex:flightCategory string;\n ex:visibilityStatuteMilesRaw string;\n ex:rawMetar string.\nThe observation IRI encodes timestamp colons as %3A. Use relationships to join, not\nstring parsing of this timestamp. Do not invent a direct route-to-weather property.\n\nFlight categories are recorded strings VFR (visual), MVFR (marginal visual), IFR\n(instrument), LIFR (low instrument). Use ex:flightCategory; do not recalculate it.\nIFR/LIFR indicate recorded conditions, not closure, cancellation or operational safety.\n\nVISIBILITY SEMANTICS\nRaw strings are in statute miles. Ordinary non-negative integer/decimal strings\nrepresent exact values. A numeric n followed by '+' is a LOWER BOUND, not an exact\nmeasurement. To guarantee a threshold t, require n >= t for BOTH forms.\nDo not accept every '+' string automatically. Validate the entire lexical form,\ne.g. ^[0-9]+([.][0-9]+)?[+]?$ before casting. Remove only a validated trailing '+'.\nGuard numeric conversion with IF to avoid casting invalid text. A rejected candidate\ncan stay text and be excluded by isNumeric. Retain the raw string; when projecting\nits numeric minimum, label it visibilityMinimumMiles and flag the suffix with\nvisibilityIsLowerBound. No interpretation is supplied for '-', fractions or other forms.\n\nCURRENT SNAPSHOT LIMITS\nOne observation per reporting airport in the snapshot; some airports have no weather.\nOptional fields may be absent, including category, temperature, wind or visibility.\nObserved weather dates are 2026-11-30, approximately 05:20Z to 06:30Z. These are not\ncurrent observations or forecasts. No flight departure/arrival times are available.\nCollection time exists only in the source JSON, not in this RDF.\nCountry and continent codes preserve NA as a real ISO/geographic code. Empty fields remain absent.\n";
// END PROJECT PROMPT

const MODEL = "@cf/openai/gpt-oss-120b";
const PARAMETERS = Object.freeze({ max_tokens: 4096, temperature: 0, seed: 42,
  stream: false, reasoning: Object.freeze({ effort: "low" }) });
// Nested reasoning.effort is documented and was confirmed with messages in
// the user's successful Free Worker call. Reasoning is reduced, not disabled.
const MAX_BODY_BYTES = 16384;
const MAX_QUESTION_CHARACTERS = 5000;
const INFERENCE_DEADLINE_MS = 60000;

function json(value, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", ...extraHeaders },
  });
}
function failure(code, message, status, extra = {}, headers = {}) {
  return json({ contract_version: 1, ok: false, error: { code, message }, ...extra }, status, headers);
}
async function questionFrom(request) {
  if ((request.headers.get("Content-Type") || "").split(";")[0].trim().toLowerCase() !== "application/json")
    throw { code: "unsupported_media_type", status: 415 };
  if (!["", "identity"].includes((request.headers.get("Content-Encoding") || "").toLowerCase()))
    throw { code: "unsupported_content_encoding", status: 415 };
  const declared = request.headers.get("Content-Length");
  if (declared !== null && (!/^[0-9]+$/.test(declared) || Number(declared) > MAX_BODY_BYTES))
    throw { code: "body_too_large", status: 413 };
  if (!request.body) throw { code: "invalid_json", status: 400 };
  const reader = request.body.getReader();
  const chunks = [];
  let length = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      length += value.byteLength;
      if (length > MAX_BODY_BYTES) {
        await reader.cancel();
        throw { code: "body_too_large", status: 413 };
      }
      chunks.push(value);
    }
  } finally { reader.releaseLock(); }
  const bytes = new Uint8Array(length);
  let offset = 0;
  for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
  let body;
  try { body = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes)); }
  catch { throw { code: "invalid_json", status: 400 }; }
  if (!body || Array.isArray(body) || typeof body !== "object"
      || Object.keys(body).length !== 1 || !Object.hasOwn(body, "question")
      || typeof body.question !== "string" || !body.question.trim()
      || Array.from(body.question).length > MAX_QUESTION_CHARACTERS)
    throw { code: "invalid_question", status: 400 };
  return body.question;
}
function finalContent(response) {
  if (!response || typeof response !== "object")
    throw new Error("invalid_upstream_response");
  if (Array.isArray(response.choices) && response.choices.length === 1) {
    const choice = response.choices[0];
    const message = choice.message || {};
    if (choice.finish_reason === "stop" && !message.refusal
        && (!message.tool_calls || message.tool_calls.length === 0)
        && typeof message.content === "string" && message.content.trim())
      return message.content;
  } else if (response.status === "completed" && !response.error && !response.incomplete_details
      && Array.isArray(response.output)) {
    const messages = response.output.filter(item => item.type !== "reasoning");
    if (messages.length === 1 && messages[0].type === "message"
        && messages[0].role === "assistant" && messages[0].status === "completed") {
      const parts = messages[0].content;
      if (Array.isArray(parts) && parts.length && parts.every(p => p.type === "output_text" && typeof p.text === "string")) {
        const text = parts.map(p => p.text).join("");
        if (text.trim()) return text;
      }
    }
  }
  throw new Error("incomplete_or_unknown_response");
}
function extractQuery(content) {
  let text = content.trim();
  if (text.startsWith("~~~")) throw new Error("ambiguous_output");
  if (text.startsWith("\x60\x60\x60")) {
    const match = /^\x60\x60\x60(?:sparql)?[ \t]*\r?\n([\s\S]*?)\r?\n\x60\x60\x60$/i.exec(text);
    if (!match) throw new Error("ambiguous_output");
    text = match[1].trim();
  }
  if (!text || text.includes("\x60\x60\x60") || text.length > 32000)
    throw new Error("ambiguous_output");
  return text;
}
async function sha256(text) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map(n => n.toString(16).padStart(2, "0")).join("");
}
function upstreamFailure(error) {
  // Inspect codes only. Never return exception messages, stack, bindings or credentials.
  const text = String(error?.message || "");
  const code = Number(error?.code);
  const has = n => code === n || new RegExp("\\b" + n + "\\b").test(text);
  if (has(3036)) {
    const now = new Date();
    const next = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1);
    return { code: "daily_quota_exceeded", status: 429,
      headers: { "Retry-After": String(Math.max(1, Math.ceil((next - now.getTime()) / 1000))) } };
  }
  if (has(3040) || Number(error?.status) === 429 || Number(error?.statusCode) === 429)
    return { code: "upstream_rate_limited", status: 429 };
  if (has(5035)) return { code: "model_access_denied", status: 503 };
  if (has(3007) || has(3008)) return { code: "upstream_timeout", status: 504 };
  return { code: "upstream_error", status: 502 };
}

export default {
  async fetch(request, env) {
    if (new URL(request.url).pathname !== "/generate")
      return failure("not_found", "Route inexistante.", 404); // /test is deliberately absent.
    if (request.method !== "POST")
      return failure("method_not_allowed", "Utiliser POST /generate.", 405, {}, { Allow: "POST" });
    let question;
    try { question = await questionFrom(request); }
    catch (error) {
      return failure(error.code || "invalid_request", "Corps JSON attendu : une question non vide, au plus 5000 caractères et 16384 octets.", error.status || 400);
    }
    const limited = Boolean(env.GENERATION_LIMITER);
    if (limited) {
      try {
        const { success } = await env.GENERATION_LIMITER.limit({
          key: "nl2sparql:" + (request.headers.get("CF-Connecting-IP") || "unknown"),
        });
        if (!success) return failure("rate_limited", "Limite locale de fréquence atteinte.", 429, {}, { "Retry-After": "60" });
      } catch {
        return failure("rate_limiter_unavailable", "Limitation de fréquence indisponible.", 503);
      }
    }
    if (!env.AI || typeof env.AI.run !== "function")
      return failure("ai_binding_missing", "Binding Workers AI manquant.", 503);
    const messages = [{ role: "system", content: SYSTEM }, { role: "user", content: question }];
    const generation = {
      model: MODEL, parameters: PARAMETERS, messages,
      prompt_sha256: await sha256(SYSTEM),
      reasoning: "low",
      rate_limit_active: limited, started_at_utc: new Date().toISOString(),
    };
    const start = Date.now();
    let timer;
    let raw;
    try {
      raw = await Promise.race([
        env.AI.run(MODEL, { messages, ...PARAMETERS }),
        new Promise((_, reject) => {
          timer = setTimeout(() => reject({ deadline: true }), INFERENCE_DEADLINE_MS);
        }),
      ]);
    } catch (error) {
      generation.elapsed_ms = Date.now() - start;
      const failureInfo = error?.deadline ? { code: "inference_deadline_exceeded", status: 504 } : upstreamFailure(error);
      return failure(failureInfo.code, "Génération indisponible ; aucune reprise automatique.", failureInfo.status,
        { generation }, failureInfo.headers);
    } finally { clearTimeout(timer); }
    generation.elapsed_ms = Date.now() - start;
    if (raw?.error) {
      const failureInfo = upstreamFailure(raw.error);
      return failure(failureInfo.code, "Erreur Workers AI ; aucune reprise automatique.", failureInfo.status,
        { generation }, failureInfo.headers);
    }
    try {
      const sparql = extractQuery(finalContent(raw));
      // A candidate only: the Python client must validate it with Corese.
      return json({ contract_version: 1, ok: true, sparql, sparql_validated: false,
        generation, raw_response: raw });
    } catch {
      return failure("unusable_generation", "Réponse incomplète, absente, ambiguë ou de format inconnu.", 502,
        { generation, raw_response: raw });
    }
  },
};

