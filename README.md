# Coldcase Link

An offline Python tool for comparing public missing-person and unidentified-person records and auditing death investigations. It produces a private HTML review and a machine-readable evidence file. Two historical experiments use a frozen archive.

**[100-case experiment](study/expanded/README.md)** · Among 31 documented pairs, the correct record appeared in the first five 13 times. Time and distance alone found 9. The other 69 searches were later-recovery controls. Five of six automatic alerts across the 100 searches were apparently wrong. Keep results private and verify every lead independently.

The earlier [three-case pilot](#reproduce-the-historical-test) found all three within five. Its cases were excluded from the expanded sample. Neither study identifies a new person.

## Follow-up studies

* [Eight small-town death reviews](study/review/README.md) separate original rulings, later reviews, court outcomes and evidence about the quality of the investigation. Validate source references or produce a private report with `python3 -m coldcase.death_review example/series.json`.
* [What historical records added](study/supplement/README.md) tests newspaper reporting, a court filing and time estimates, with additional checks against agency records and an obituary. Replay with `python3 -m coldcase.supplement --check`.

## Try it

Use Python 3.10 or newer from the repository root. The core has no package dependencies. No API key or local model is required.

```sh
python3 -m coldcase demo
python3 -m coldcase review example/oversight.json --out private/oversight
python3 -m unittest discover -v
```

Open `private/demo/review.html` or `private/oversight/review.html` in a browser. Both examples are fictional. JSON versions are saved alongside the reports. The first example links a registry, text archives, an image footprint and homicide statistics. The second examines conflicting sources about a timeline without searching for people.

For your own work, copy **only the example inputs** into a private directory. Read the [source guide](SOURCES.md) and [investigation review guide](REVIEW.md). A local watcher regenerates the report when its contents change.

```sh
python3 -m coldcase watch example/manifest.json --out private/watch --seconds 30
```

Stop with Ctrl-C. Only trusted sources explicitly listed in your manifest can be requested with `--online`. No background service is installed. There is no public lead board, automated reporting, facial recognition, suspect ranking or homicide probability.

## Reproduce the historical test

```sh
python3 -m coldcase.expanded --check
python3 -m coldcase.study --check
```

Each command downloads a 15.6 MB historical GeoJSON file from a fixed GitHub commit, checks SHA-256, runs locally and compares the result to the checked-in [expansion](study/expanded/results.json) or [pilot](study/results.json) counts. For a fully offline run supply `--archive /path/to/city_geojson.json`. The repository contains no bulk case data. If the source disappears or changes, verification fails. Do not substitute a live registry.

| Pilot | Eligible recovery records | Time and distance only | With age and recorded sex | Strict review flag |
| --- | ---: | ---: | ---: | --- |
| A · California, 1981 | 9,052 | 3 | **2** | No |
| B · California, 1998 | 5,371 | 27 | **5** | No |
| C · New Hampshire to Massachusetts, 2011 | 2,302 | 1 | **1** | Yes |

These are ranks, with 1 best. Each search began with 10,142 usable recovery records. Earlier recovery dates were excluded for that query. In all, five competing records ranked ahead of or tied with the known matches. Mean reciprocal rank was 0.567. The simple baseline already retrieved two within five. No significance or general accuracy follows from three cases.

| Direction | Top 1 | Top 5 | Correct flags | Wrong flags | Flags after removing the partner |
| --- | ---: | ---: | ---: | ---: | ---: |
| Missing → recovery | 1/3 | 3/3 | 1/3 | 0/3 | 0/3 |
| Recovery → missing | 1/3 | 2/3 | 1/3 | 0/3 | **1/3** |

Reverse ranks were 6, 4 and 1. The reverse runs use the same people. Removing C’s counterpart caused another record to pass the threshold. This is precisely why the output is private and a reviewer needs independent evidence. Withholding assumes a single true counterpart. This is not an estimate of the false-positive rate in the general population.

### What was known when

* Inputs come from [JSeibel55 and contributors’ May 2020 archive](https://github.com/JSeibel55/The-Lost-People/tree/afc94202ca181437a61158e6b564d32d0e87ec65), a third-party derived NamUs mapping project. It contains 16,655 missing and 10,147 unidentified rows. Four and five rows respectively fell outside validation or time limits. The archive covers a subset of cases with locations. City points are approximate.
* The [Doe Network assisted resolutions register](https://doenetwork.org/cases/closed.php) supplied the three [outcome pairs](study/pilot.csv). It reports submissions in January 2025, September 2022 and November 2023, respectively, with agency confirmations in February 2026, January 2024 and February 2024. Its [2026 list](https://www.thedoenetwork.org/closed2026.php) and the archive give April 1 for A, while the assisted register gives April 19. The archived date and a four-year age discrepancy were preserved. [Othram independently describes the DNA confirmation of B](https://dnasolves.com/articles/donald-raymond-loar-california/). We did not independently obtain the original agency files for A or C. Neither the cause of death nor credit for solving the cases is inferred.
* A researcher knew the outcomes when picking this cohort. The [protocol](study/PROTOCOL.md) and [comparison code](coldcase/rank.py) were committed before the first ranking. The comparator sees only dates, city coordinates, recorded sex and age ranges. The evaluator looks up answers separately. No model or internet search participates in ranking. It is possible that earlier leads existed outside the cited register.
* The first local replay took about 0.30 seconds excluding acquisition. A clean network replay took about 3 seconds. No paid API calls were involved. Manual sourcing and review were not timed separately, so the end-to-end research cost is unknown.

To extend the test, use a separate outcome CSV with the same columns as `study/pilot.csv` and `python3 -m coldcase.study --labels private/cohort.csv`. The current harness accepts additional pairs present in this specific archive with reported leads after its cutoff. A future test of 100 positive pairs still needs 69 further verified pairs and independent label review. Do not choose more cases by searching for high scores.

## Scope and contributions

The review tools accept exports and selected text, including simple HTML. They do not bypass access controls, poll private police systems, perform image interpretation or automatically obtain every source. Work with sources you are authorized to access. Do not submit names, personal data, case evidence, sensitive URLs or live leads in issues, pull requests, commit messages or logs. Use fictional examples for defects. For a real lead, follow [NamUs guidance](https://namus.nij.ojp.gov/frequently-asked-questions) or the agency’s official channel after careful review.

[MIT license](LICENSE) applies to the original software and examples. It grants no rights in third-party datasets, images or source material. Independent project with no agency affiliation.
