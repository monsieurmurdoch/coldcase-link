# Source guide

Run `python3 -m coldcase review path/to/manifest.json --out private/review`. Protect that folder. Permissions on a fresh POSIX output directory default to 0700 and reports to 0600. Reports contain confidential excerpts. They are not encrypted. Use a non-synced directory and check access to any existing parent folders.

Start with [the example](example/manifest.json). Each source has a unique `ref`, a `kind`, an ISO `published` date, a `cite` containing a URL or document and page, and either a local `file` beneath the manifest directory or a trusted public HTTPS `url`. Source text is UTF-8 by default. An optional `encoding` changes this. An optional `sha256` pins exact bytes. The report records the digest even if you do not pin it. Use source publication or acquisition dates you can verify. The historical benchmark has its own fixed cutoff and checksum.

## Inputs

| Source kind | Required information | Use |
| --- | --- | --- |
| `missing`, `found` | CSV with id, date, lat, lon | Case comparisons using the date last seen or date recovered. Use approximate city coordinates. |
| `article`, `bulletin`, `court`, `archive`, `genealogy`, `obituary` | Plain text or simple HTML with `"html": true` | Source references, English date mentions, spelling variants and passage search. Provide text exports for scans or PDFs. |
| `assertions` | CSV with case, field, value, origin | A human transcription tied to a source ref. Different values under the same field are marked for review. |
| `imagery` | GeoJSON features with bbox and properties.id and properties.date | Lists nearby acquisition dates covering the point. Rectangular coverage is approximate. It does not imply anything is visible. Split bounds that cross the antimeridian. |
| `homicides` | Agency Code and Year, or mapped equivalents | Counts rows by agency, year and source. Use the manifest agencies list to restrict output. Multiple rows can describe one incident. Never infer individual risk or department corruption from these counts. |

Optional CSV columns for people are `sex`, `age` or `low` and `high`, and `aliases` separated by a vertical bar. Sex categories outside known male/female coding receive the unknown penalty. A wide age band may be weak evidence even when compatible. The date defaults to YYYY-MM-DD. Map local headers without renaming an original file, for example:

```json
{
  "kind": "missing", "ref": "STATE", "file": "registry.csv",
  "cite": "State open data release, sheet 1", "published": "2019-12-31",
  "format": "%m/%d/%Y",
  "columns": {"id":"Case Number","date":"DLC","age":"Missing Age","sex":"Sex","lat":"Latitude","lon":"Longitude"}
}
```

Use distinct case IDs across all feeds. Reconcile duplicate agency entries with a reviewed crosswalk before import. To import an authorized [NamUs](https://namus.nij.ojp.gov/) or state export without coordinates, prepare a working copy with documented city points first. Use [Doe Network](https://doenetwork.org/) bulletins, digitized newspapers, court records or family history sources as separate cited text items. Use agency/year extracts from [Murder Accountability Project](https://www.murderdata.org/p/data-docs.html) with a column mapping that matches the edition. Verify release terms independently. Keep only relevant rows in small local files.

## Review

* `queries` chooses the focal record IDs. Every opposite-side candidate is scored. The top five and their source references are shown even if none reach the review threshold. At tied display boundaries, record ID orders the list. The benchmark uses pessimistic ranks at ties.
* Text sources may have explicit `links` containing case IDs. Other links use an exact identifier or a two-word alias with normalized spelling and a similarity cutoff of 0.91. Normalization is Latin-script oriented. Snippets can refer to a different event or person. Check all links. Date extraction recognizes ISO dates, US numeric dates and English month-day-year dates. Document dates never change the score.
* For a review without a missing-person comparison, set `subjects` as in [oversight.json](example/oversight.json). Only explicitly listed document references enter each subject timeline. Questions search **all** documents in the manifest. Keep separate matters in separate folders.
* `questions` retrieve up to five verbatim sentence spans with BM25, a term-ranking method. Offsets are characters into whitespace-normalized text. The local helper `python3 -m coldcase.assist private/review/review.json /path/to/local.gguf` optionally uses an installed llama.cpp `llama-completion` with offline mode. Use only trusted local models and executables. It can suggest review categories for source passages in a separate suggestions.json. It cannot author new evidence, change scores or decide a ruling. Invalid responses fail closed. Only the interface and output checks were tested with a stub. Model quality has not been evaluated.
* An image index can come from an analyst-selected imagery catalog or a local aerial survey. Retain the original imagery reference and acquisition date. No pixels are requested or analyzed.

## Refresh

`python3 -m coldcase watch path/to/manifest.json --out private/review --seconds 3600 --online` polls explicitly configured public URLs and local files. Default local refresh is 30 seconds. Online refresh is at least hourly. HTTP redirects and credentialed URLs are rejected. Restrict URLs to approved public hosts yourself. Do not use third-party manifests or put case details or secrets in requests. No case data or queries are appended. The configured publication date is analyst supplied. For rolling feeds, update it as releases change. A digest mismatch or parse failure stops that refresh. Save previous versions separately for a historical audit. No monitoring starts automatically.

Limit per source is 32 MiB. Filter large files locally before ingestion. This prototype uses in-memory comparisons per query. It does not implement a distributed index, general website crawling, OCR or a records-request service.
