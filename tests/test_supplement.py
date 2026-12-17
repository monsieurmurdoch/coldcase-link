import json
import unittest
from datetime import date

from coldcase.rank import Facts
from coldcase.study import ROOT
from coldcase.supplement import city_point, latest_contact, metrics, time_check


class SupplementTests(unittest.TestCase):
    def setUp(self):
        self.found = Facts(date(2016, 4, 1), 10, 20, "M", 40, 60)
        self.pool = {"in": Facts(date(2014, 12, 31), 10, 20, "M", 41, 41),
                     "out": Facts(date(2015, 1, 1), 10, 20, "M", 41, 41)}
        self.bound = date(2014, 12, 31)

    def test_date_inclusive_and_full_pool_unchanged(self):
        s = {"in": 0, "out": 1}
        self.assertEqual(latest_contact(s, self.pool, self.bound), {"in": 0})
        self.assertEqual(len(s), 2)

    def test_filtered_partner_is_a_miss(self):
        row = time_check(self.pool, self.found, "out", date(2024, 12, 19), 2025,
                         {"limit": self.bound})
        self.assertFalse(row["published_by_archive_cutoff"])
        self.assertEqual(row["original_reverse"]["eligible"], 2)
        self.assertEqual(row["sensitivity"]["limit"]["eligible"], 1)
        self.assertIsNone(row["sensitivity"]["limit"]["rank"])
        self.assertFalse(row["sensitivity"]["limit"]["true_flag"])
        self.assertNotIn("out", json.dumps(row))

    def test_evidence_window(self):
        for d in (date(2000, 1, 1), date(2025, 1, 1)):
            with self.assertRaises(ValueError):
                time_check(self.pool, self.found, "in", d, 2025, {})
        with self.assertRaises(ValueError):
            time_check(self.pool, self.found, "in", date(2019, 1, 1), 2025,
                       {"future": date(2016, 4, 2)})

    def test_city_is_unambiguous(self):
        def point(x):
            return {"geometry": {"coordinates": [x, 3]}, "properties": {
                "missing": [{"City": "Town", "State": "State"}]}}
        self.assertEqual(city_point([point(1), point(1)], "Town", "State"), (3, 1))
        for features in ([], [point(1), point(2)]):
            with self.assertRaises(ValueError):
                city_point(features, "Town", "State")

    def test_original_study_reproduced_before_filtering(self):
        data = json.loads((ROOT / "study/supplement/results.json").read_text())
        original = json.loads((ROOT / "study/expanded/results.json").read_text())
        self.assertEqual(data["archive_sha256"], original["archive_sha256"])
        reverse = {r["key"]: r for r in original["rows"]["reverse"]}
        for key in ("P01", "P18"):
            for metric, value in data[key]["original_reverse"].items():
                self.assertEqual(value, reverse[key][metric])
        for key in ("R006", "R064"):
            prior = next(r for r in original["rows"]["coverage"] if r["key"] == key)
            self.assertEqual(data[key]["literal_matches"], prior["literal_count"])
        self.assertEqual(metrics({}, "a")["rank"], None)
