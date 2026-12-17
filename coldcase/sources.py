"""Input boundary. Every item carries a citation. Only user-specified files are read."""
import csv
import hashlib
import io
import json
import re
from collections import Counter
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

from .archive import ages, normalize_sex
from .rank import Facts

LIMIT = 32 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read_source(folder, spec, network=False):
    if "url" in spec:
        url = urlsplit(spec["url"])
        if not network or url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("HTTPS sources need --online and a public, credential-free URL")
        with build_opener(NoRedirect).open(spec["url"], timeout=25) as response:
            raw = response.read(LIMIT+1)
    else:
        path = (folder / spec["file"]).resolve()
        if folder.resolve() not in path.parents or not path.is_file():
            raise ValueError("input must be a file under the manifest directory")
        with path.open("rb") as f:
            raw = f.read(LIMIT+1)
    if len(raw) > LIMIT:
        raise ValueError("source exceeds 32 MiB, split or filter locally")
    digest = hashlib.sha256(raw).hexdigest()
    if spec.get("sha256", digest) != digest:
        raise ValueError("source digest mismatch")
    return raw.decode(spec.get("encoding", "utf-8-sig")), digest


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def rows(body, spec):
    mapping = spec.get("columns", {})
    reader = csv.DictReader(io.StringIO(body))
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("missing or duplicate CSV fields")
    if set(mapping.values()) - set(reader.fieldnames):
        raise ValueError("mapped header absent from CSV")
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("wrong number of CSV fields")
        values = {k: row[v].strip() for k, v in mapping.items()}
        yield {**{k: v.strip() for k, v in row.items()}, **values}


def record(row, spec, ref):
    key = row["id"]
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", key):
        raise ValueError("supply a stable, non-name case identifier")
    day = datetime.strptime(row["date"], spec.get("format", "%Y-%m-%d")).date()
    if day > date.fromisoformat(spec["published"]):
        raise ValueError("record dated after its source")
    if row.get("age"):
        lo, hi = ages(row["age"])
    else:
        lo, hi = float(row.get("low") or 0), float(row.get("high") or 120)
    facts = Facts(day, float(row["lat"]), float(row["lon"]),
                  normalize_sex(row.get("sex", "")), lo, hi)
    aliases = [a.strip() for a in row.get("aliases", "").split("|") if a.strip()]
    return key, (facts, aliases, ref)


def load(manifest, online=False):
    path = Path(manifest).resolve()
    config = json.loads(path.read_text(encoding="utf-8"))
    cases = {"missing": {}, "found": {}}
    notes, scenes, provenance, outcomes = [], [], [], []
    counts = Counter()
    cutoff = date.fromisoformat(config.get("as_of", date.today().isoformat()))
    ids = set()
    for spec in config["sources"]:
        if date.fromisoformat(spec["published"]) > cutoff:
            raise ValueError("source newer than review cutoff")
        ref = spec["ref"]
        if not ref.strip() or ref in ids or not spec["cite"].strip():
            raise ValueError("every source requires a unique reference and citation")
        ids.add(ref)
        body, digest = read_source(path.parent, spec, online)
        kind = spec["kind"]
        provenance.append(dict(ref=ref, kind=kind, published=spec["published"],
                               citation=spec["cite"], sha256=digest))
        if kind in cases:
            for row in rows(body, spec):
                key, data = record(row, spec, ref)
                if key in cases["missing"] or key in cases["found"]:
                    raise ValueError("duplicate case ID, reconcile sources first")
                cases[kind][key] = data
        elif kind in {"article", "court", "obituary", "archive", "genealogy", "bulletin"}:
            if spec.get("html"):
                parser = Article()
                parser.feed(body)
                body = " ".join(parser.parts)
            notes.append({"ref": ref, "text": " ".join(body.split()), "kind": kind,
                          "links": spec.get("links", []), "published": spec["published"]})
        elif kind == "imagery":
            for item in json.loads(body)["features"]:
                props = item["properties"]
                stamp = date.fromisoformat(props["date"])
                if stamp > date.fromisoformat(spec["published"]):
                    raise ValueError("image newer than source")
                west, south, east, north = map(float, item["bbox"])
                if not (-180 <= west <= east <= 180 and -90 <= south <= north <= 90):
                    raise ValueError("invalid image bounds")
                scenes.append((ref, props["id"], stamp, west, south, east, north))
        elif kind == "homicides":
            # Aggregate at agency/year level. No record is attributed to a case.
            for row in rows(body, spec):
                year = int(row.get("year") or row["Year"])
                agency = row.get("agency") or row["Agency Code"]
                if year <= cutoff.year:
                    counts[(agency, year, ref)] += 1
        elif kind == "assertions":
            for row in rows(body, spec):
                if not all(row.get(k) for k in ("case", "field", "value", "origin")):
                    raise ValueError("incomplete sourced assertion")
                outcomes.append({k: row[k] for k in ("case", "field", "value", "origin")} |
                                {"ref": ref})
        else:
            raise ValueError(f"unsupported input type {kind!r}")
    if any(r["origin"] not in ids for r in outcomes):
        raise ValueError("assertion references unknown source")
    return config, cases, notes, scenes, counts, provenance, outcomes
