"""Read a pinned, independently archived snapshot. Raw records stay in memory."""
import hashlib
import json
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from urllib.request import urlopen

from .rank import Facts

REV = "afc94202ca181437a61158e6b564d32d0e87ec65"
URL = f"https://raw.githubusercontent.com/JSeibel55/The-Lost-People/{REV}/data/JSON/city_geojson.json"
SHA = "29763d1ac39808a873903d72a813be53a30d67a9e9ca4ab425cbbca53378066a"
CUTOFF = date(2020, 5, 19)


def read_bytes(path=None):
    if path:
        raw = Path(path).read_bytes()
    else:
        with urlopen(URL, timeout=60) as stream:
            raw = stream.read(16_000_000)
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("archive checksum mismatch")
    return raw


def parse_day(value):
    return datetime.strptime(value, "%m/%d/%Y").date()


def normalize_sex(value):
    return {"female": "F", "male": "M", "f": "F", "m": "M"}.get(value.strip().lower(), "")


def ages(value):
    value = str("" if value is None else value).strip()
    if value.lower() in ("", "unknown", "unsure", "nan"):
        return 0, 120
    parts = [float(n) for n in re.split(r"\s*[,-]\s*", value)]
    if any(not 0 <= n <= 120 for n in parts):
        raise ValueError("invalid age")
    return min(parts), max(parts)


def parse(features):
    counts = Counter()
    pools = {"missing": {}, "unidentified": {}}
    seen = set()
    for feature in features:
        for kind, pool in pools.items():
            for row in feature["properties"][kind]:
                key = row["Case Number"]
                if key in seen:
                    raise ValueError("duplicate identifier")
                seen.add(key)
                counts[kind + "_raw"] += 1
                mp = kind == "missing"
                try:
                    when = parse_day(row["DLC" if mp else "DBF"])
                    modified = parse_day(row["Date Modified"])
                    if max(when, modified) > CUTOFF:
                        counts[kind + "_future"] += 1
                        continue
                    lon, lat = feature["geometry"]["coordinates"][:2]
                    lo, hi = ages(row["Missing Age"]) if mp else (
                        float(row["Age From"]), float(row["Age To"]))
                    pool[key] = Facts(when, float(lat), float(lon),
                                      normalize_sex(row["Sex"]), lo, hi)
                except (ValueError, TypeError, OverflowError):
                    counts[kind + "_invalid"] += 1
            counts[kind + "_valid"] = len(pool)
    return pools, dict(counts)


def snapshot(path=None):
    return parse(json.loads(read_bytes(path))["features"])
