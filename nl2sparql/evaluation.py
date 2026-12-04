"""Compare meaning-bearing result cells and business keys, not just row counts.

Aliases are proposals, not evidence of semantic identity. Noncanonical names need
an explicit mapping justified by inspecting the query and saved results. Neither
the model query nor its results are repaired.
"""
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
import re

ALIASES = {
    "departureIcao": ("departure", "sourceIcao", "source", "fromIcao", "departureAirport", "srcIcao"),
    "arrivalIcao": ("arrival", "destinationIcao", "destination", "toIcao", "arrivalAirport", "dstIcao"),
    "departureName": ("sourceName", "fromName", "departureAirportName"),
    "arrivalName": ("destinationName", "toName", "arrivalAirportName"),
    "departureCategory": ("sourceCategory", "fromCategory", "depCategory"),
    "arrivalCategory": ("destinationCategory", "toCategory", "flightCategory", "category"),
    "departureTime": ("sourceTime", "departureObservationTime"),
    "arrivalTime": ("destinationTime", "arrivalObservationTime"),
    "observationTime": ("resultTime", "time", "observedAt"),
    "temperatureCelsius": ("temperature", "temp", "tempC"),
    "windSpeedKnots": ("wind", "windSpeed", "windKnots"),
    "distanceKm": ("distance", "distanceKilometers"),
    "score": ("affectedAirports", "weatherScore", "affectedCount"),
    "visibilityRaw": ("visibility", "rawVisibility"),
    "visibilityMinimumMiles": ("visibilityMinimum", "visibilityLowerBoundMiles"),
    "visibilityIsLowerBound": ("isLowerBound", "visibilityHasPlus"),
}
NUMBERS = {"temperatureCelsius", "windSpeedKnots", "distanceKm", "score"}


def key_name(value):
    return re.sub(r"[^a-z0-9]", "", value.lower())


def lexical(cell):
    return cell.get("value") if isinstance(cell, dict) else cell


def column_map(columns, explicit):
    result = {}
    for role, aliases in ALIASES.items():
        if role in explicit:
            matches = [c for c in columns if c == explicit[role]]
        else:
            candidates = {key_name(c) for c in (role, *aliases)}
            matches = [c for c in columns if key_name(c) in candidates]
        if len(matches) == 1:
            result[role] = matches[0]
    return result


def canonical_value(role, value):
    if value is None:
        return None
    if role.endswith("Icao"):
        value = value.removeprefix("http://example.org/aviation/airport/")
        if not re.fullmatch("[A-Z]{4}", value):
            raise ValueError(f"Airport identity not recognisable as ICAO or airport IRI: {value}")
    if role in NUMBERS:
        return Decimal(value)
    if role.endswith("Time"):
        return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat()
    return value


def visibility(raw):
    match = re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)(\+)?", raw or "")
    if not match:
        raise ValueError("Missing or unrecognised visibility; lower-bound semantics cannot be assessed")
    return Decimal(match[1]), bool(match[2])


def canonical_rows(result, roles, mapping):
    rows = []
    for row in result["rows"]:
        canonical = {}
        for role in roles:
            if role == "visibilityRaw" and role not in mapping:
                number = lexical(row[mapping["visibilityMinimumMiles"]])
                bound = lexical(row[mapping["visibilityIsLowerBound"]])
                if bound not in {"true", "false", "1", "0"}:
                    raise ValueError("Ambiguous lower-bound flag")
                value = visibility(number + ("+" if bound in {"true", "1"} else ""))
            else:
                value = lexical(row[mapping[role]])
                value = visibility(value) if role == "visibilityRaw" else canonical_value(role, value)
            canonical[role] = value
        rows.append(canonical)
    return rows


def compare(case_id, reference, generated, explicit=None):
    if reference.get("status") != "ok":
        return {"status": "reference_error", "error": reference.get("error")}
    if generated.get("status") != "ok":
        return {"status": "not_executable", "engine_status": generated.get("status"), "error": generated.get("error"),
                "failure_stage": generated.get("failure_stage", "execution_error")}
    roles = [c for c in reference["columns"] if c not in {"visibilityMinimumMiles", "visibilityIsLowerBound"}]
    mapping = column_map(generated["columns"], explicit or {})
    missing_columns = [c for c in roles if c not in mapping and not (
        c == "visibilityRaw" and {"visibilityMinimumMiles", "visibilityIsLowerBound"} <= mapping.keys())]
    summary = {"reference_rows": reference["row_count"], "generated_rows": generated["row_count"],
               "same_row_count": reference["row_count"] == generated["row_count"], "column_mapping": mapping}
    used_roles = set(roles)
    if "visibilityRaw" in roles and "visibilityRaw" not in mapping:
        used_roles.update(("visibilityMinimumMiles", "visibilityIsLowerBound"))
    unreviewed = {role: column for role, column in mapping.items()
                  if role in used_roles and column != role and role not in (explicit or {})}
    shared_columns = len(set(mapping.values())) != len(mapping)
    if missing_columns or unreviewed or shared_columns:
        return dict(summary, status="manual_review", missing_columns=missing_columns,
                    unreviewed_aliases=unreviewed, shared_output_columns=shared_columns,
                    note="Missing/ambiguous roles or unreviewed aliases. Inspect the query before supplying an explicit mapping. Equal counts are not proof.")
    summary["comparison_basis"] = "reviewed_column_mapping" if any(
        role in used_roles and column != role for role, column in mapping.items()) else "matching_variable_names"
    try:
        actual = canonical_rows(generated, roles, mapping)
        wanted = canonical_rows(reference, roles, {c: c for c in roles})
        keys = ["arrivalIcao"] if case_id == "q2" else ["departureIcao", "arrivalIcao"]
        def keyed(rows):
            return {tuple(row[k] for k in keys): row for row in rows}
        a, b = keyed(actual), keyed(wanted)
        duplicates = len(actual) - len(a)
        missing, extra = b.keys() - a.keys(), a.keys() - b.keys()
        mismatches = [k for k in a.keys() & b.keys() if a[k] != b[k]]
        sorted_ok = True
        if case_id == "q4":
            ranking = [(-r["score"], -r["distanceKm"]) for r in actual]
            sorted_ok = ranking == sorted(ranking)  # Order within equal score/distance ties is irrelevant.
        summary.update(business_duplicates=duplicates, missing_keys=len(missing), extra_keys=len(extra),
                       mismatched_rows=len(mismatches), requested_sort_correct=sorted_ok,
                       mismatch_examples=[list(k) for k in mismatches[:3]])
        summary["status"] = "equivalent_on_snapshot" if not (duplicates or missing or extra or mismatches) and sorted_ok else "semantic_mismatch"
        summary["scope"] = "Result equivalence on this fixed snapshot, not proof on all possible datasets"
        return summary
    except (ValueError, InvalidOperation, TypeError, KeyError) as exc:
        return dict(summary, status="manual_review", error=str(exc))
