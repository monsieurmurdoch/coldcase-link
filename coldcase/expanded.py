"""Replay two locked samples. Emits neutral row keys and metrics only."""
import argparse
import csv
import hashlib
import json
import math
import re
import sys
import time
import unicodedata
from collections import defaultdict
from datetime import date
from statistics import median

from .archive import SHA, parse, read_bytes
from .study import ROOT, alerted, evaluate, score_pool

DIR = ROOT / "study/expanded"
LOCK = {
    "cohort": "3683f84e2e964fa3e45b484a6109ba0feb8944c5a7f7734ad79d0082571ebb24",
    "coverage": "94bfac17873dd7254801fb05f64dba9f8472598e0b547ace8a02cfbfe6dbae63",
}
EXCLUDE = {"MP24043", "MP19970", "MP22998", "UP4342", "UP7688", "UP8856"}


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def fingerprint(key, coverage=False):
    return sha(("coldcase-link-coverage/" if coverage else "coldcase-link-100/") + key)


def roster(name):
    raw = (DIR / (name + ".csv")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != LOCK[name]:
        raise ValueError("changed label manifest")
    records = list(csv.DictReader(raw.decode("ascii").splitlines()))
    field = "query" if name == "cohort" else "recovery"
    if len(records) != 100 or any(len({r[k] for r in records}) != 100 for k in ("key", field)):
        raise ValueError("duplicate or missing labels")
    return records


def name_key(s):
    """First and final tokens only. No inferred identities."""
    plain = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    tokens = re.findall("[a-z]+", plain)
    if tokens and tokens[-1] in ("jr", "sr", "ii", "iii", "iv", "junior", "senior"):
        tokens.pop()
    return (tokens[0], tokens[-1]) if len(tokens) >= 2 else None


def archive_names(features, valid):
    index = defaultdict(list)
    for feature in features:
        for row in feature["properties"]["missing"]:
            key = row["Case Number"]
            if key in valid:
                nk = name_key(row["First Name"] + " " + row["Last Name"])
                if nk:
                    index[nk].append(key)
    return index


def name_test(scores, index, row):
    # Read the external answer only after all reverse scores are available.
    prefix = "name/" + row["recovery"] + "/"
    hits = [k for nk, ids in index.items()
            if sha(prefix + "/".join(nk)) == row["published_name"] for k in ids]
    eligible = [k for k in hits if k in scores]
    r = {"key": row["key"], "literal_count": len(hits),
         "eligible_literal_count": len(eligible), "rank": None, "baseline_rank": None}
    if eligible:
        # Best literal occurrence, which can be an entirely different person.
        for field, metric in (("rank", "points"), ("baseline_rank", "baseline")):
            best = max(getattr(scores[k], metric) for k in eligible)
            r[field] = sum(getattr(s, metric) >= best for s in scores.values())
    return r


def wilson(success, n):
    """Descriptive 95% Wilson interval assuming independent Bernoulli trials."""
    if not 0 <= success <= n or not n:
        raise ValueError("invalid denominator")
    z = 1.959963984540054
    center = (success + z*z / 2) / (n + z*z)
    half = z * math.sqrt(success * (1 - success/n) + z*z/4) / (n + z*z)
    return [round(max(0, center-half), 4), round(min(1, center+half), 4)]


def fraction(k, n):
    return {"count": k, "denominator": n, "wilson95": wilson(k, n)}


def retrieval(rows):
    n = len(rows)
    result = {}
    def within(x):
        return x is not None and x <= 5
    for metric, label in [("rank", "full"), ("baseline_rank", "baseline")]:
        ranks = [r[metric] for r in rows if r[metric] is not None]
        result[label] = {
            "top1": fraction(ranks.count(1), n),
            "top5": fraction(sum(map(within, ranks)), n),
            "mrr": round(sum(1/r for r in ranks)/n, 6),
            "median_rank_if_eligible": median(ranks) if ranks else None,
        }
    result["ineligible"] = n-len(ranks)
    result["full_only_top5"] = sum(within(r["rank"]) and not within(r["baseline_rank"]) for r in rows)
    result["baseline_only_top5"] = sum(within(r["baseline_rank"]) and not within(r["rank"]) for r in rows)
    for k in ("true_flag", "wrong_flag", "withheld_flag"):
        result[k] = fraction(sum(r[k] for r in rows), n)
    return result


def run(path=None):
    start = time.perf_counter()
    features = json.loads(read_bytes(path))["features"]
    pools, counts = parse(features)
    mp, up = pools["missing"], pools["unidentified"]
    missing_keys = {fingerprint(k): k for k in mp if k not in EXCLUDE}
    found_keys = {fingerprint(k, True): k for k in up if k not in EXCLUDE}
    primary, reverse, controls, coverage = [], [], [], []
    used = set()
    load_seconds = time.perf_counter() - start
    for row in roster("cohort"):
        m = missing_keys[row["query"]]
        scores = score_pool(mp[m], up)
        if not row["partner"]:
            if int(row["year"]) < 2021 or row["basis"] != "later recovery":
                raise ValueError("invalid control")
            controls.append({"key": row["key"], "eligible": len(scores),
                             "false_flag": alerted(scores.values())})
            continue
        prefix = "partner/" + row["query"] + "/"
        u, = [k for k in up if sha(prefix+k) == row["partner"]]
        if u in EXCLUDE or u in used:
            raise ValueError("ineligible outcome")
        used.add(u)
        label = {"key": row["key"], "basis": row["basis"]}
        primary.append(label | evaluate(scores, u))
        reverse.append(label | evaluate(score_pool(up[u], mp, True), m))
    primary_seconds = time.perf_counter() - start - load_seconds
    names = archive_names(features, mp)
    overlap = 0
    for row in roster("coverage"):
        u = found_keys[row["recovery"]]
        if up[u].day > date(2019, 5, 19):
            raise ValueError("invalid recovery cutoff")
        overlap += int(u in used)
        scores = score_pool(up[u], mp, True)
        coverage.append(name_test(scores, names, row))
    total = time.perf_counter() - start
    available = sum(bool(x["literal_count"]) for x in coverage)
    summary = {
        "archive_sha256": SHA, "manifest_sha256": LOCK, "archive": counts,
        "pairs": retrieval(primary),
        "by_basis": {k: retrieval([r for r in primary if r["basis"] == k])
                     for k in sorted({r["basis"] for r in primary})},
        "reverse": retrieval(reverse),
        "controls": {"false_flag": fraction(sum(r["false_flag"] for r in controls), len(controls))},
        "coverage": {
            "overlap_with_pairs": overlap,
            "literal_name_present": fraction(available, len(coverage)),
            "multiple_rows": sum(x["literal_count"] > 1 for x in coverage),
            "literal_name_eligible": sum(bool(x["eligible_literal_count"]) for x in coverage),
            "top5_literal": sum(0 < (x["rank"] or 0) <= 5 for x in coverage),
            "top5_literal_baseline": sum(0 < (x["baseline_rank"] or 0) <= 5 for x in coverage),
        },
        "rows": {"forward": primary, "reverse": reverse, "controls": controls,
                 "coverage": coverage},
    }
    elapsed = {"load": load_seconds, "main_including_reverse": primary_seconds,
               "coverage": total - primary_seconds - load_seconds, "total": total}
    return summary, {k: round(v, 3) for k,v in elapsed.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", help="local path to the pilot's pinned archive")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result, elapsed = run(args.archive)
    if args.check and result != json.loads((DIR / "results.json").read_text()):
        raise SystemExit("Expansion results differ")
    print(json.dumps(result, indent=2))
    print("Elapsed seconds", json.dumps(elapsed), file=sys.stderr)


if __name__ == "__main__":
    main()
