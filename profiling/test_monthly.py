from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

if __package__:
    from . import monthly
else:
    import monthly


CONTENT = b"PAR1" + b"test" + (4).to_bytes(4, "little") + b"PAR1"
DIGEST = sha256(CONTENT).hexdigest()
URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2026-01.parquet"


def response(content=CONTENT, length=len(CONTENT)):
    stream = BytesIO(content)
    stream.headers = {"Content-Length": str(length)}
    stream.status = 200
    return stream


class MonthlyDownloadTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)
        self.target = self.directory / "yellow_tripdata_2026-01.parquet"
        network = patch("urllib.request.urlopen")
        self.get = network.start()
        self.addCleanup(network.stop)
        delay = patch("time.sleep")
        delay.start()
        self.addCleanup(delay.stop)

    def test_valid_file_published_once(self):
        self.get.return_value = response()
        for _ in range(2):
            path = monthly.ensure_month("2026-01", self.directory, DIGEST)
            self.assertEqual(path, self.target)
            self.assertEqual(path.read_bytes(), CONTENT)
        self.get.assert_called_once_with(URL, timeout=60)
        self.assertEqual(list(self.directory.iterdir()), [self.target])

    def test_existing_file_with_wrong_checksum_is_preserved(self):
        self.target.write_bytes(CONTENT)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            monthly.ensure_month("2026-01", self.directory, "0" * 64)
        self.get.assert_not_called()
        self.assertEqual(self.target.read_bytes(), CONTENT)

    def test_missing_month_and_forbidden_are_distinct(self):
        for code, exception in [(404, FileNotFoundError), (403, HTTPError)]:
            self.get.side_effect = HTTPError(URL, code, "Unavailable", {}, None)
            with self.assertRaises(exception):
                monthly.ensure_month("2026-01", self.directory)
        self.assertEqual(self.get.call_count, 2)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_temporary_network_failure(self):
        self.get.side_effect = [TimeoutError(), HTTPError(URL, 503, "Busy", {}, None), response()]
        self.assertEqual(monthly.ensure_month("2026-01", self.directory), self.target)
        self.assertEqual(self.get.call_count, 3)

    def test_repeated_short_download_never_published(self):
        self.get.side_effect = [response(CONTENT[:-2]) for _ in range(3)]
        with self.assertRaises(ConnectionError):
            monthly.ensure_month("2026-01", self.directory)
        self.assertEqual(self.get.call_count, 3)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_bad_signature_or_checksum_never_published(self):
        for content, expected in [(b"x" * len(CONTENT), None), (CONTENT, "0" * 64)]:
            self.get.return_value = response(content)
            with self.assertRaises(ValueError):
                monthly.ensure_month("2026-01", self.directory, expected)
            self.assertEqual(list(self.directory.iterdir()), [])

    def test_file_added_while_downloading_is_not_overwritten(self):
        def concurrent_download(*args, **kwargs):
            self.target.write_bytes(b"other version")
            return response()

        self.get.side_effect = concurrent_download
        with self.assertRaises(FileExistsError):
            monthly.ensure_month("2026-01", self.directory)
        self.assertEqual(self.target.read_bytes(), b"other version")

    def test_invalid_month_rejected_before_network(self):
        for month in ["2025-13", "2026-00", "2026-1", "../2026-01"]:
            with self.assertRaises(ValueError):
                monthly.ensure_month(month, self.directory)
        self.get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
