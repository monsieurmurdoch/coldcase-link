import json
import unittest
from pathlib import Path

from coldcase.death_review import audit, render_case, time_check


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads((Path(__file__).resolve().parents[1] /
                               "example/series.json").read_text())[0]

    def test_outcomes_do_not_determine_manner(self):
        for event in ["acquittal", "no contest", "grand jury", "inquest"]:
            self.case["proceeding"] = event
            out = audit([self.case])
            self.assertEqual(out["record"], {"uncertain": 1})
            self.assertNotIn(self.case["name"], json.dumps(out))
            self.assertNotIn("example.org", json.dumps(out))

    def test_invalid_sources(self):
        for n in (0, 3, -1, True):
            self.case["notes"]["counter"][1] = [n]
            with self.assertRaises(ValueError):
                audit([self.case])
        self.case["notes"]["counter"][1] = [2]
        self.case["sources"][1][1] = "javascript:alert()"
        with self.assertRaises(ValueError):
            audit([self.case])

    def test_duplicate_doc(self):
        self.case["sources"][2][1] = self.case["sources"][1][1] + "#page=5"
        with self.assertRaises(ValueError):
            audit([self.case])

    def test_limits(self):
        for field, value in [("initial", "police opinion"), ("year", 1979), ("year", 2025),
                             ("population", 25000), ("population", 0), ("geography", "unknown")]:
            with self.assertRaises(ValueError):
                audit([dict(self.case, **{field: value})])
        with self.assertRaises(ValueError):
            audit([self.case, self.case])
        del self.case["notes"]["counter"]
        with self.assertRaises(ValueError):
            audit([self.case])

    def test_escape(self):
        self.case["name"] = "<script>"
        self.case["notes"]["assessment"][0] = 'x<a>z'
        html = render_case(self.case)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("x<a>", html)

    def test_clocks(self):
        out = time_check(["10:15", "11:30"], 112, "11:10")
        self.assertEqual(out, {"approximate_local": ["10:13", "11:28"],
                               "minutes_between": 75, "logged_inside_interval": True})
        with self.assertRaises(ValueError):
            time_check(["23:00", "01:00"], 0, "23:30")
        self.assertFalse(time_check(["10:00", "11:00"], -90, "10:00")["logged_inside_interval"])
