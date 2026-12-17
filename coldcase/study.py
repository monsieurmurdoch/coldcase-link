"""Separate outcome join. Only de-identified summary statistics are written."""
import csv
import json
import time
from datetime import date
from pathlib import Path

from .archive import CUTOFF, SHA, snapshot
from .rank import compare, flag

ROOT = Path(__file__).resolve().parents[1]


def labels(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("empty label set")
    for key in ("missing", "found"):
        if len(set(row[key] for row in rows)) != len(rows):
            raise ValueError("duplicate outcome")
    for row in rows:
        start = date.fromisoformat(row["submitted"] + "-01")
        end = date.fromisoformat(row["confirmed"] + "-01")
        if not CUTOFF < start <= end or not row["source"].startswith("https://"):
            raise ValueError("labels require a post-snapshot lead and dated confirmation")
    return rows


def score_pool(query, candidates, reverse=False):
    results = {}
    for key, other in candidates.items():
        c = compare(other, query) if reverse else compare(query, other)
        if c is not None:
            results[key] = c
    return results


def alerted(scores):
    top = sorted(scores, key=lambda x: -x.points)[:2]
    return bool(top and flag(top[0], top[1].points if len(top) > 1 else float("-inf")))


def evaluate(scores, answer):
    truth = scores.get(answer)
    remaining = [v for k, v in scores.items() if k != answer]
    rank = 1 + sum(x.points >= truth.points for x in remaining) if truth else None
    base = 1 + sum(x.baseline >= truth.baseline for x in remaining) if truth else None
    return {"eligible": len(scores), "rank": rank, "baseline_rank": base,
            "ahead_or_tied": rank - 1 if rank else None,
            "true_flag": rank == 1 and alerted(scores.values()),
            "wrong_flag": rank != 1 and alerted(scores.values()),
            "withheld_flag": alerted(remaining)}


def summarize(results):
    n = len(results)
    ranks = [item["rank"] for item in results if item["rank"]]
    return {"n": n, "top1": ranks.count(1), "top5": sum(r <= 5 for r in ranks),
            "mrr": round(sum(1/r for r in ranks)/n, 5),
            **{k: sum(item[k] for item in results)
               for k in ("true_flag", "wrong_flag", "withheld_flag")}, "cases": results}


def run(path=None, label_path=ROOT / "study/pilot.csv"):
    start = time.perf_counter()
    pools, counts = snapshot(path)
    cases = labels(label_path)
    result = {"sha256": SHA, "cutoff": str(CUTOFF), "archive": counts}
    for reverse in (False, True):
        src, dest = ("unidentified", "missing") if reverse else ("missing", "unidentified")
        data = []
        for case in cases:
            q, answer = case["missing"], case["found"]
            if reverse:
                q, answer = answer, q
            if q not in pools[src] or answer not in pools[dest]:
                raise ValueError("labeled record not available in snapshot")
            scores = score_pool(pools[src][q], pools[dest], reverse)
            data.append(evaluate(scores, answer))
        result["reverse" if reverse else "forward"] = summarize(data)
    return result, time.perf_counter() - start


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", help="path to the pinned city GeoJSON instead of downloading")
    p.add_argument("--labels", type=Path, default=ROOT / "study/pilot.csv")
    p.add_argument("--check", action="store_true", help="compare to the committed pilot results")
    args = p.parse_args()
    result, elapsed = run(args.archive, args.labels)
    print(json.dumps(result, indent=2))
    import sys
    print(f"Elapsed {elapsed:.3f} seconds", file=sys.stderr)
    if args.check and result != json.loads((ROOT / "study/results.json").read_text()):
        raise SystemExit("aggregate results differ")


if __name__ == "__main__":
    main()
