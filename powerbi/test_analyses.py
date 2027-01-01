import unittest
from unittest.mock import patch

import analyses
import model
from check_release import contents


class MissingCodeTests(unittest.TestCase):
    def test_provider_labels_keep_historical_names(self):
        trip = dict(hour="12", borough="Queens", trips="1", net="10.00")
        sources = {
            "History": [dict(trip, day="2018-05-16", provider="2")],
            "Provider": [
                dict(trip, day="2024-05-16", provider="2", valid_from="2023-01-01"),
                dict(trip, day="2025-05-16", provider="2", valid_from="2025-01-01"),
                dict(trip, day="2025-05-16", provider="", valid_from=""),
            ],
        }
        with patch.object(analyses, "records", sources.get), patch.object(model, "tables", []):
            analyses.companies()
            labels = [row["Company"] for row in contents(model.tables[0])]
        self.assertEqual(labels, ["VTS", "Mã 2", "Curb", "Thiếu mã"])

    def test_missing_payment_is_distinct_from_flex_fare_and_unknown(self):
        trip = dict(
            month="2025-05-01", borough="Queens", party="Solo", rate="1", band="3",
            trips="1", moving="1", speeds="10", cards="0", ratios="", stable="0", filtered="", net="10.00",
        )
        rows = [dict(trip, method=code) for code in ("", "0", "1", "5")]
        with patch.object(analyses, "records", return_value=rows), patch.object(model, "tables", []):
            analyses.riders()
            labels = [row["Method"] for row in contents(model.tables[0])]
        self.assertEqual(labels, ["Thiếu mã", "Flex Fare", "Thẻ", "Chưa rõ"])


if __name__ == "__main__":
    unittest.main()
