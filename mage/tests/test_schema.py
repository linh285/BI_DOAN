import unittest

import pandas as pd

from utils.schema_validation import convert_batch, load_contract, validate_schema


class TripSchemaTests(unittest.TestCase):
    def setUp(self):
        self.contract = load_contract()
        self.columns = self.contract["columns"]
        self.actual = {
            rule.get("source", name): rule["accepted_types"][0]
            for name, rule in self.columns.items()
        }

    def test_alias_reordered_columns_and_missing_legacy_fee(self):
        del self.actual["cbd_congestion_fee"]
        self.actual["Airport_fee"] = self.actual.pop("airport_fee")
        self.actual["VendorID"] = "int64"
        mapping = validate_schema(self.actual, self.contract, "2024-12")
        self.assertEqual(mapping["Airport_fee"], "airport_fee")
        self.assertEqual(mapping["VendorID"], "vendor_id")
        self.assertNotIn("cbd_congestion_fee", mapping)
        rows = pd.DataFrame({"source_month": ["2024-12-01"]})
        convert_batch(rows, {"cbd_congestion_fee": self.columns["cbd_congestion_fee"]})
        self.assertTrue(pd.isna(rows["cbd_congestion_fee"][0]))
        with self.assertRaisesRegex(ValueError, "missing cbd_congestion_fee"):
            validate_schema(self.actual, self.contract, "2025-01")

    def test_future_month_keeps_optional_metadata_out_of_staging(self):
        self.actual["request_source"] = "string"
        mapping = validate_schema(self.actual, self.contract, "2026-01")
        self.assertNotIn("request_source", mapping)
        self.assertEqual(set(mapping.values()), set(self.columns))

    def test_conflicting_alias(self):
        self.actual["Airport_fee"] = "double"
        with self.assertRaisesRegex(ValueError, "conflicting columns for airport_fee"):
            validate_schema(self.actual, self.contract, "2025-01")

    def test_all_schema_differences_are_reported(self):
        self.actual["environmental_fee"] = self.actual.pop("total_amount")
        self.actual["trip_distance"] = "string"
        with self.assertRaises(ValueError) as error:
            validate_schema(self.actual, self.contract, "2026-01")
        for name in ("2026-01", "environmental_fee", "total_amount", "trip_distance", "string"):
            self.assertIn(name, str(error.exception))

    def test_approved_integer_strings_preserve_precision_and_nulls(self):
        self.actual["VendorID"] = "string"
        with self.assertRaisesRegex(ValueError, "VendorID"):
            validate_schema(self.actual, self.contract, "2026-01")
        self.columns["vendor_id"]["accepted_types"].append("string")
        validate_schema(self.actual, self.contract, "2026-01")
        rows = pd.DataFrame({"vendor_id": ["9007199254740993", None], "row_ordinal": [1, 2]})
        convert_batch(rows, {"vendor_id": self.columns["vendor_id"]})
        self.assertEqual(rows["vendor_id"][0], 9007199254740993)
        self.assertTrue(pd.isna(rows["vendor_id"][1]))

    def test_invalid_integer_never_truncated(self):
        for value in ("2.5", "ABC", "1_2", "9223372036854775808"):
            with self.subTest(value=value):
                rows = pd.DataFrame({"vendor_id": [value], "row_ordinal": [1]})
                with self.assertRaisesRegex(ValueError, "vendor_id"):
                    convert_batch(rows, {"vendor_id": self.columns["vendor_id"]})

    def test_fractional_passengers_reach_numeric_quality_rule(self):
        rows = pd.DataFrame({"passenger_count": [1.5, None, 0]})
        convert_batch(rows, {"passenger_count": self.columns["passenger_count"]})
        self.assertEqual(rows["passenger_count"][0], 1.5)
        self.assertTrue(pd.isna(rows["passenger_count"][1]))
        self.assertEqual(rows["passenger_count"][2], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
