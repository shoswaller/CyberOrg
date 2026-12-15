import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from gps_report.quality import classify, summarize
from gps_report.reader import read_rows


ROOT = Path(__file__).resolve().parents[1]
HEADER = "fix,satellites,hdop\n"


class QualityTests(unittest.TestCase):
    def test_thresholds_and_invalid_fields(self):
        valid = {"fix": " 1 ", "satellites": "6", "hdop": "2.0"}
        self.assertEqual(classify(valid), "good")
        self.assertEqual(classify({}), "invalid")
        for field, value, expected in [
            ("satellites", "5", "weak"),
            ("hdop", "2.01", "weak"),
            ("fix", "0", "invalid"),
            ("satellites", "-1", "invalid"),
            ("satellites", "6.5", "invalid"),
            ("hdop", "-0.1", "invalid"),
            ("hdop", "NaN", "invalid"),
            ("hdop", "inf", "invalid"),
            ("hdop", "", "invalid"),
            ("hdop", None, "invalid"),
        ]:
            with self.subTest(field=field, value=value):
                self.assertEqual(classify(valid | {field: value}), expected)

    def test_percentage_includes_invalid_rows(self):
        rows = ({"fix": "1", "satellites": "7", "hdop": h} for h in ["1", "3", ""])
        self.assertEqual(summarize(rows), {
            "total": 3, "good": 1, "weak": 1, "invalid": 1, "good_rate_pct": 33.33
        })


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "track.csv"

    def test_bom_blank_line_and_missing_value(self):
        self.path.write_text(HEADER + "\n1,6,2\n1,7\n", encoding="utf-8-sig")
        rows = list(read_rows(str(self.path)))
        self.assertEqual([classify(row) for row in rows], ["good", "invalid"])

    def test_header_only(self):
        self.path.write_text(HEADER, encoding="utf-8")
        self.assertEqual(summarize(read_rows(self.path)), {
            "total": 0, "good": 0, "weak": 0, "invalid": 0, "good_rate_pct": 0.0
        })

    def test_bad_headers(self):
        for content in ["", "fix,hdop\n", "satellites,hdop\n", "fix,satellites\n"]:
            with self.subTest(content=content):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    list(read_rows(self.path))

    @staticmethod
    def run_cli(*args):
        return subprocess.run(
            [sys.executable, "-B", "-m", "gps_report", *args],
            cwd=ROOT, capture_output=True, timeout=30,
        )

    def test_sample_text(self):
        for options in [(), ("--format", "text")]:
            with self.subTest(options=options):
                result = self.run_cli("data/track.csv", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout.strip(),
                    b"total=8 good=4 weak=2 invalid=2 good_rate_pct=50.00",
                )

    def test_sample_json(self):
        result = self.run_cli("data/track.csv", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "total": 8, "good": 4, "weak": 2, "invalid": 2, "good_rate_pct": 50.0
        })

    def test_cli_input_errors(self):
        for content in [None, b"fix,hdop\n", b"\xff"]:
            with self.subTest(content=content):
                if content is not None:
                    self.path.write_bytes(content)
                result = self.run_cli(self.path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr.strip())
                self.assertNotIn(b"Traceback", result.stderr)
