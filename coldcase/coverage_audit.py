"""Rebuild the separate coverage draw from local Doe Network annual lists.

Print counts only. The original web pages can change after enrollment.
"""
import argparse
import html
import json
import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from .archive import parse, parse_day, read_bytes
from .expanded import EXCLUDE, fingerprint, name_key, roster, sha

MONTH = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z.]*\s+"
    r"(\d\d?)(?:th|st|nd|rd)?[,]?\s+(\d{4})\b", re.I)
BLOCK = set("and an as in from of per who by a also aka or whose born identity name with his her".split())


def tokens(value):
    ascii_text = unicodedata.normalize("NFKD", value.lower()).encode("ascii", "ignore").decode()
    return " ".join(re.findall("[a-z]+", ascii_text))


def clean(value):
    return " ".join(re.sub("<[^>]+>", " ", html.unescape(value)).split())


def entries(folder):
    for year in range(2021, 2027):
        page = (folder / f"closed{year}.php").read_text(encoding="utf-8", errors="replace")
        for section in re.split(r"(?i)<h3[^>]*>", page)[1:]:
            title, _, body = section.partition("</h3>")
            yield str(year), clean(title), clean(body)


def extract(title, text):
    if not re.fullmatch(r"[0-9]+U[FM][A-Z]{2}", title):
        return
    start, sep, rest = text.partition("has been identified as")
    when = MONTH.search(text)
    if not sep or "discovered on" not in start or not when:
        return
    try:
        day = datetime.strptime(" ".join(when.groups()), "%b %d %Y").date()
    except ValueError:
        return
    place = re.search(r"\bin ([^,]+), ([a-zA-Z .]+)", start)
    if not place or day > date(2019, 5, 19):
        return
    name = re.split(r"\s+(?:Read |per |by the |No further |\()|\.(?: |$)", rest)[0].strip(" ,.")
    if (not re.fullmatch(r"[A-Z][a-zA-Z'-]+(?:\s+[A-Za-z'-]+){1,4}", name)
            or re.search("identified (?:in|on) (?:19|200|201)", text, re.I)
            or BLOCK.intersection(tokens(name).split())):
        return
    nk = name_key(name)
    if nk and min(map(len, nk)) >= 2:
        return (day, tokens(place[1]), tokens(place[2])), nk


def draw(features, listings):
    pools, _ = parse(features)
    index = defaultdict(list)
    for f in features:
        for r in f["properties"]["unidentified"]:
            key = r["Case Number"]
            if key in pools["unidentified"]:
                index[parse_day(r["DBF"]), tokens(r["City"]), tokens(r["State"])].append(key)
    found = defaultdict(list)
    total = 0
    for year, title, text in listings:
        total += 1
        result = extract(title, text)
        if not result:
            continue
        place, nk = result
        matches = index.get(place, [])
        if len(matches) != 1 or matches[0] in EXCLUDE:
            continue
        rec = fingerprint(matches[0], True)
        found[rec].append(dict(recovery=rec, listed_year=year, source_key=sha(year+"/"+title),
                               published_name=sha("name/"+rec+"/"+"/".join(nk))))
    eligible = [lst[0] for _, lst in sorted(found.items()) if len(lst) == 1]
    rows = [dict(key=f"R{i:03d}", **r) for i, r in enumerate(eligible[:100], 1)]
    return rows, total, len(eligible)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="local directory containing closed2021.php through closed2026.php")
    p.add_argument("--archive")
    args = p.parse_args()
    features = json.loads(read_bytes(args.archive))["features"]
    selected, n, k = draw(features, entries(args.folder))
    same = selected == roster("coverage")
    print(json.dumps({"sections": n, "eligible": k, "selected": len(selected), "same_draw": same}))
    if not same:
        raise SystemExit("Draw differs from the locked file. Check for register revisions or format changes.")


if __name__ == "__main__":
    main()
