"""Execute the reference queries and compare their results with the CSV/JSON sources.

Exports default to queries/results/. The optional historical Q1 is separate
from the three official questions.
"""
import argparse
import collections
import csv
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "queries" / "results"
NUMERIC = {"temperatureCelsius", "windSpeedKnots", "score", "distanceKm", "visibilityMinimumMiles"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_hashes(include_history=False):
    paths = [ROOT / name for name in (
        "data/airports/airports.csv", "data/airports/routes.csv", "data/weather/metar.json",
        "output/airports.ttl", "output/routes.ttl", "output/weather.ttl",
        "queries/q1.rq", "queries/q2.rq", "queries/q3.rq")]
    if include_history:
        paths.append(ROOT / "queries/history/q1.rq")
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}


def csv_rows(relative):
    with (ROOT / relative).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def visibility_value(value):
    """Return the minimum visibility and its bound flag; never infer an exact n from n+."""
    match = re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)(\+)?", value) if isinstance(value, str) else None
    return (Decimal(match[1]), bool(match[2])) if match else None


def normalize(row):
    return {key: (Decimal(str(value)) if key in NUMERIC else
                  str(value).lower() == "true" if key == "visibilityIsLowerBound" else value) if value is not None else None
            for key, value in row.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corese-home", type=Path, default=None)
    parser.add_argument("--java-executable", default=None, help="Java executable; JAVA_EXECUTABLE or bundled Java by default")
    parser.add_argument("--include-historical-q1", action="store_true", help="Inclure historical_q1 complémentaire ; q1/q2/q3 seules par défaut")
    parser.add_argument("--results-dir", type=Path, default=RESULTS, help="Dossier d'exports ; choisir un nouveau dossier pour conserver les anciens résultats")
    args = parser.parse_args()
    results = args.results_dir.resolve()
    before = input_hashes(args.include_historical_q1)
    airports_list = csv_rows("data/airports/airports.csv")
    airports = {a["icao_code"]: a for a in airports_list}
    routes = csv_rows("data/airports/routes.csv")
    observations = json.loads((ROOT / "data/weather/metar.json").read_text(encoding="utf-8"))
    weather = {w["station_id"]: w for w in observations}
    if len(airports) != len(airports_list) or len(weather) != len(observations):
        raise RuntimeError("Multiple airport/observation records: do not silently choose one")
    distances = collections.defaultdict(set)
    nonstop = set()
    for route in routes:
        pair = route["src_icao"], route["dst_icao"]
        distances[pair].add(Decimal(route["distance_km"]))
        if route["stops"] == "0":
            nonstop.add(pair)
    conflicts = {str(pair): sorted(map(str, values)) for pair, values in distances.items() if len(values) != 1}
    if conflicts:
        raise RuntimeError(f"Conflicting source distances; a business decision is required: {conflicts}")
    distance = {pair: next(iter(values)) for pair, values in distances.items()}

    configured_home = args.corese_home or os.environ.get("CORESE_HOME")
    home = Path(configured_home).expanduser().resolve() if configured_home else Path(os.environ.get("ProgramFiles", "/opt")) / "Corese GUI"
    app = home / "app"
    bundled = home / "runtime/bin" / ("java.exe" if os.name == "nt" else "java")
    java = args.java_executable or os.environ.get("JAVA_EXECUTABLE") or (str(bundled) if bundled.is_file() else shutil.which("java"))
    if not java or not (app / "corese-core-4.6.5.jar").is_file():
        raise RuntimeError("Corese 4.6.5 / Java not found; configure CORESE_HOME and JAVA_EXECUTABLE")
    classpath = os.pathsep.join(str(p) for p in sorted(app.glob("*.jar")) if not p.name.startswith("corese-gui-"))
    subprocess.run([str(java), "-Xmx2g", "-Dfile.encoding=UTF-8", "-Djava.awt.headless=true",
                    "--class-path", classpath, str(ROOT / "queries/RunQueries.java"), str(ROOT), str(results),
                    *(["--include-historical-q1"] if args.include_historical_q1 else [])],
                   cwd=ROOT, check=True)

    expected = {name: {} for name in (("historical_q1", "q1", "q2", "q3") if args.include_historical_q1 else ("q1", "q2", "q3"))}
    adverse = {"IFR", "LIFR"}

    def endpoints(pair):
        departure, arrival = pair
        return dict(departureIcao=departure, departureName=airports[departure]["name"],
                    arrivalIcao=arrival, arrivalName=airports[arrival]["name"])

    for pair, km in distance.items():
        departure, arrival = pair
        dw, aw = weather.get(departure, {}), weather.get(arrival, {})
        dc, ac = dw.get("flight_category"), aw.get("flight_category")
        if "historical_q1" in expected and dc is not None and ac is not None and dc != ac:
            expected["historical_q1"][pair] = dict(endpoints(pair), departureCategory=dc, arrivalCategory=ac,
                                        departureTime=dw["observation_time"], arrivalTime=aw["observation_time"])
        score = int(dc in adverse) + int(ac in adverse)
        if score:
            expected["q2"][pair] = dict(endpoints(pair), departureCategory=dc, arrivalCategory=ac,
                                        score=score, distanceKm=km)
        if pair not in nonstop:
            continue
        if departure == "LFPG":
            expected["q1"][(arrival,)] = dict(arrivalIcao=arrival, arrivalName=airports[arrival]["name"],
                arrivalCategory=ac, temperatureCelsius=aw.get("temp_c"), windSpeedKnots=aw.get("wind_speed_kt"),
                observationTime=aw.get("observation_time"))
        wind, visibility = aw.get("wind_speed_kt"), aw.get("visibility_statute_mi")
        if km >= 1000 or wind is None or wind >= 15:
            continue
        interpreted = visibility_value(visibility)
        if interpreted is not None and interpreted[0] >= 5:
            expected["q3"][pair] = dict(endpoints(pair), distanceKm=km, windSpeedKnots=wind,
                visibilityRaw=visibility, visibilityMinimumMiles=interpreted[0],
                visibilityIsLowerBound=interpreted[1], observationTime=aw["observation_time"])

    failures = []
    summary = {"distance_conflicts_sources": conflicts, "source_directed_pairs": len(distance),
               "official_questions": ["q1", "q2", "q3"], "included_questions": list(expected),
               "verification": "All Corese rows and cells compared with independent prepared CSV / JSON calculations",
               "q3_visibility_semantics": "Ordinary values are exact; n+ is a lower bound, admitted only when n >= 5",
               "queries": {}}
    audits = {"historical_q1": 14563, "q1": 236, "q2": 9362, "q3": 8703}
    for name in expected:
        result = json.loads((results / f"{name}.json").read_text(encoding="utf-8"))
        rows = result["rows"]
        keyfields = ("arrivalIcao",) if name == "q1" else ("departureIcao", "arrivalIcao")
        actual = {tuple(row[key] for key in keyfields): normalize(row) for row in rows}
        reference = {key: normalize(row) for key, row in expected[name].items()}
        duplicate_count = len(rows) - len(actual)
        missing, extra = reference.keys() - actual.keys(), actual.keys() - reference.keys()
        mismatches = [key for key in reference.keys() & actual.keys() if reference[key] != actual[key]]
        column_mismatch = set(result["columns"]) != set(next(iter(reference.values())))
        sortkey = (lambda row: (-Decimal(row["score"]), -Decimal(row["distanceKm"]), row["departureIcao"], row["arrivalIcao"])) if name == "q2" else (lambda row: tuple(row[key] for key in keyfields))
        sorted_ok = [sortkey(row) for row in rows] == sorted(sortkey(row) for row in rows)
        ok = not (duplicate_count or missing or extra or mismatches or column_mismatch) and sorted_ok
        if name in audits:
            ok = ok and len(rows) == audits[name]
        if not ok:
            failures.append(name)
        details = dict(corese_rows=len(rows), source_expected_rows=len(reference),
                       audit_reference=audits.get(name), business_duplicates=duplicate_count,
                       missing_pairs=len(missing), extra_pairs=len(extra), mismatched_rows=len(mismatches),
                       column_mismatch=column_mismatch, order_verified=sorted_ok, passed=ok,
                       query_ms=result["query_ms"], columns=result["columns"],
                       missing_cells={col: sum(row[col] is None for row in rows) for col in result["columns"]},
                       examples=rows[:3])
        if name == "q2":
            details["scores"] = dict(collections.Counter(row["score"] for row in rows))
            details["example_with_unknown_category"] = next((row for row in rows if row["departureCategory"] is None or row["arrivalCategory"] is None), None)
        if name == "q1":
            details["destinations_with_observation"] = sum(row["observationTime"] is not None for row in rows)
            details["example_without_observation"] = next((row for row in rows if row["observationTime"] is None), None)
        if name == "q3":
            details["visibility_raw_counts"] = dict(collections.Counter(row["visibilityRaw"] for row in rows))
            details["visibility_kind_counts"] = dict(collections.Counter(
                "lower_bound" if normalize(row)["visibilityIsLowerBound"] else "exact" for row in rows))
            invalid = [row for row in rows if visibility_value(row["visibilityRaw"]) is None
                       or visibility_value(row["visibilityRaw"])[0] < 5]
            details["invalid_or_below_threshold_visibility"] = len(invalid)
            if invalid:
                failures.append("q3_invalid_visibility")
        summary["queries"][name] = details
        print(f"VERIFY {name.upper()}: {len(rows)} rows; {duplicate_count} duplicates; {len(mismatches)} differing rows; {'PASS' if ok else 'FAIL'}")
    cases = json.loads((results / "visibility_cases.json").read_text(encoding="utf-8"))
    accepted = {int(row["testCase"]): normalize(row) for row in cases["accepted_rows"]}
    # Explicit outcomes independent of the parsing implementation, including null and unsupported formats.
    expected_cases = {"5+": ("5", True), "6+": ("6", True), "5": ("5", False),
                      "10+": ("10", True), "5.5+": ("5.5", True), "5.0": ("5.0", False),
                      "10.25+": ("10.25", True)}
    case_checks = []
    for index, value in enumerate(cases["inputs"]):
        wanted = expected_cases.get(value)
        row = accepted.get(index)
        ok = row is None if wanted is None else row is not None and (
            row["visibilityRaw"] == value and row["visibilityMinimumMiles"] == Decimal(wanted[0])
            and row["visibilityIsLowerBound"] == wanted[1])
        case_checks.append(dict(input=value, expected_accepted=wanted is not None,
                                corese_accepted=row is not None, passed=ok))
        if not ok:
            failures.append(f"visibility_case_{index}")
    if len(accepted) != len(cases["accepted_rows"]):
        failures.append("visibility_test_duplicates")
    summary["visibility_test_cases"] = case_checks
    after = input_hashes(args.include_historical_q1)
    changed = [path for path in before.keys() | after.keys() if before.get(path) != after.get(path)]
    summary["input_sha256"] = before
    summary["changed_inputs"] = changed
    summary["inputs_unchanged"] = not changed
    if changed:
        failures.append("inputs_changed")
    summary["passed"] = not failures
    summary["failures"] = failures
    (results / "verification.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if failures:
        raise SystemExit("Verification failed: " + ", ".join(failures))
    print(f"PASS: {len(before)} inputs unchanged; {len(case_checks)} visibility cases verified in Corese")


if __name__ == "__main__":
    main()
