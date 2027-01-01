import unittest
from pathlib import Path

from utils.dbt import validate_tests


class DbtChecks(unittest.TestCase):
    def setUp(self):
        tests = Path(__file__).resolve().parents[2] / "dbt" / "tests"
        self.nodes = {f"test.yellow.{path.stem}": {} for path in tests.glob("*.sql")}
        for i in range(21):
            self.nodes[f"test.yellow.column_{i}"] = {"column_name": f"column_{i}"}

    def passing_results(self):
        return [{"unique_id": key, "status": "pass"} for key in self.nodes]

    def test_complete_suite_and_extra_test(self):
        count = len(self.nodes)
        self.assertEqual(validate_tests(self.nodes, self.passing_results()), count)
        self.nodes["test.yellow.extra"] = {}
        self.assertEqual(validate_tests(self.nodes, self.passing_results()), count + 1)

    def test_required_file_missing_from_both_artifacts(self):
        for name in ("source_balance", "trip_contract", "zone_coverage", "reference_integrity"):
            with self.subTest(name=name):
                key = f"test.yellow.{name}"
                del self.nodes[key]
                with self.assertRaisesRegex(ValueError, name):
                    validate_tests(self.nodes, self.passing_results())
                self.nodes[key] = {}

    def test_extra_sql_test_cannot_replace_column_test(self):
        del self.nodes["test.yellow.column_0"]
        self.nodes["test.yellow.extra"] = {}
        with self.assertRaisesRegex(ValueError, "column tests"):
            validate_tests(self.nodes, self.passing_results())

    def test_missing_failed_or_duplicate_result(self):
        results = self.passing_results()
        with self.assertRaises(ValueError):
            validate_tests(self.nodes, results[:-1])
        with self.assertRaises(ValueError):
            validate_tests(self.nodes, results + results[:1])
        results[0]["status"] = "fail"
        with self.assertRaises(ValueError):
            validate_tests(self.nodes, results)


if __name__ == "__main__":
    unittest.main(verbosity=2)
