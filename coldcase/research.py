"""Local research queue. Text retrieval and image coverage never change the rank."""
import json
import math
import os
import re
import tempfile
import time
import unicodedata
from collections import defaultdict
from datetime import date, datetime
from difflib import SequenceMatcher
from pathlib import Path

from .rank import flag
from .sources import load
from .study import score_pool


def fold(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", plain.lower()))


def mention(text, key, aliases):
    if re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", text, re.I):
        return "identifier"
    if not aliases:
        return None
    words = fold(text).split()
    for alias in aliases:
        target = fold(alias)
        size = len(target.split())
        if len(target) < 6 or size < 2:
            continue
        for i in range(len(words)-size+1):
            span = " ".join(words[i:i+size])
            if span == target:
                return "alias"
            if abs(len(span) - len(target)) <= 2 and span[0] == target[0]:
                if SequenceMatcher(None, span, target).ratio() >= .91:
                    return "possible spelling variant"
    return None


def extract_dates(text):
    formats = [(r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d"),
               (r"\d{1,2}/\d{1,2}/\d{4}", "%m/%d/%Y"),
               (r"[A-Za-z]{3,9} \d{1,2}, \d{4}", "%B %d, %Y"),
               (r"[A-Za-z]{3} \d{1,2}, \d{4}", "%b %d, %Y")]
    seen = set()
    for pattern, fmt in formats:
        for m in re.finditer(r"\b" + pattern + r"\b", text):
            try:
                day = str(datetime.strptime(m[0], fmt).date())
            except ValueError:
                continue
            if (day, m.start()) not in seen:
                seen.add((day, m.start()))
                yield {"day": day, "context": text[max(0, m.start()-60):m.end()+60]}


def related(key, data, notes, scenes, assertions):
    events, aliases = [], []
    if data:
        facts, aliases, ref = data
        events.append({"day": str(facts.day), "ref": ref, "type": "record date"})
    links, images, ledger = [], [], defaultdict(list)
    for note in notes:
        match = "analyst link" if key in note["links"] else mention(note["text"], key, aliases)
        if match:
            links.append(dict(ref=note["ref"], reason=match))
            for event in extract_dates(note["text"]):
                events.append({**event, "ref": note["ref"], "type": "unverified mention"})
    for source, scene, stamp, w, s, e, n in scenes:
        if data and w <= facts.longitude <= e and s <= facts.latitude <= n:
            images.append(dict(ref=source, id=scene, day=str(stamp), days_from_event=(stamp-facts.day).days))
    for a in assertions:
        if a["case"] == key:
            ledger[a["field"]].append(a)
    conflict = [field for field, claims in ledger.items()
                if len({c["value"].strip().casefold() for c in claims}) > 1]
    return dict(timeline=sorted(events, key=lambda x: x["day"]), links=links,
                coverage=sorted(images, key=lambda x: abs(x["days_from_event"]))[:10],
                claims=dict(ledger), disputed_fields=conflict)


def research(manifest, online=False):
    cfg, cases, notes, scenes, counts, sources, claims = load(manifest, online)
    from .passages import retrieve
    reviews = []
    subjects = []
    for item in cfg.get("subjects", []):
        refs = set(item["references"])
        if not refs or refs - {n["ref"] for n in notes}:
            raise ValueError("subject must reference existing text sources")
        scoped = [dict(n, links=[item["id"]]) for n in notes if n["ref"] in refs]
        profile = related(item["id"], None, scoped, [], claims)
        subjects.append(dict(id=item["id"], title=item["title"], evidence=profile))
    for key in cfg.get("queries", []):
        reverse = key in cases["found"]
        source, target = ("found", "missing") if reverse else ("missing", "found")
        data = cases[source][key]
        pool = cases[target]
        scores = score_pool(data[0], {k: v[0] for k,v in pool.items()}, reverse)
        ordered = sorted(scores, key=lambda k: (-scores[k].points, k))
        threshold = scores[ordered[1]].points if len(ordered)>1 else -math.inf
        review = bool(ordered and flag(scores[ordered[0]], threshold))
        candidates = []
        for i, k in enumerate(ordered[:5]):
            c = scores[k]
            candidates.append(dict(id=k, source=pool[k][2], score=c.points,
                                   flagged=i == 0 and review, km=round(c.km, 1),
                                   elapsed_days=c.days, recorded_sex=c.sex,
                                   age_gap_years=round(c.age_gap, 2) if c.ages_known else None,
                                   evidence=related(k, pool[k], notes, scenes, claims)))
        reviews.append(dict(id=key, source=data[2], role=source, eligible=len(ordered),
                            excluded_chronology=len(pool)-len(scores),
                            boundary_tie=len(ordered)>5 and scores[ordered[4]].points == scores[ordered[5]].points,
                            evidence=related(key, data, notes, scenes, claims), candidates=candidates))
    by_agency = [dict(agency=a, year=y, source=s, rows=v) for (a,y,s),v in sorted(counts.items())
                 if not cfg.get("agencies") or a in cfg["agencies"]]
    return {"notice": "Private working hypotheses. Check all original sources. Never publish leads.",
            "as_of": cfg.get("as_of", str(date.today())), "sources": sources,
            "passages": [{"question": q, "results": retrieve(q, notes)} for q in cfg.get("questions", [])],
            "subjects": subjects, "reviews": reviews, "agency_context": by_agency}


def save_private(path, data):
    dest = Path(path)
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=dest.parent, delete=False, encoding="utf-8") as tmp:
        tmp.write(data)
    os.replace(tmp.name, dest)


def monitor(manifest, folder, interval=0, online=False):
    if interval and interval < (3600 if online else 5):
        raise ValueError("minimum refresh is one hour online or 5 seconds locally")
    from .view import render
    dest = Path(folder)
    previous = None
    while True:
        try:
            report = research(manifest, online)
            encoded = json.dumps(report, ensure_ascii=False, indent=2)
            if previous != encoded:
                html = render(report)
                save_private(dest / "review.json", encoded)
                save_private(dest / "review.html", html)
                print("Updated private review.", flush=True)
                previous = encoded
        except Exception as error:
            if not interval:
                raise
            print(f"Refresh failed ({type(error).__name__}). Last successful files retained.", flush=True)
        if not interval:
            break
        time.sleep(interval)
