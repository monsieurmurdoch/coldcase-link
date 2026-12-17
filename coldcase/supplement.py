"""Reproduce four historical-source checks using the locked 2020 record pools.

Only counts and ranks for previously resolved cases leave this module.
"""
import argparse
import json
from datetime import date, timedelta

from .archive import CUTOFF, SHA, parse, read_bytes
from .expanded import archive_names, fingerprint, name_test, roster, sha
from .rank import Facts
from .study import ROOT, evaluate, score_pool


def metrics(scores, partner):
    result = evaluate(scores, partner)
    return {k: result[k] for k in ("eligible", "rank", "baseline_rank", "true_flag")}


def latest_contact(scores, pool, last_day):
    """Sensitivity check only. Last contact can precede death by any interval."""
    return {key: value for key, value in scores.items() if pool[key].day <= last_day}


def city_point(features, city, state):
    """Use the original archive's city point. Do not infer a street address."""
    points = set()
    for feature in features:
        for person in feature["properties"]["missing"]:
            if (person["City"], person["State"]) == (city, state):
                lon, lat = feature["geometry"]["coordinates"][:2]
                points.add((float(lat), float(lon)))
    if len(points) != 1:
        raise ValueError("missing or ambiguous city")
    return points.pop()


def supplement(features, missing, found, target):
    """Inject one dated public disappearance as a query, without identifying fields."""
    lat, lon = city_point(features, "Clarksville", "Tennessee")
    scenarios = {}
    for label, bounds in (("unspecified", (0, 120)), ("25", (25, 25)), ("26", (26, 26))):
        query = Facts(date(1992, 12, 24), lat, lon, "F", *bounds)
        forward = score_pool(query, found)
        reverse = score_pool(found[target], dict(missing, supplement=query), True)
        scenarios[label] = {"forward": metrics(forward, target),
                            "reverse": metrics(reverse, "supplement")}
    # Post hoc date precision check. Do not treat the 31 days as independent cases.
    ranks = []
    for day in range(1, 32):
        query = Facts(date(1992, 12, day), lat, lon, "F")
        scores = score_pool(query, found)
        ranks.append(metrics(scores, target)["rank"])
    dates = {"days": len(ranks), "best": min(ranks), "worst": max(ranks),
             "top_five_days": sum(rank <= 5 for rank in ranks)}
    return {"age_sensitivity": scenarios, "december_days_no_age": dates}


def time_check(missing, recovery, partner, publication, outcome_year, limits):
    """Keep later pre-announcement information distinct from 2020 inputs."""
    if not recovery.day <= publication < date(outcome_year, 1, 1):
        raise ValueError("publication outside the evidence window")
    scores = score_pool(recovery, missing, True)
    scenarios = {}
    for label, bound in limits.items():
        if bound > recovery.day:
            raise ValueError("time limit after discovery")
        scenarios[label] = metrics(latest_contact(scores, missing, bound), partner)
    return {"source_date": publication.isoformat(),
            "published_by_archive_cutoff": publication <= CUTOFF,
            "original_reverse": metrics(scores, partner), "sensitivity": scenarios}


def run(path=None):
    features = json.loads(read_bytes(path))["features"]
    pools, _ = parse(features)
    missing, found = pools["missing"], pools["unidentified"]
    queries = {fingerprint(k): k for k in missing}
    recoveries = {fingerprint(k, True): k for k in found}
    names = archive_names(features, missing)
    result = {"archive_sha256": SHA}
    for row in roster("coverage"):
        case = row["key"]
        if case not in ("R006", "R064"):
            continue
        target = recoveries[row["recovery"]]
        # An empty ranking is enough to check literal name presence in the whole pool.
        matches = name_test({}, names, row)["literal_count"]
        if matches:
            raise ValueError("expected an unmatched published name")
        if case == "R006":
            result[case] = {"literal_matches": matches,
                            **supplement(features, missing, found, target)}
        else:
            # Count XXIV in King County 01-1-10270-9. A new attribute cannot
            # join two records unless the other side has a comparable field.
            dated = [k for k, f in found.items() if f.day == date(1984, 3, 21)]
            local = [r["Case Number"] for g in features for r in g["properties"]["unidentified"]
                     if r["Case Number"] in dated and r["County"] == "King"
                     and r["State"] == "Washington" and found[r["Case Number"]].sex == "F"]
            if local != [target]:
                raise ValueError("court record does not unambiguously locate the recovery")
            result[case] = {"literal_matches": matches, "same_day_national": len(dated),
                            "same_day_county_and_sex": len(local),
                            "approximate_age_inside_range": found[target].low <= 15 <= found[target].high}
    for row in roster("cohort"):
        case = row["key"]
        if case not in ("P01", "P18"):
            continue
        partner = queries[row["query"]]
        prefix = "partner/" + row["query"] + "/"
        target, = [k for k in found if sha(prefix + k) == row["partner"]]
        recovery = found[target]
        if case == "P01":
            publication = date(2019, 11, 22)
            # Only six weeks is the source estimate. Four and eight test sensitivity.
            limits = {f"{weeks}_weeks": recovery.day - timedelta(weeks=weeks) for weeks in (4, 6, 8)}
        else:
            publication = date(2024, 12, 19)
            limits = {"latest_end_2014": date(2014, 12, 31)}
        result[case] = time_check(missing, recovery, partner, publication, int(row["year"]), limits)
    # These are manual checks of external source fields, never inputs to scoring.
    # The obituary describes a 1981 death in a later publication.
    obituary_day = date(1981, 12, 5)
    checks = {"obituary_day_recovery_count": sum(f.day == obituary_day for f in found.values())}
    for row in roster("cohort"):
        case = row["key"]
        if case not in ("P01", "P05", "P18"):
            continue
        mp_id = queries[row["query"]]
        person = missing[mp_id]
        if case == "P01":
            checks["municipal_bulletin_age"] = person.low == person.high == 58
        elif case == "P18":
            checks["county_register_age_date"] = (person.low == person.high == 89 and
                                                   person.day == date(2013, 3, 14))
        else:
            prefix = "partner/" + row["query"] + "/"
            partner, = [k for k in found if sha(prefix+k) == row["partner"]]
            site, = [r for feat in features for r in feat["properties"]["unidentified"]
                     if r["Case Number"] == partner]
            checks["state_register_year_county"] = (person.day.year == 1982 and
                                                    site["State"] == "Utah" and
                                                    site["County"] == "Grand")
    result["document_checks"] = checks
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    result = run(args.archive)
    if args.check and result != json.loads((ROOT / "study/supplement/results.json").read_text()):
        raise SystemExit("Supplement results differ")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
