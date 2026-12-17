import json
import os
import tempfile
import unittest
from dataclasses import fields
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from coldcase.archive import ages, parse, read_bytes
from coldcase.assist import select, run as assist
from coldcase.rank import Facts, compare, flag
from coldcase.research import extract_dates, mention, monitor, research
from coldcase.sources import read_source
from coldcase.study import ROOT, evaluate, labels, score_pool, summarize
from coldcase.view import render

DAY = date(2001, 2, 5)
A = Facts(DAY, 0, 0, "M", 22, 22)
EXAMPLE = ROOT / "example/manifest.json"


class Comparator(unittest.TestCase):
    def test_no_identifying_features(self):
        self.assertEqual({f.name for f in fields(Facts)},
                         {"day","latitude","longitude","sex","low","high"})

    def test_time_direction(self):
        before = Facts(DAY-timedelta(days=2), 0, 0)
        self.assertIsNone(compare(A, before))
        self.assertEqual(score_pool(A, {"x": before}), {})
        self.assertIn("x", score_pool(A, {"x": before}, True))

    def test_validation(self):
        for lat in (-91, 91, float("nan")):
            with self.assertRaises(ValueError):
                Facts(DAY, lat, 0)
        with self.assertRaises(ValueError):
            Facts(DAY, 0, 0, "F", 30, 10)

    def test_missing_fields(self):
        unknown = compare(A, Facts(DAY, 0, 0))
        self.assertFalse(flag(unknown, 0))
        self.assertFalse(unknown.ages_known)
        self.assertEqual(ages("12, 13, 14"), (12, 14))
        self.assertEqual(ages("Unknown"), (0,120))
        self.assertEqual(ages(0), (0,0))

    def test_age_elapsed(self):
        older = Facts(DAY + timedelta(days=3000), 0, 0, "M", 30, 32)
        self.assertEqual(compare(A, older).age_gap, 0)
        self.assertEqual(compare(A, Facts(DAY,0,0,"M",30,32)).age_gap,8)

    def test_antimeridian(self):
        d = compare(Facts(DAY, 0, 179.9), Facts(DAY,0,-179.9))
        self.assertAlmostEqual(d.km, 22.24, places=1)

    def test_ties_and_controls(self):
        same = compare(A, A)
        result = evaluate({"a": same, "b": same}, "a")
        self.assertEqual(result["rank"], 2)
        self.assertFalse(result["true_flag"])
        self.assertTrue(result["withheld_flag"])
        self.assertTrue(evaluate({"a": same}, "b")["wrong_flag"])
        self.assertEqual(summarize([evaluate({}, "b")])["top5"], 0)

    def test_conflict(self):
        c = compare(A, Facts(DAY,0,0,"F",22,22))
        self.assertEqual(c.sex, "conflict")
        self.assertFalse(flag(c, -30))


class Imports(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(len(labels(ROOT/"study/pilot.csv")),3)
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"bad.csv"
            p.write_text("missing,found,submitted,confirmed,source\nM,U,2020-05,2021-06,https://example.org\n")
            with self.assertRaises(ValueError):
                labels(p)
            with self.assertRaises(ValueError):
                read_bytes(p)

    def test_filter(self):
        row = {"Case Number":"A", "Date Modified":"01/01/2019", "DLC":"05/12/2018",
               "Missing Age":"22","Sex":"M","First Name":"EXCLUDED"}
        feature = {"geometry":{"coordinates":[1,2]},"properties":{"missing":[row],
                   "unidentified":[]}}
        pools, counts = parse([feature])
        self.assertNotIn("EXCLUDED", str(pools))
        self.assertEqual(counts["missing_valid"],1)
        with self.assertRaises(ValueError):
            parse([feature,feature])
        row["Date Modified"]="01/01/2021"
        self.assertEqual(parse([feature])[1]["missing_future"], 1)

    def test_io_limits(self):
        with self.assertRaises(ValueError):
            read_source(ROOT/"example", {"file":"../study/pilot.csv"})
        with self.assertRaises(ValueError):
            read_source(ROOT, {"url":"https://example.org"})
        with self.assertRaises(ValueError):
            read_source(ROOT, {"url":"http://example.org"}, True)
        with self.assertRaises(ValueError):
            read_source(ROOT, {"file":"example/state.csv","sha256":"bad"})

    def test_compare_demo(self):
        r = research(EXAMPLE)
        q = r["reviews"][0]
        self.assertEqual(q["excluded_chronology"],1)
        self.assertEqual(q["candidates"][0]["id"], "SAMPLE-U1")
        self.assertEqual(q["evidence"]["disputed_fields"],["Last sighting"])
        self.assertEqual(q["evidence"]["coverage"][0]["days_from_event"],10)
        self.assertEqual(r["agency_context"][0]["rows"],2)
        self.assertEqual(r["passages"][0]["results"][0]["ref"],"COURT")
        self.assertIn("possible spelling variant",render(r))
        self.assertNotIn("Rowan Example",str([s["id"] for s in q["candidates"]]))

    def test_text(self):
        rows = list(extract_dates("Jan 1, 1999 2004-02-29 02/31/2000"))
        self.assertEqual(len(rows),2)
        self.assertIsNone(mention("MP112", "MP11", []))
        self.assertEqual(mention("test MP11.", "MP11", []),"identifier")

    def test_oversight(self):
        r = research(ROOT/"example/oversight.json")
        self.assertFalse(r["reviews"])
        r["subjects"][0]["title"] = "<script>alert(1)</script>"
        self.assertNotIn("<script>",render(r))
        self.assertIn("Sources disagree",render(r))

    def test_private_permissions_and_preservation(self):
        with tempfile.TemporaryDirectory() as folder:
            monitor(EXAMPLE, folder)
            p = Path(folder)/"review.json"
            if os.name=="posix":
                self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            before = p.read_bytes()
            with self.assertRaises(FileNotFoundError):
                monitor(Path(folder)/"absent.json", folder)
            self.assertEqual(before, p.read_bytes())
            with self.assertRaises(ValueError):
                monitor(EXAMPLE, folder, 50, True)

    def test_model_limits(self):
        p = [{"ref":"A","offset":8,"passage":"Verbatim from A"}]
        self.assertEqual(select(p, '{"0":"timeline"}')[0]["passage"], p[0]["passage"])
        for bad in ('{"0":"invented"}','{"9":"timeline"}','[]','not JSON'):
            with self.assertRaises(ValueError):
                select(p,bad)

    @patch("coldcase.assist.subprocess.run")
    def test_model_stub(self, call):
        call.return_value.stdout = '{"0":"timeline"}'
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder)/"stub.gguf"
            model.touch()
            result = assist(research(EXAMPLE), model)
            self.assertEqual(result["items"][0]["state"], "unverified")
            self.assertIn("--offline",call.call_args.args[0])
            self.assertNotIn("Rowan",str(call.call_args.args[0]))


if __name__ == "__main__":
    unittest.main()
