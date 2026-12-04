import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import fr.inria.corese.core.Graph;
import fr.inria.corese.core.api.Loader;
import fr.inria.corese.core.kgram.api.core.Node;
import fr.inria.corese.core.kgram.core.Mapping;
import fr.inria.corese.core.kgram.core.Mappings;
import fr.inria.corese.core.load.Load;
import fr.inria.corese.core.logic.Entailment;
import fr.inria.corese.core.query.QueryProcess;
import fr.inria.corese.core.sparql.triple.api.Walker;
import fr.inria.corese.core.sparql.triple.parser.ASTQuery;
import fr.inria.corese.core.sparql.triple.parser.Exp;
import fr.inria.corese.core.sparql.triple.parser.Expression;
import fr.inria.corese.core.sparql.triple.parser.ParserSparql1;
import fr.inria.corese.core.sparql.triple.parser.Triple;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** Execute SELECT queries after validating a restricted SPARQL AST. */
public class CoreseBridge {
    static final ObjectMapper JSON = new ObjectMapper().enable(SerializationFeature.INDENT_OUTPUT);
    static final String XSD = "http://www.w3.org/2001/XMLSchema#";
    static class Policy implements Walker {
        int visited;
        java.util.Deque<ASTQuery> scopes = new java.util.ArrayDeque<>();
        static final Set<String> EXPRESSIONS = Set.of("BasicGraphPattern", "Triple", "Binding", "Values",
                "Optional", "Union", "Minus", "Query", "And", "Filter");
        static final Set<String> FUNCTIONS = Set.of("if", "coalesce", "bound", "str", "regex", "replace",
                "strends", "strstarts", "contains", "concat", "strbefore", "strafter", "substr", "strlen",
                "lcase", "ucase", "encode_for_uri", "isnumeric", "isiri", "isuri", "isblank", "isliteral",
                "sameterm", "lang", "langmatches", "datatype", "count", "sum", "avg", "min", "max", "sample",
                "group_concat", "abs", "ceil", "floor", "round", "asc", "desc", "distinct", "in", "not in",
                "list", "inlist", "=", "!=", "<", ">", "<=", ">=", "&&", "||", "!", "+", "-", "*", "/");
        void tick() { if (++visited > 5000) throw new IllegalArgumentException("AST too large"); }
        @Override public void enter(ASTQuery ast) {
            tick();
            scopes.push(ast);
            if (ast.isUpdate() || !ast.isSelect()) throw new IllegalArgumentException("Only SELECT is allowed");
            if (!ast.getFrom().isEmpty() || !ast.getNamed().isEmpty()) throw new IllegalArgumentException("FROM is not allowed");
            if (ast.getPragma() != null || (ast.getMetadata() != null && !ast.getMetadata().getMetadataList().isEmpty()))
                throw new IllegalArgumentException("Corese metadata/pragma is not allowed");
            if ((ast.getDefine() != null && !ast.getDefine().isEmpty()) ||
                    (ast.getDefineLambda() != null && !ast.getDefineLambda().isEmpty()))
                throw new IllegalArgumentException("Custom function definitions are not allowed");
        }
        @Override public void leave(ASTQuery ast) { scopes.pop(); }
        @Override public void enter(Exp exp) {
            tick();
            if (exp.isService() || exp.isGraph() || !EXPRESSIONS.contains(exp.getClass().getSimpleName()))
                throw new IllegalArgumentException("Unsupported graph pattern: " + exp.getClass().getSimpleName());
            if (exp instanceof Triple && ((Triple) exp).isPath())
                throw new IllegalArgumentException("Property paths are outside the supported subset");
        }
        @Override public void enter(Expression expression) {
            tick();
            if (expression.isTerm()) {
                String name = scopes.peek().getNSM().toNamespace(expression.getName()).toLowerCase(Locale.ROOT);
                boolean cast = name.startsWith(XSD.toLowerCase(Locale.ROOT)) && Set.of("decimal", "float", "double", "integer", "string", "boolean", "datetime")
                        .contains(name.substring(XSD.length()));
                if (!cast && !FUNCTIONS.contains(name))
                    throw new IllegalArgumentException("Unsupported function/operator: " + expression.getName());
            }
        }
        @Override public void enter(fr.inria.corese.core.sparql.triple.function.script.Function f) {
            throw new IllegalArgumentException("Functions/scripts are not allowed");
        }
    }
    static class SyntaxError extends Exception {
        SyntaxError(String message) { super(message); }
    }
    static ASTQuery validate(String text) throws Exception {
        if (text.isBlank() || text.length() > 32000) throw new IllegalArgumentException("Query empty or longer than 32000 characters");
        // Parse only. No QueryProcess compilation, graph loading or expression evaluation yet.
        ASTQuery ast;
        try { ast = ParserSparql1.create(ASTQuery.create(text)).parse(); }
        catch (Exception ex) { throw new SyntaxError(ex.getMessage()); }
        Policy policy = new Policy();
        ast.walk(policy); // Includes nested queries, SELECT expressions, FILTER/BIND and ordering.
        return ast;
    }
    static String sha(Path path) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }
    static Map<String, Object> output(Mappings mappings, int maxRows) {
        if (mappings.size() > maxRows) throw new IllegalArgumentException("Result exceeds max_rows; no truncated result is returned");
        List<String> columns = mappings.getSelect().stream().map(n -> n.getLabel().replaceFirst("^\\?", "")).toList();
        List<Map<String, Object>> rows = new ArrayList<>();
        for (Mapping mapping : mappings) {
            Map<String, Object> row = new LinkedHashMap<>();
            for (Node variable : mappings.getSelect()) {
                Node value = mapping.getNode(variable);
                if (value == null) row.put(variable.getLabel().substring(1), null);
                else row.put(variable.getLabel().substring(1), Map.of("value", value.getLabel(),
                        "kind", value.getDatatypeValue().isURI() ? "uri" : "literal",
                        "datatype", String.valueOf(value.getDatatypeValue().getDatatypeURI())));
            }
            rows.add(row);
        }
        return Map.of("row_count", rows.size(), "columns", columns, "rows", rows);
    }
    public static void main(String[] args) throws Exception {
        Path root = Path.of(args[0]);
        JsonNode request = JSON.readTree(Path.of(args[1]).toFile());
        Path destination = Path.of(args[2]);
        List<Map<String, Object>> jobs = new ArrayList<>();
        List<ASTQuery> validated = new ArrayList<>();
        boolean anyValid = false;
        for (JsonNode job : request.get("jobs")) {
            Map<String, Object> record = new LinkedHashMap<>();
            record.put("name", job.get("name").asText());
            try {
                validated.add(validate(job.get("query").asText()));
                record.put("status", "validated");
                anyValid = true;
            } catch (Exception ex) {
                validated.add(null);
                record.put("status", "rejected");
                record.put("error", ex.getMessage());
                record.put("failure_stage", ex instanceof SyntaxError ? "syntax_error" : "policy_error");
            }
            jobs.add(record);
        }
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("java_version", System.getProperty("java.version"));
        response.put("corese", "4.6.5 (libraries from installed Corese GUI)");
        response.put("jobs", jobs);
        boolean execute = request.path("execute").asBoolean(true);
        if (execute && anyValid) {
            Graph graph = Graph.create(false);
            Load loader = Load.create(graph);
            loader.setDefaultGraph(true);
            loader.setLimit(Integer.MAX_VALUE);
            Map<Path, String> fingerprints = new LinkedHashMap<>();
            for (String file : List.of("airports.ttl", "routes.ttl", "weather.ttl")) {
                Path path = root.resolve("output").resolve(file);
                fingerprints.put(path, sha(path));
                loader.parse(path.toUri().toString(), Entailment.DEFAULT, Loader.format.TURTLE_FORMAT);
            }
            response.put("triples", graph.size());
            response.put("input_sha256", fingerprints.values());
            QueryProcess engine = QueryProcess.create(graph);
            for (int i = 0; i < jobs.size(); i++) {
                if (validated.get(i) == null) continue;
                long start = System.nanoTime();
                try {
                    Map<String, Object> result = output(engine.query(engine.compile(validated.get(i))), request.path("max_rows").asInt(20000));
                    jobs.get(i).putAll(result);
                    jobs.get(i).put("status", "ok");
                } catch (Exception ex) {
                    jobs.get(i).put("status", "execution_error");
                    jobs.get(i).put("error", ex.getMessage());
                    jobs.get(i).put("failure_stage", "execution_error");
                }
                jobs.get(i).put("query_ms", (System.nanoTime() - start) / 1_000_000);
            }
            for (var entry : fingerprints.entrySet())
                if (!sha(entry.getKey()).equals(entry.getValue())) throw new IllegalStateException("Input changed during execution");
        }
        JSON.writeValue(destination.toFile(), response);
    }
}
