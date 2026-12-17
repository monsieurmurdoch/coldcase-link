import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from coldcase.coverage_audit import extract
from coldcase.expanded import DIR, fingerprint, name_key, name_test, retrieval, roster, sha, wilson
from coldcase.rank import Comparison
from coldcase.study import evaluate


class ExpandedStudy(unittest.TestCase):
    def test_rosters(self):
        manifest = roster("cohort")
        paired = [r for r in manifest if r["partner"]]
        controls = [r for r in manifest if not r["partner"]]
        self.assertEqual((len(paired), len(controls)), (31, 69))
        for rows, field in [(paired, "query"), (controls, "query"), (roster("coverage"), "recovery")]:
            keys = [r[field] for r in rows]
            self.assertEqual(keys, sorted(set(keys)))
        self.assertTrue(all(int(r["year"]) >= 2021 for r in controls))
        self.assertNotEqual(fingerprint("demo"), fingerprint("demo", True))

    def test_manifest_tamper(self):
        with tempfile.TemporaryDirectory() as td, patch("coldcase.expanded.DIR", Path(td)):
            (Path(td)/"cohort.csv").write_bytes((DIR/"cohort.csv").read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError, "changed label"):
                roster("cohort")

    def test_coverage_uses_exact_tokens(self):
        self.assertEqual(name_key("Joël Taylor Winters, Jr."), ("joel", "winters"))
        self.assertEqual(name_key("Kai O'Brien"), ("kai", "brien"))
        self.assertIsNone(name_key("Kai"))
        self.assertNotEqual(name_key("Mia Ward"), name_key("Amelia Ward"))

    def test_coverage_collisions_and_ties(self):
        row = {"key": "demo", "recovery": "x", "published_name": sha("name/x/kai/river")}
        index = {("kai", "river"): ["a", "b"], ("kai", "brook"): ["c"]}
        score = Comparison(90, 1, 2, 0, "consistent", True)
        result = name_test({"b": score, "c": score}, index, row)
        self.assertEqual(result, {"key": "demo", "literal_count": 2,
                                  "eligible_literal_count": 1, "rank": 2, "baseline_rank": 2})
        self.assertIsNone(name_test({"c": score}, index, row)["rank"])
        self.assertIsNone(name_test({}, {}, row)["rank"])

    def test_register_screen(self):
        s = "1UMZZ discovered on May 19, 2019 in Town, State has been identified as Pat Doe."
        self.assertEqual(extract("1UMZZ", s)[1], ("pat", "doe"))
        for bad in [s.replace("19,", "20,"), s.replace("Pat Doe", "Pat Doe of Town"),
                    s.replace("Pat Doe", "an unknown person"), s.replace("2019", "2023")]:
            self.assertIsNone(extract("1UMZZ", bad))

    def test_chronology_miss_counts_and_wrong_flag(self):
        wrong = Comparison(84, 1, 2, 0, "consistent", True)
        rows = [evaluate({"a": wrong}, answer) for answer in ("a", "missing")]
        stats = retrieval(rows)
        self.assertEqual(stats["full"]["top5"]["denominator"], 2)
        self.assertEqual(stats["full"]["mrr"], .5)
        self.assertEqual(stats["ineligible"], 1)
        for k in ("true_flag", "wrong_flag", "withheld_flag"):
            self.assertEqual(stats[k]["count"], 1)

    def test_wilson(self):
        self.assertEqual(wilson(0, 1), [0, .7935])
        self.assertEqual(wilson(1, 1), [.2065, 1])
        for args in [(0, 0), (-1, 1), (3, 2)]:
            with self.assertRaises(ValueError):
                wilson(*args)

    def test_published_rows(self):
        result = json.loads((DIR/"results.json").read_text())
        rows = result["rows"]
        for group, summary in [("forward", "pairs"), ("reverse", "reverse")]:
            self.assertEqual(retrieval(rows[group]), result[summary])
            self.assertEqual(len(rows[group]), 31)
            self.assertEqual([r["key"] for r in rows[group]], [r["key"] for r in roster("cohort")[:31]])
        self.assertEqual(len(rows["controls"]), 69)
        self.assertEqual(len(rows["coverage"]), 100)
        for cases in rows.values():
            for row in cases:
                self.assertFalse(set(row).intersection({"mp", "up", "name", "candidate", "url"}))
