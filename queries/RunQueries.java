import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import fr.inria.corese.core.Graph;
import fr.inria.corese.core.api.Loader;
import fr.inria.corese.core.kgram.api.core.Node;
import fr.inria.corese.core.kgram.core.Mapping;
import fr.inria.corese.core.kgram.core.Mappings;
import fr.inria.corese.core.kgram.core.Query;
import fr.inria.corese.core.load.Load;
import fr.inria.corese.core.logic.Entailment;
import fr.inria.corese.core.query.QueryProcess;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

/** Executes the three official reference SELECTs; the old Q1 is an explicit optional archive. */
public class RunQueries {
    static final ObjectMapper JSON = new ObjectMapper().enable(SerializationFeature.INDENT_OUTPUT);
    static String hash(Path path) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }
    static List<Map<String, String>> rows(Mappings mappings) {
        List<Map<String, String>> result = new ArrayList<>();
        for (Mapping mapping : mappings) {
            Map<String, String> row = new LinkedHashMap<>();
            for (Node variable : mappings.getSelect()) {
                Node value = mapping.getNode(variable);
                row.put(variable.getLabel().replaceFirst("^\\?", ""), value == null ? null : value.getLabel());
            }
            result.add(row);
        }
        return result;
    }
    public static void main(String[] args) throws Exception {
        Path root = Path.of(args[0]).toAbsolutePath().normalize();
        List<String> names = List.of(args).contains("--include-historical-q1")
                ? List.of("q1", "q2", "q3", "historical_q1") : List.of("q1", "q2", "q3");
        Path results = args.length > 1 && !args[1].startsWith("--")
                ? Path.of(args[1]) : root.resolve("queries/results");
        Files.createDirectories(results);
        Graph graph = Graph.create(false);
        Load loader = Load.create(graph);
        loader.setDefaultGraph(true);
        loader.setLimit(Integer.MAX_VALUE);
        Map<String, Object> run = new LinkedHashMap<>();
        run.put("created_at_utc", Instant.now().toString());
        run.put("java_version", System.getProperty("java.version"));
        run.put("corese_jar", Graph.class.getProtectionDomain().getCodeSource().getLocation().toString());
        run.put("dataset", "One explicit default graph in Corese memory, no RDFS inference");
        run.put("queries", names);
        Map<String, String> hashes = new LinkedHashMap<>();
        long start = System.nanoTime();
        for (String file : List.of("airports.ttl", "routes.ttl", "weather.ttl")) {
            Path path = root.resolve("output").resolve(file);
            hashes.put("output/" + file, hash(path));
            loader.parse(path.toUri().toString(), Entailment.DEFAULT, Loader.format.TURTLE_FORMAT);
        }
        run.put("load_ms", (System.nanoTime() - start) / 1_000_000);
        run.put("input_sha256", hashes);
        run.put("triples", graph.size());
        if (graph.size() != 519269) throw new IllegalStateException("Unexpected graph size: " + graph.size());
        QueryProcess engine = QueryProcess.create(graph);
        run.put("resource_counts", rows(engine.query("SELECT ?type (COUNT(DISTINCT ?s) AS ?count) WHERE { ?s a ?type } GROUP BY ?type")));
        Mappings conflicts = engine.query("PREFIX schema: <https://schema.org/> PREFIX ex: <http://example.org/aviation/> "
                + "SELECT ?departure ?arrival (COUNT(DISTINCT ?distance) AS ?distanceCount) WHERE { "
                + "?route a schema:Flight ; schema:departureAirport ?departure ; schema:arrivalAirport ?arrival ; ex:distanceKm ?distance "
                + "} GROUP BY ?departure ?arrival HAVING(COUNT(DISTINCT ?distance) > 1)");
        run.put("distance_conflicts", rows(conflicts));
        JSON.writeValue(results.resolve("run.json").toFile(), run);
        if (conflicts.size() > 0) throw new IllegalStateException("Conflicting distances: inspect results/run.json before choosing a business rule");
        System.out.println("CORESE " + graph.size() + " triples, load " + run.get("load_ms") + " ms, no distance conflicts");
        for (String name : names) {
            Path path = root.resolve("queries").resolve(name.equals("historical_q1") ? "history/q1.rq" : name + ".rq");
            String text = Files.readString(path);
            start = System.nanoTime();
            Query compiled = engine.compile(text);
            if (compiled.isUpdate() || !compiled.isSelect()) throw new IllegalArgumentException("Expected SELECT: " + path);
            Mappings mappings = engine.query(compiled);
            long elapsed = (System.nanoTime() - start) / 1_000_000;
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("query_file", "queries/" + (name.equals("historical_q1") ? "history/q1.rq" : name + ".rq"));
            result.put("query_sha256", hash(path));
            result.put("query_ms", elapsed);
            result.put("row_count", mappings.size());
            result.put("columns", mappings.getSelect().stream().map(n -> n.getLabel().replaceFirst("^\\?", "")).toList());
            Map<String, Set<String>> datatypes = new TreeMap<>();
            for (Mapping mapping : mappings) {
                for (Node variable : mappings.getSelect()) {
                    Node value = mapping.getNode(variable);
                    if (value != null) datatypes.computeIfAbsent(variable.getLabel().replaceFirst("^\\?", ""), k -> new TreeSet<>())
                            .add(value.getDatatypeValue().getDatatypeURI());
                }
            }
            result.put("column_datatypes", datatypes);
            result.put("rows", rows(mappings));
            JSON.writeValue(results.resolve(name + ".json").toFile(), result);
            System.out.println(name.toUpperCase() + " " + mappings.size() + " rows, query " + elapsed + " ms");
        }
        // Test the actual Q3 visibility block with query-local VALUES, not RDF inserts.
        String q3 = Files.readString(root.resolve("queries/q3.rq"));
        String begin = "# BEGIN VISIBILITY RULE";
        String end = "# END VISIBILITY RULE";
        String rule = q3.substring(q3.indexOf('\n', q3.indexOf(begin)) + 1, q3.indexOf(end));
        String[] cases = {"4+", "5+", "6+", "4.5", "5", "10+", null, "abc", "5-", "5++",
                "-5", "+5", " 5", "5 ", "5.5+", "4.99+", "0+", "0", "5e0", "NaN", "null", "", "5.0", "10.25+", "4", "5/1"};
        StringBuilder values = new StringBuilder("VALUES (?testCase ?visibilityRaw) {\n");
        for (int i = 0; i < cases.length; i++)
            values.append("(").append(i).append(" ").append(cases[i] == null ? "UNDEF" : JSON.writeValueAsString(cases[i])).append(")\n");
        values.append("}\n");
        String testQuery = "PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n"
                + "SELECT ?testCase ?visibilityRaw ?visibilityMinimumMiles ?visibilityIsLowerBound WHERE {\n"
                + values + rule + "}\nORDER BY ?testCase";
        Map<String, Object> visibilityTest = new LinkedHashMap<>();
        visibilityTest.put("inputs", cases);
        visibilityTest.put("query", testQuery);
        visibilityTest.put("accepted_rows", rows(engine.query(testQuery)));
        JSON.writeValue(results.resolve("visibility_cases.json").toFile(), visibilityTest);
        System.out.println("VISIBILITY CASES: " + cases.length + " query-local inputs exercised");
        for (Map.Entry<String, String> entry : hashes.entrySet())
            if (!hash(root.resolve(entry.getKey())).equals(entry.getValue())) throw new IllegalStateException("Input changed: " + entry.getKey());
    }
}
