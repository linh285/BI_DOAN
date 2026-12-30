import unittest
from contextlib import nullcontext
from io import StringIO
from subprocess import CalledProcessError
from unittest.mock import patch

import psycopg2

from data_exporters import publish_month
from data_loaders import start_run
from transformers import test_candidate
from utils.audit import transaction


class FailureTests(unittest.TestCase):
    def test_invalid_period_and_mode(self):
        for month in ("2025-00", "2025-13", "2023/01"):
            with self.assertRaises(ValueError):
                start_run.start_run(month=month)
        with self.assertRaises(ValueError):
            start_run.start_run(month="2026-01", sample="maybe")

    def test_copy_rollback(self):
        with transaction() as cursor:
            cursor.execute("""
                select count(*), sum(total_amount) from staging.yellow_trip
            """)
            before = cursor.fetchone()
            cursor.execute("""
                select bool_and(coalesce((e.details->>'sample')::boolean,false))
                from audit.current_month m
                left join audit.event_log e on e.run_id=m.run_id and e.event_type='registered'
            """)
            self.assertTrue(cursor.fetchone()[0], "Sample warehouse required")
            self.assertTrue(0 < before[0] <= 100000)

        with self.assertRaises(psycopg2.errors.InvalidTextRepresentation):
            with transaction() as cursor:
                cursor.execute("truncate staging.yellow_trip")
                cursor.copy_expert(
                    "copy staging.yellow_trip(file_id) from stdin",
                    StringIO("invalid-integer\n"),
                )
        with transaction() as cursor:
            cursor.execute("select count(*), sum(total_amount) from staging.yellow_trip")
            self.assertEqual(cursor.fetchone(), before)

    def test_dbt_error_sets_balance_failure(self):
        with patch.object(test_candidate, "tracked", return_value=nullcontext()), \
             patch.object(test_candidate, "transaction"), \
             patch.object(test_candidate, "check") as record, \
             patch.object(test_candidate, "dbt", side_effect=CalledProcessError(1, "dbt test")):
            with self.assertRaises(CalledProcessError):
                test_candidate.test_candidate({"job": 1, "skip": False})
            self.assertEqual(record.call_args.args[1:], (1, "balance", 1, 1))

    def test_lost_response(self):
        for state in ("Running", "Published"):
            with patch.object(publish_month, "tracked", return_value=nullcontext()), \
                 patch.object(publish_month, "transaction") as db, \
                 patch.object(publish_month, "dbt", side_effect=CalledProcessError(1, "dbt")) as swap, \
                 patch.object(publish_month, "verify", return_value=True) as verify:
                db.return_value.__enter__.return_value.fetchone.return_value = (state,)
                context = {"job": 1, "skip": False}
                if state == "Published":
                    self.assertEqual(publish_month.publish_month(context), context)
                    verify.assert_called_once_with(1)
                else:
                    with self.assertRaises(CalledProcessError):
                        publish_month.publish_month(context)
                    verify.assert_not_called()
                swap.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
