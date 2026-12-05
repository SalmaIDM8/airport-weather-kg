import csv
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import preprocess_airports as preprocessing


class PreprocessingTests(unittest.TestCase):
    def test_import_does_not_create_output_directory(self):
        spec = importlib.util.spec_from_file_location("preprocessing_import_test", preprocessing.__file__)
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, "mkdir") as mkdir:
            spec.loader.exec_module(module)
        mkdir.assert_not_called()

    def test_na_codes_survive_and_empty_fields_stay_missing(self):
        columns = ["icao_code", "iata_code", "name", "type", "municipality", "iso_country",
                   "continent", "latitude_deg", "longitude_deg", "elevation_ft"]
        airports = [
            [" fyna ", " wdh ", "Windhoek", "large_airport", "", "NA", "AF", -22, 17, 5600],
            ["KAAA", "AAA", "Example", "medium_airport", "Town", "US", "NA", 40, -70, 10],
            ["KBBB", "", "No IATA", "medium_airport", "", "US", "NA", 41, -71, ""],
        ]
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with (directory / "airports.csv").open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(columns)
                writer.writerows(airports)
            with patch.object(preprocessing, "RAW_DIR", directory), \
                 patch.object(preprocessing, "OUT_DIR", directory):
                result = preprocessing.preprocess_airports()
            self.assertEqual(result["icao_code"].tolist(), ["FYNA", "KAAA", "KBBB"])
            self.assertEqual(result.loc[0, "iso_country"], "NA")
            self.assertEqual(result.loc[1, "continent"], "NA")
            self.assertTrue(result["municipality"].isna().iloc[0])
            self.assertTrue(result["elevation_ft"].isna().iloc[2])
            self.assertTrue(result["iata_code"].isna().iloc[2])
            with (directory / "airports.csv").open(encoding="utf-8", newline="") as file:
                saved = list(csv.DictReader(file))
            self.assertEqual(saved[0]["iso_country"], "NA")
            self.assertEqual(saved[2]["iata_code"], "")
            self.assertEqual(saved[2]["elevation_ft"], "")


if __name__ == "__main__":
    unittest.main()
