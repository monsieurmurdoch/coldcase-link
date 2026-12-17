"""Audit a private, source-linked case series. No network, classification or contact."""
import argparse
from collections import Counter
from datetime import datetime
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

# The labels describe public records. Never derive one from a different column.
FIELDS = {
    "geography": ["municipality", "rural county", "nearby place"],
    "initial": ["suicide"],
    "record": ["suicide retained", "uncertain", "conflicting reports", "inquest homicide",
               "certificate unverified"],
    "proceeding": ["review", "investigation", "inquest", "civil dismissal",
                   "acquittal", "no contest", "grand jury"],
}
SECTIONS = {"history": "Ruling and later action", "challenge": "What raises doubt",
            "counter": "What cuts against homicide", "process": "Quality of the investigation",
            "assessment": "Assessment", "request": "Record to check",
            "test": "What would change the assessment"}


def time_check(times, fast_seconds, logged):
    """Compare two minute-resolution video events and an intervening log entry on one day."""
    def seconds(hm):
        t = datetime.strptime(hm, "%H:%M")
        return t.hour * 3600 + 60 * t.minute
    if type(fast_seconds) is not int or len(times) != 2:
        raise ValueError("expected an integer offset and two timestamps")
    a, b = (seconds(x) - fast_seconds for x in times)
    if not 0 <= a < b < 86400:
        raise ValueError("use ordered events on one calendar date")
    def approx(s):
        m = ((s + 30) // 60) % 1440
        return f"{m // 60:02}:{m % 60:02}"
    return {"approximate_local": [approx(a), approx(b)], "minutes_between": (b-a)//60,
            "logged_inside_interval": a < seconds(logged) < b}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def validate(c):
    require(type(c["year"]) is int and 1980 <= c["year"] <= 2024, "outside date scope")
    require(type(c["population"]) is int and 0 < c["population"] < 25000, "outside size scope")
    for field, choices in FIELDS.items():
        require(c[field] in choices, "invalid " + field)
    for field in ("key", "name", "place", "label"):
        require(isinstance(c[field], str) and c[field].strip(), "missing " + field)
    sources = c["sources"]
    require(isinstance(sources, list) and len(sources) >= 3, "need population and case sources")
    for label, url in sources:
        parts = urlsplit(url)
        require(label.strip() and parts.scheme == "https" and parts.hostname and not parts.username,
                "expected a titled public HTTPS reference")
    require(set(c["notes"]) == set(SECTIONS), "incomplete review")
    used = set()
    for section, (claim, links) in c["notes"].items():
        require(claim.strip() and isinstance(links, list) and links, "empty section")
        require(all(type(i) is int and 1 <= i < len(sources) for i in links),
                "case reference missing or points to population source")
        used.update(links)
    # Several links to the same report can be useful but cannot count twice.
    require(len({sources[i][1].split("#")[0] for i in used}) >= 2, "need distinct documents")
    if "clock" in c:
        time_check(**c["clock"])


def audit(cases):
    require(isinstance(cases, list) and cases, "empty study")
    for c in cases:
        validate(c)
    require(len({c["key"] for c in cases}) == len(cases), "duplicate study key")
    return {"cases": len(cases), "with_clock_comparison": sum("clock" in c for c in cases),
            **{f: dict(sorted(Counter(c[f] for c in cases).items())) for f in FIELDS}}


def render_case(c):
    """Render a single HTML fragment. Outputs can contain private material."""
    validate(c)
    h = escape
    def link(i, title=None):
        label, url = c["sources"][i]
        return f'<a href="{h(url)}" rel="noreferrer" target="_blank" title="{h(label)}">{h(title or label)}</a>'
    head = f'{h(c["place"])} · {c["year"]} · {link(0, format(c["population"], ",") + " residents")}'
    body = [f'<article id="{h(c["key"])}"><div class="place">{head}</div>',
            f'<h3>{h(c["name"])}</h3><p class="label">{h(c["label"])}</p>']
    for field, title in SECTIONS.items():
        claim, ids = c["notes"][field]
        cites = " ".join(link(i, f"[{i}]") for i in dict.fromkeys(ids))
        body.append(f'<div class="note {field}"><h4>{title}</h4><p>{h(claim)} <sup>{cites}</sup></p></div>')
        if field == "process" and "clock" in c:
            result = time_check(**c["clock"])
            a, b = result["approximate_local"]
            n = result["minutes_between"]
            where = "inside" if result["logged_inside_interval"] else "outside"
            body.append(f'<p class="clock">Approximate local times {a} to {b} · {n} minutes. '
                        f'The log time falls {where} the interval. Clock alignment alone cannot verify an event.</p>')
    body.append('<details><summary>Source documents and reporting</summary><ol>')
    body.extend(f'<li>{link(i)}</li>' for i in range(1, len(c["sources"])))
    return "\n".join(body + ["</ol></details></article>"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--html", type=Path, help="write a new private report, never overwrite")
    args = p.parse_args()
    try:
        cases = json.loads(args.file.read_text(encoding="utf-8"))
        summary = audit(cases)
        if args.html:
            body = "\n".join(map(render_case, cases))
            with args.html.open("x", encoding="utf-8") as out:
                out.write('<!doctype html><html lang="en"><meta charset="utf-8">'
                          '<meta name="referrer" content="no-referrer"><title>Private review</title>'
                          '<style>body{font:17px/1.5 system-ui;max-width:48rem;margin:auto;padding:2rem}'
                          'article{padding:2rem 0;border-bottom:1px solid}h3{font-size:2rem}'
                          'h4{margin-bottom:.3rem}p{margin-top:0}</style><h1>Private review</h1>'
                          '<p>Human assessments. No automatic determinations.</p>' + body + '</html>')
        print(json.dumps(summary, indent=2))
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as exc:
        p.error(f"{type(exc).__name__} while checking input or creating output. See the example schema.")


if __name__ == "__main__":
    main()
