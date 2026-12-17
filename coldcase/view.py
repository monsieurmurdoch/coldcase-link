"""Static private view. Input is always displayed as escaped text."""
from html import escape


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f6f6f2;color:#152e37;font:16px/1.55 -apple-system,BlinkMacSystemFont,Arial,sans-serif}
main{max-width:980px;margin:auto;padding:32px 5% 80px}header{display:flex;align-items:center;justify-content:space-between;border-bottom:2px solid;padding-bottom:12px}
small,summary,th,header{font:600 12px/1.5 ui-monospace,monospace;letter-spacing:.05em;text-transform:uppercase}
h1,h2{font:normal 40px/1.13 Georgia,serif;letter-spacing:-.02em}h2{font-size:30px;margin-bottom:10px}h3{font-size:16px}
section{background:white;border:1px solid #d6ddda;padding:14px 22px;margin:12px 0;border-radius:6px;overflow-wrap:anywhere}
strong,summary{color:#095e54}summary{cursor:pointer;padding:7px 0}details{border-top:1px solid #dae1df;padding:8px 0}
li{margin:6px 0}ul,ol{padding-left:22px}p{margin:9px 0}code{font-size:12px;word-break:break-all}em{font-style:normal;color:#8f3e16}
aside{border-left:3px solid #cb784a;padding-left:13px}table{width:100%;text-align:left;border-collapse:collapse}td,th{padding:8px 0;border-bottom:1px solid #d6ddda}
@media print{body{background:white}details>*{display:block}section{break-inside:avoid}}
"""


def esc(value):
    return escape(str(value))


def evidence(data):
    rows = []
    for event in data["timeline"]:
        rows.append(f"<li><b>{esc(event['day'])}</b> · {esc(event['ref'])} · "
                    f"{esc(event['type'])} {esc(event.get('context',''))}</li>")
    html = "<h3>Timeline</h3><ol>" + "".join(rows) + "</ol>"
    for link in data["links"]:
        html += f"<p>{esc(link['ref'])} · {esc(link['reason'])}</p>"
    for field, values in data["claims"].items():
        status = "<em> · Sources disagree</em>" if field in data["disputed_fields"] else ""
        html += f"<h3>{esc(field)}{status}</h3>"
        for a in values:
            html += f"<p>{esc(a['value'])} · {esc(a['origin'])} via {esc(a['ref'])}</p>"
    if data["coverage"]:
        html += "<h3>Image coverage only</h3>"
        for image in data["coverage"]:
            html += f"<p>{esc(image['day'])} · {esc(image['ref'])} · {esc(image['id'])}</p>"
    return html


def render(report):
    out = [f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Private review • Coldcase Link</title><style>{STYLE}</style><main>
<header>Coldcase Link <span>Private / {esc(report['as_of'])}</span></header>
<h1>Evidence review</h1><aside>{esc(report['notice'])} Scores are ordering aids. A flag requests human review.</aside>"""]
    for subject in report.get("subjects", []):
        out.append(f"<h2>{esc(subject['title'])}</h2><section>" + evidence(subject["evidence"]) + "</section>")
    for r in report["reviews"]:
        out.append(f"<h2>{esc(r['id'])}</h2><small>{esc(r['role'])} · {esc(r['source'])}</small>")
        out.append("<section>" + evidence(r["evidence"]) + "</section>")
        out.append(f"<p>{r['eligible']} chronologically possible · {r['excluded_chronology']} excluded by date</p>")
        if r["boundary_tie"]:
            out.append("<em>Additional records tie at the display limit.</em>")
        for i, c in enumerate(r["candidates"], 1):
            gap = c['age_gap_years']
            age = 'age unknown' if gap is None else f'age gap {gap:g} years'
            tag = " · Review flag" if c["flagged"] else ""
            out.append(f"""<section><strong>{i:02} / {esc(c['id'])} · {round(c['score'],1)} points{tag}</strong>
<p>{c['km']} km · {c['elapsed_days']} days · {age} · recorded sex {c['recorded_sex']}</p>
<details><summary>{esc(c['source'])} · Compare evidence</summary>{evidence(c['evidence'])}</details></section>""")
    if report.get("passages"):
        out.append("<h2>Source passages</h2><p>Text relevance only. Verify the full record.</p>")
        for group in report["passages"]:
            out.append(f"<section><strong>{esc(group['question'])}</strong>")
            for line in group["results"]:
                out.append(f"<p>{esc(line['passage'])} <small>{esc(line['ref'])} · {line['offset']}</small></p>")
            out.append("</section>")
    if report["agency_context"]:
        out.append("<h2>Agency context</h2><p>Source rows by year. These are not linked to individuals.</p><section>")
        for v in report["agency_context"]:
            out.append(f"<p>{esc(v['agency'])} · {v['year']} · {v['rows']} rows · {esc(v['source'])}</p>")
        out.append("</section>")
    out.append("<h2>Source register</h2><section>")
    for src in report["sources"]:
        out.append(f"<details><summary>{esc(src['ref'])} · {esc(src['kind'])} · {esc(src['published'])}</summary>"
                   f"<p>{esc(src['citation'])}</p><code>SHA-256 {esc(src['sha256'])}</code></details>")
    return "".join(out) + "</section></main></html>"
