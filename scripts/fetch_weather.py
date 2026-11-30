import csv
import gzip
import io
import json
from datetime import datetime, timezone
from pathlib import Path
import requests

WEATHER_URL = "https://aviationweather.gov/data/cache/metars.cache.csv.gz"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
AIRPORTS_FILE = PROJECT_ROOT / "data" / "airports" / "airports.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "weather" / "metar.json"
ALLOWED_AIRPORT_TYPES = {"large_airport", "medium_airport", "small_airport"}

NUMERIC_FIELDS = {
    "latitude",
    "longitude",
    "temp_c",
    "dewpoint_c",
    "wind_dir_degrees",
    "wind_speed_kt",
    "wind_gust_kt",
    "altim_in_hg",
    "sea_level_pressure_mb",
    "cloud_base_ft_agl",
    "three_hr_pressure_tendency_mb",
    "maxT_c",
    "minT_c",
    "maxT24hr_c",
    "minT24hr_c",
    "precip_in",
    "pcp3hr_in",
    "pcp6hr_in",
    "pcp24hr_in",
    "snow_in",
    "vert_vis_ft",
    "elevation_m",
}

def load_airport_codes():
    with AIRPORTS_FILE.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if "type" not in (reader.fieldnames or []):
            raise ValueError("Airport type column not found.")
        code_columns = [
            col
            for col in ("icao_code", "gps_code", "ident")
            if col in reader.fieldnames
        ]

        if not code_columns:
            raise ValueError("No airport identifier column found.")
        airport_codes = set()
        for airport in reader:
            airport_type = (airport.get("type") or "").strip().lower()
            if airport_type not in ALLOWED_AIRPORT_TYPES:
                continue
            for column in code_columns:
                code = (airport.get(column) or "").strip().upper()
                if len(code) == 4 and code.isalpha():
                    airport_codes.add(code)
                    break
    print(f"Eligible airport codes: {len(airport_codes)}")
    return airport_codes

def fetch_weather():
    print("Downloading worldwide METAR observations...")
    response = requests.get(WEATHER_URL, headers={"User-Agent": "AirportWeatherRML/1.0 (academic project)"},timeout=60)
    response.raise_for_status()
    csv_content = gzip.decompress(response.content).decode("utf-8-sig")
    lines = csv_content.splitlines()
    header_index = next(
        (
            index
            for index, line in enumerate(lines)
            if "station_id" in line and "raw_text" in line
        ),
        None,
    )
    if header_index is None:
        raise ValueError("METAR CSV header not found.")
    reader = csv.DictReader(io.StringIO("\n".join(lines[header_index:])))
    observations = list(reader)
    print(f"Downloaded observations: {len(observations)}")
    return observations

def filter_weather(observations, airport_codes):
    filtered = [
        observation
        for observation in observations
        if (observation.get("station_id") or "")
        .strip()
        .upper() in airport_codes
    ]
    print(f"Matching observations: {len(filtered)}")
    return filtered

def clean_numeric_value(value):
    if value is None:
        return None
    value = str(value).strip()
    if not value or value.lower() in {"null", "nan", "none"}:
        return None
    try:
        return float(value)
    except ValueError:
        return None

def clean_weather(observations):
    cleaned = []
    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    for observation in observations:
        cleaned_observation = {}
        for key, value in observation.items():
            if value is None:
                cleaned_observation[key] = None
                continue
            value = str(value).strip()
            if not value or value.lower() in {"null", "nan", "none"}:
                cleaned_observation[key] = None
                continue
            if key == "station_id":
                cleaned_observation[key] = value.upper()
            elif key in NUMERIC_FIELDS:
                cleaned_observation[key] = (clean_numeric_value(value))
            else:
                cleaned_observation[key] = value
        cleaned_observation["fetched_at"] = fetched_at
        cleaned.append(cleaned_observation)
    print(f"Cleaned observations: {len(cleaned)}")
    return cleaned

def save_weather(observations):
    OUTPUT_FILE.parent.mkdir(
        parents=True, exist_ok=True
    )
    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(observations, file, indent=2, ensure_ascii=False, allow_nan=False)
    print(f"Weather data saved to: {OUTPUT_FILE}")

def main():
    airport_codes = load_airport_codes()
    observations = fetch_weather()
    filtered_observations = filter_weather(
        observations, airport_codes
    )
    if not filtered_observations:
        raise RuntimeError(
            "No matching weather observations found."
        )

    cleaned_observations = clean_weather(
        filtered_observations
    )
    save_weather(cleaned_observations)
    unique_stations = {
        observation["station_id"]
        for observation in cleaned_observations
    }
    print(f"Unique matched stations: {len(unique_stations)}")

if __name__ == "__main__":
    main()
