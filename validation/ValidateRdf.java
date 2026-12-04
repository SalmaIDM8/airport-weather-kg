import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import fr.inria.corese.core.Graph;
import fr.inria.corese.core.api.Loader;
import fr.inria.corese.core.kgram.api.core.Edge;
import fr.inria.corese.core.kgram.api.core.Node;
import fr.inria.corese.core.kgram.core.Mapping;
import fr.inria.corese.core.kgram.core.Mappings;
import fr.inria.corese.core.kgram.core.Query;
import fr.inria.corese.core.load.Load;
import fr.inria.corese.core.logic.Entailment;
import fr.inria.corese.core.query.QueryProcess;
import fr.inria.corese.core.sparql.api.IDatatype;
import java.net.URI;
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
import java.util.regex.Pattern;

/** Local Corese validation. Reads the existing Turtle; writes only validation/report.json. */
public class ValidateRdf {
    static final String EX = "http://example.org/aviation/";
    static final String SCHEMA = "https://schema.org/";
    static final String SOSA = "http://www.w3.org/ns/sosa/";
    static final String GEO = "http://www.w3.org/2003/01/geo/wgs84_pos#";
    static final String XSD = "http://www.w3.org/2001/XMLSchema#";
    static final String TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type";
    static final String PREFIXES = "PREFIX schema: <" + SCHEMA + ">\n"
            + "PREFIX sosa: <" + SOSA + ">\nPREFIX ex: <" + EX + ">\n";
    static final Map<String, Object> report = new LinkedHashMap<>();
    static final List<String> failures = new ArrayList<>();

    static String sha256(Path path) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }

    static Graph parse(Path path) throws Exception {
        Graph graph = Graph.create(false); // No RDFS entailment.
        Load loader = Load.create(graph);
        loader.setDefaultGraph(true);
        loader.setLimit(Integer.MAX_VALUE);
        loader.parse(path.toUri().toString(), Entailment.DEFAULT, Loader.format.TURTLE_FORMAT);
        return graph;
    }

    static void check(boolean ok, String message) {
        if (!ok) failures.add(message);
    }

    static List<Map<String, String>> table(Mappings mappings) {
        List<Map<String, String>> rows = new ArrayList<>();
        for (Mapping mapping : mappings) {
            Map<String, String> row = new LinkedHashMap<>();
            for (Node variable : mappings.getSelect()) {
                Node value = mapping.getNode(variable);
                row.put(variable.getLabel(), value == null ? null : value.getLabel());
            }
            rows.add(row);
        }
        return rows;
    }

    static void technicalTest(QueryProcess engine, List<Map<String, Object>> tests,
            String name, String body, Long expected) throws Exception {
        String text = PREFIXES + body;
        Mappings mappings = engine.query(text);
        boolean ok = expected == null ? mappings.size() > 0
                : mappings.size() == 1 && mappings.get(0).getNode("?count") != null
                && Long.parseLong(mappings.get(0).getNode("?count").getLabel()) == expected;
        Map<String, Object> test = new LinkedHashMap<>();
        test.put("name", name);
        test.put("query", text);
        test.put("results", table(mappings));
        test.put("passed", ok);
        tests.add(test);
        check(ok, "Technical SPARQL test failed: " + name);
        System.out.println("SPARQL " + name + ": " + test.get("results"));
    }

    static void validate(Path root, String queryFile) throws Exception {
        report.put("created_at_utc", Instant.now().toString());
        report.put("java_version", System.getProperty("java.version"));
        report.put("java_home", System.getProperty("java.home"));
        report.put("corese_jar", Graph.class.getProtectionDomain().getCodeSource().getLocation().toString());
        report.put("dataset_mode", "Corese in-memory triplestore, one explicit default graph, no entailment; rebuilt per invocation; no HTTP endpoint");
        Map<String, Object> files = new LinkedHashMap<>();
        report.put("files", files);
        Graph union = Graph.create(false);
        Load unionLoader = Load.create(union);
        unionLoader.setDefaultGraph(true);
        unionLoader.setLimit(Integer.MAX_VALUE);
        Map<Path, String> fingerprints = new LinkedHashMap<>();
        for (String file : List.of("airports.ttl", "routes.ttl", "weather.ttl")) {
            Path path = root.resolve("output").resolve(file);
            String digest = sha256(path);
            fingerprints.put(path, digest);
            Graph single = parse(path);
            Map<String, Object> info = new LinkedHashMap<>();
            info.put("sha256", digest);
            info.put("bytes", Files.size(path));
            info.put("syntax", "parsed successfully by Corese Turtle parser");
            info.put("triples", single.size());
            info.put("types", table(QueryProcess.create(single).query(
                    "SELECT ?type (COUNT(DISTINCT ?s) AS ?count) WHERE { ?s a ?type } GROUP BY ?type")));
            files.put("output/" + file, info);
            System.out.println("PARSED output/" + file + ": " + single.size() + " triples");
            unionLoader.parse(path.toUri().toString(), Entailment.DEFAULT, Loader.format.TURTLE_FORMAT);
        }
        report.put("union_triples", union.size());

        Map<String, Set<String>> types = new TreeMap<>();
        Map<String, Set<String>> propertySubjects = new TreeMap<>();
        Map<String, Integer> propertyTripleCounts = new TreeMap<>();
        Map<String, Map<String, Integer>> datatypeCounts = new TreeMap<>();
        Map<String, Map<String, Integer>> valueCounts = new TreeMap<>();
        Map<String, double[]> ranges = new TreeMap<>();
        Map<String, Map<String, Integer>> links = new TreeMap<>();
        Set<String> graphNames = new TreeSet<>();
        List<String> invalidTerms = new ArrayList<>();
        List<String> invalidLiterals = new ArrayList<>();
        List<String> wrongDatatypes = new ArrayList<>();
        Map<String, String> expectedDatatypes = new LinkedHashMap<>();
        for (String p : List.of(GEO + "lat", GEO + "long", EX + "elevationFeet", EX + "distanceKm"))
            expectedDatatypes.put(p, XSD + "float");
        expectedDatatypes.put(EX + "stops", XSD + "integer");
        for (String p : List.of(EX + "temperatureCelsius", EX + "windSpeedKnots", EX + "windGustKnots"))
            expectedDatatypes.put(p, XSD + "decimal");
        expectedDatatypes.put(SOSA + "resultTime", XSD + "dateTime");
        for (String p : List.of(SCHEMA + "icaoCode", SCHEMA + "iataCode", SCHEMA + "name",
                SCHEMA + "addressLocality", SCHEMA + "addressCountry", EX + "airportType", EX + "continent",
                EX + "airlineIata", EX + "airlineName", EX + "flightCategory",
                EX + "visibilityStatuteMilesRaw", EX + "rawMetar"))
            expectedDatatypes.put(p, XSD + "string");
        Set<String> relationPredicates = Set.of(SCHEMA + "departureAirport", SCHEMA + "arrivalAirport", EX + "observedAtAirport");

        int blankTerms = 0;
        for (Edge edge : union) {
            String subject = edge.getNode(0).getLabel();
            String predicate = edge.getEdgeNode().getLabel();
            IDatatype object = edge.getNode(1).getDatatypeValue();
            graphNames.add(edge.getGraph().getLabel());
            propertySubjects.computeIfAbsent(predicate, k -> new TreeSet<>()).add(subject);
            propertyTripleCounts.merge(predicate, 1, Integer::sum);
            if (predicate.equals(TYPE)) types.computeIfAbsent(object.getLabel(), k -> new TreeSet<>()).add(subject);
            for (Node node : List.of(edge.getNode(0), edge.getEdgeNode(), edge.getNode(1))) {
                IDatatype term = node.getDatatypeValue();
                if (term.isBlank()) blankTerms++;
                if (term.isURI()) {
                    try {
                        if (!URI.create(term.getLabel()).isAbsolute()) invalidTerms.add(term.getLabel());
                    } catch (IllegalArgumentException ex) { invalidTerms.add(term.getLabel()); }
                }
            }
            if (relationPredicates.contains(predicate)) {
                check(object.isURI(), "Non-IRI airport link: " + subject + " " + predicate);
                links.computeIfAbsent(predicate, k -> new TreeMap<>()).merge(object.getLabel(), 1, Integer::sum);
            }
            if (object.isLiteral()) {
                String datatype = object.getDatatypeURI();
                datatypeCounts.computeIfAbsent(predicate, k -> new TreeMap<>()).merge(datatype, 1, Integer::sum);
                String expected = expectedDatatypes.get(predicate);
                if (expected != null && !expected.equals(datatype)) wrongDatatypes.add(subject + " " + predicate + " " + datatype);
                if (object.getLabel().isEmpty()) invalidLiterals.add("Empty literal: " + subject + " " + predicate);
                if (object.isNumber()) {
                    double value = object.doubleValue();
                    if (!Double.isFinite(value)) invalidLiterals.add("Non-finite number: " + subject + " " + predicate);
                    double[] range = ranges.computeIfAbsent(predicate, k -> new double[]{Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY});
                    range[0] = Math.min(range[0], value);
                    range[1] = Math.max(range[1], value);
                }
                if (XSD.concat("dateTime").equals(datatype)) {
                    try { Instant.parse(object.getLabel()); }
                    catch (RuntimeException ex) { invalidLiterals.add("Date not readable as UTC Instant: " + subject); }
                }
                // Validate lexical forms independently of numeric/date comparison semantics.
                if (expected != null && !expected.equals(XSD + "string")) {
                    if (!object.isWellFormed().booleanValue()) invalidLiterals.add("Ill-formed typed literal: " + subject + " " + predicate);
                }
                if (Set.of(EX + "stops", EX + "flightCategory", EX + "visibilityStatuteMilesRaw",
                        EX + "airportType", SCHEMA + "addressCountry", EX + "continent").contains(predicate))
                    valueCounts.computeIfAbsent(predicate, k -> new TreeMap<>()).merge(object.getLabel(), 1, Integer::sum);
            }
        }
        report.put("graph_names", graphNames);
        report.put("blank_term_occurrences", blankTerms);
        report.put("datatype_counts_by_predicate", datatypeCounts);
        report.put("numeric_ranges_by_predicate", ranges);
        report.put("selected_value_counts", valueCounts);
        report.put("invalid_iri_occurrences", invalidTerms);
        report.put("problematic_literals", invalidLiterals);
        report.put("wrong_datatypes", wrongDatatypes);
        List<String> multiValuedProperties = propertyTripleCounts.keySet().stream()
                .filter(p -> propertyTripleCounts.get(p) != propertySubjects.get(p).size()).toList();
        report.put("multi_valued_properties", multiValuedProperties);
        check(multiValuedProperties.isEmpty(), "Multiple values per subject/predicate; inspect report");
        check(invalidTerms.isEmpty(), "Invalid or relative IRI found");
        check(invalidLiterals.isEmpty(), "Problematic RDF literal found; inspect report");
        check(wrongDatatypes.isEmpty(), "Datatype differs from existing mapping");
        check(graphNames.size() == 1 && graphNames.contains(Entailment.DEFAULT), "Inputs are not in a single explicit default graph");

        Map<String, Object> resourceChecks = new LinkedHashMap<>();
        report.put("resources", resourceChecks);
        Map<String, String> patterns = Map.of(
                SCHEMA + "Airport", Pattern.quote(EX) + "airport/[A-Z]{4}",
                SCHEMA + "Flight", Pattern.quote(EX) + "route/R[0-9]{6}",
                SOSA + "Observation", Pattern.quote(EX) + "weather/[A-Z]{4}/[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}%3A[0-9]{2}%3A[0-9]{2}\\.[0-9]{3}Z");
        Map<String, List<String>> properties = Map.of(
                SCHEMA + "Airport", List.of(SCHEMA + "icaoCode", SCHEMA + "iataCode", SCHEMA + "name", EX + "airportType",
                        SCHEMA + "addressLocality", SCHEMA + "addressCountry", EX + "continent", GEO + "lat", GEO + "long", EX + "elevationFeet"),
                SCHEMA + "Flight", List.of(SCHEMA + "departureAirport", SCHEMA + "arrivalAirport", EX + "airlineIata", EX + "airlineName", EX + "stops", EX + "distanceKm"),
                SOSA + "Observation", List.of(EX + "observedAtAirport", SOSA + "resultTime", EX + "temperatureCelsius",
                        EX + "windSpeedKnots", EX + "windGustKnots", EX + "flightCategory", EX + "visibilityStatuteMilesRaw", EX + "rawMetar"));
        for (String type : new TreeSet<>(patterns.keySet())) {
            Set<String> subjects = types.getOrDefault(type, Set.of());
            List<String> unexpectedIris = subjects.stream().filter(s -> !s.matches(patterns.get(type))).toList();
            Map<String, Integer> missing = new LinkedHashMap<>();
            for (String property : properties.get(type)) {
                Set<String> present = propertySubjects.getOrDefault(property, Set.of());
                missing.put(property, (int) subjects.stream().filter(s -> !present.contains(s)).count());
            }
            resourceChecks.put(type, Map.of("count", subjects.size(), "unexpected_iris", unexpectedIris, "missing_properties", missing));
            check(unexpectedIris.isEmpty(), "Unexpected resource IRI for " + type);
        }
        Set<String> airports = types.getOrDefault(SCHEMA + "Airport", Set.of());
        Map<String, Object> linkChecks = new TreeMap<>();
        report.put("airport_links", linkChecks);
        for (String predicate : relationPredicates) {
            Map<String, Integer> targets = links.getOrDefault(predicate, Map.of());
            List<String> orphans = targets.keySet().stream().filter(t -> !airports.contains(t)).toList();
            linkChecks.put(predicate, Map.of("triples", targets.values().stream().mapToInt(Integer::intValue).sum(),
                    "distinct_airports", targets.size(), "orphan_targets", orphans));
            check(orphans.isEmpty(), "Orphan airport target for " + predicate);
        }

        QueryProcess engine = QueryProcess.create(union);
        List<Map<String, Object>> tests = new ArrayList<>();
        report.put("technical_sparql_tests", tests);
        technicalTest(engine, tests, "airports", "SELECT (COUNT(DISTINCT ?s) AS ?count) WHERE { ?s a schema:Airport }", 4662L);
        technicalTest(engine, tests, "routes", "SELECT (COUNT(DISTINCT ?s) AS ?count) WHERE { ?s a schema:Flight }", 63850L);
        technicalTest(engine, tests, "observations", "SELECT (COUNT(DISTINCT ?s) AS ?count) WHERE { ?s a sosa:Observation }", 2746L);
        technicalTest(engine, tests, "triples", "SELECT (COUNT(*) AS ?count) WHERE { ?s ?p ?o }", (long) union.size());
        technicalTest(engine, tests, "route_airport_weather", "SELECT ?route ?airport ?observation ?time WHERE {\n"
                + "VALUES ?route { <" + EX + "route/R000001> }\n"
                + "?route a schema:Flight ; schema:arrivalAirport ?airport .\n"
                + "?airport a schema:Airport .\n"
                + "?observation a sosa:Observation ; ex:observedAtAirport ?airport ; sosa:resultTime ?time .\n} LIMIT 1", null);
        technicalTest(engine, tests, "link_cardinalities", "SELECT (COUNT(*) AS ?count) WHERE {\n"
                + "{ SELECT ?s WHERE { ?s a schema:Flight . OPTIONAL { ?s schema:departureAirport ?a } OPTIONAL { ?s schema:arrivalAirport ?b } } GROUP BY ?s HAVING(COUNT(DISTINCT ?a) != 1 || COUNT(DISTINCT ?b) != 1) }\n"
                + "UNION { SELECT ?s WHERE { ?s a sosa:Observation . OPTIONAL { ?s ex:observedAtAirport ?a } OPTIONAL { ?s sosa:resultTime ?t } } GROUP BY ?s HAVING(COUNT(DISTINCT ?a) != 1 || COUNT(DISTINCT ?t) != 1) }\n}", 0L);
        technicalTest(engine, tests, "iri_identifier_consistency", "SELECT (COUNT(*) AS ?count) WHERE {\n"
                + "{ ?s a schema:Airport ; schema:icaoCode ?code . FILTER(STR(?s) != CONCAT('" + EX + "airport/', STR(?code))) }\n"
                + "UNION { ?s a sosa:Observation ; ex:observedAtAirport ?a ; sosa:resultTime ?t .\n"
                + "FILTER(STR(?s) != CONCAT('" + EX + "weather/', STRAFTER(STR(?a), '" + EX + "airport/'), '/', ENCODE_FOR_URI(STR(?t)))) }\n}", 0L);
        technicalTest(engine, tests, "numeric_ranges", "SELECT (COUNT(*) AS ?count) WHERE {\n"
                + "{ ?s ex:distanceKm ?v . FILTER(?v <= 0) } UNION { ?s ex:stops ?v . FILTER(?v < 0 || FLOOR(?v) != ?v) }\n"
                + "UNION { ?s ex:windSpeedKnots ?v . FILTER(?v < 0) } UNION { ?s ex:windGustKnots ?v . FILTER(?v < 0) }\n"
                + "UNION { ?s <" + GEO + "lat> ?v . FILTER(?v < -90 || ?v > 90) }\n"
                + "UNION { ?s <" + GEO + "long> ?v . FILTER(?v < -180 || ?v > 180) }\n}", 0L);
        if (!queryFile.isEmpty()) {
            String text = Files.readString(Path.of(queryFile));
            Query compiled = engine.compile(text);
            if (compiled.isUpdate() || !compiled.isSelect())
                throw new IllegalArgumentException("Only local SELECT queries are supported by this runner");
            Map<String, Object> extra = new LinkedHashMap<>();
            extra.put("file", Path.of(queryFile).toAbsolutePath().toString());
            extra.put("query", text);
            extra.put("results", table(engine.query(compiled)));
            report.put("additional_select", extra);
            System.out.println("SELECT " + queryFile + ": " + extra.get("results"));
        }
        for (Map.Entry<Path, String> entry : fingerprints.entrySet())
            check(entry.getValue().equals(sha256(entry.getKey())), "Input changed during validation: " + entry.getKey());
        report.put("input_hashes_unchanged", fingerprints.entrySet().stream().allMatch(entry -> {
            try { return entry.getValue().equals(sha256(entry.getKey())); }
            catch (Exception ex) { return false; }
        }));
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1 || args.length > 2) throw new IllegalArgumentException("Usage: ValidateRdf.java PROJECT_ROOT [SELECT_FILE]");
        Path root = Path.of(args[0]).toAbsolutePath().normalize();
        try { validate(root, args.length == 2 ? args[1] : ""); }
        catch (Exception ex) {
            failures.add(ex.getClass().getName() + ": " + ex.getMessage());
            ex.printStackTrace();
        }
        report.put("failures", failures);
        report.put("passed", failures.isEmpty());
        Path output = root.resolve("validation/report.json");
        new ObjectMapper().enable(SerializationFeature.INDENT_OUTPUT).writeValue(output.toFile(), report);
        System.out.println("REPORT " + output + " | " + (failures.isEmpty() ? "PASS" : "FAIL"));
        if (!failures.isEmpty()) System.exit(1);
    }
}
