import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class DegreeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        (self.data / "scores.csv").write_text("header\nPrevious,120,60,1\n")
        (self.data / "year3.csv").write_text(
            "header\nCOM3610 Dissertation,40,Not graded,1\nOther,80,Not graded,1\n"
        )

    def cli(self, *args):
        return subprocess.check_output(
            [sys.executable, "-B", Path(__file__).with_name("main.py").resolve(), *args],
            cwd=self.root, text=True, stderr=subprocess.STDOUT,
        )

    def test_ungraded_year_preserves_previous_average(self):
        output = self.cli("list")
        self.assertIn("Year 2: 60.00%", output)
        self.assertIn("Dissertation (40 credits) - Not graded | 33.33%", output)
        self.assertIn("No marks recorded", output)
        self.assertIn("Exact target (70% overall) — remaining work: 74.99%", self.cli("--target=70"))

    def test_partial_assessment_and_zero_mark(self):
        self.cli("add", "--name=com3610", "--credits=40", "--grades=90", "--weights=0.5,0.5")
        self.assertIn("Projected degree at this average: 80.0%", self.cli("list"))
        self.assertIn("remaining work: 71.99%", self.cli("--target=70"))
        self.cli("add", "--name=Other", "--credits=80", "--grades=0")
        self.assertIn("Year 3 average so far: 18.00%", self.cli("list"))

    def test_completed_year_weights_credits_and_years(self):
        self.cli("add", "--name=COM3610", "--credits=40", "--grades=90")
        self.cli("add", "--name=Other", "--credits=80", "--grades=60")
        output = self.cli("list")
        self.assertIn("Year 3 average so far: 70.00%", output)
        self.assertIn("Projected degree at this average: 66.7%", output)
        self.assertIn("No credits remaining", self.cli("--target=70"))

    def test_single_year(self):
        (self.data / "year3.csv").unlink()
        self.assertIn("Total grade: 60.00%", self.cli("list"))

    def test_targets_show_both_routes_and_ignore_partial_modules(self):
        self.cli("add", "--name=com3610", "--credits=40", "--grades=95", "--weights=0.8,0.2")
        first = self.cli("--target=70")
        self.assertIn("First standard (69.5% overall)", first)
        self.assertIn("First borderline (68% overall)", first)
        self.assertIn("120 more credits needed", first)
        self.assertIn("credit requirement met", self.cli("--target=60"))
        self.assertNotIn("borderline", self.cli("--target=65"))

    def test_borderline_requires_half_of_all_credits_and_the_mean(self):
        for mark, other, expected in [
            (70, 58, "First (borderline uplift)"),
            (70, 57, "2:1"),
            (60, 48, "2:1 (borderline uplift)"),
            (50, 38, "2:2 (borderline uplift)"),
        ]:
            with self.subTest(mark=mark, other=other):
                (self.data / "scores.csv").write_text(f"header\nPrevious,120,{other},1\n")
                (self.data / "year3.csv").write_text(f"header\nFinal,120,{mark + 3},1\n")
                self.assertIn(f"Estimated class: {expected} (subject", self.cli("list"))

    def test_ten_credits_short_prevents_uplift(self):
        (self.data / "year3.csv").write_text("header\nA,110,73,1\nB,10,61,1\n")
        output = self.cli("list")
        self.assertIn("68.0%", output)
        self.assertIn("110/120 credits", output)
        self.assertIn("credit requirement unreachable", output)
        self.assertIn("Estimated class: 2:1 (subject", output)

    def test_mean_rounding_allows_standard_first_without_credit_test(self):
        (self.data / "scores.csv").write_text("header\nPrevious,120,69,1\n")
        (self.data / "year3.csv").write_text("header\nA,80,70,1\nB,40,69.1,1\n")
        output = self.cli("list")
        self.assertIn("Projected degree at this average: 69.5%", output)
        self.assertIn("Estimated class: First (subject", output)

    def test_dissertation_counts_once_and_prior_year_credits_carry_over(self):
        (self.data / "scores.csv").write_text("header\nA,30,75,1\nB,90,59,1\n")
        (self.data / "year3.csv").write_text(
            "header\nProject,40,76,1\nA,10,72,1\nB,10,74,1\n"
            "Remaining,60,Not graded,1\n"
        )
        target = self.cli("--target=70")
        self.assertIn("90/120 credits", target)
        self.assertIn("30 more credits needed", target)
        self.assertIn("First borderline (68% overall) — remaining work: 65.99%", target)
        self.assertIn("Estimated class: pending", self.cli("list"))

    def test_header_only_year_is_pending(self):
        for filename in ("year3.csv", "scores.csv"):
            (self.data / filename).write_text("name,credits,grade,weight\n")
            self.assertIn("Estimated class: pending", self.cli("list"))
        self.assertIn("Complete Year 2", self.cli("--target=60"))

    def test_forecast_persists_without_changing_actual_marks_or_targets(self):
        originals = {p: p.read_bytes() for p in self.data.glob("*.csv")}
        actual = self.cli("list")
        target = self.cli("--target=70")
        output = self.cli("predict", "com3610=90", "Other=60")
        self.assertIn("[Predicted] COM3610 Dissertation", output)
        self.assertIn("Year 3 average so far: 70.00%", output)
        self.assertIn("Estimated class: 2:1", self.cli("predict"))
        self.assertIn("No credits remaining", self.cli("predict", "--target=70"))
        self.assertEqual(actual, self.cli("list"))
        self.assertEqual(target, self.cli("--target=70"))
        self.assertEqual(originals, {p: p.read_bytes() for p in originals})

    def test_update_remove_and_clear_predictions(self):
        self.cli("predict", "COM3610 Dissertation=0", "Other=70")
        self.cli("predict", "COM3610=80")
        output = self.cli("predict", "--clear", "Other", "--target=70")
        self.assertIn("40/120 credits", output)
        self.assertIn("Predicted: COM3610 Dissertation 80%", output)
        self.cli("predict", "--clear-all")
        self.assertIn("No active predictions", self.cli("predict"))

    def test_partial_marks_constrain_forecast_and_completed_marks_override_it(self):
        self.cli("add", "--name=COM3610", "--credits=40", "--grades=80", "--weights=0.5,0.5")
        self.cli("predict", "COM3610=90")
        for invalid in ["COM3610=91", "Other=-1", "Other=nan", "Unknown=75", "Other=abc"]:
            with self.assertRaises(subprocess.CalledProcessError):
                self.cli("predict", "COM3610=70", invalid)
        self.assertIn("Predicted: COM3610 Dissertation 90%", self.cli("predict"))
        self.cli("add", "--name=COM3610", "--credits=40", "--grades=55")
        self.assertIn("Year 3 average so far: 55.00%", self.cli("predict"))
        with self.assertRaises(subprocess.CalledProcessError):
            self.cli("predict", "COM3610=90")
