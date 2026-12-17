# What a five-record search found in 100 resolved cases

17 December 2026 · Historical replay · [Study design](../HUNDRED.md) · [Results by case](results.json) · [Scoring rule](../../coldcase/rank.py)

**The correct record appeared in the first five for 13 of 31 documented pairs (41.9%).** Time and distance alone found 9. The remaining 69 searches tested what the tool did when the person was recovered after the archive closed. Two triggered false alerts. Across all 100 searches, only **one of six alerts** pointed to a documented partner.

**Use the ranking only for private research.** The automatic rule gave a reviewer five apparent false leads for one correct lead in this sample. It is unsuitable for automatic referrals. No new case was solved, no one was contacted and this study does not assess manner of death or misconduct.

## What was measured

The sample contains 100 distinct, later-resolved missing-person records. Only 31 have a documented counterpart in the 2020 archive. The other 69 are genuine controls. A study of 100 paired searches would still need 69 more pairs. We excluded the three pilot queries from enrollment. All usable records stayed in the candidate pools. A second draw of 100 named recoveries tests name coverage. It overlaps the first sample by three.

| Starting record | Cases | First | Within five | Mean reciprocal rank | Median rank when eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| Missing, time and distance | 31 | 4 | 9 | 0.225 | 16 |
| Missing, adding age and recorded sex | 31 | 6 | **13** | 0.299 | 8 |
| Recovery, time and distance | 31 | 2 | 7 | 0.157 | 21 |
| Recovery, adding age and recorded sex | 31 | 5 | **11** | 0.250 | 18 |

Both methods found seven of the same pairs within five. The additional fields brought six in and pushed two out. The top-five difference is 12.9 percentage points. With only eight disagreements, an exploratory two-sided exact sign test gives p = 0.289. The gain is uncertain. A descriptive 95% Wilson interval for 13/31 spans 26.4% to 59.2%. These intervals cannot correct for selection bias or errors in the labels.

Two archived recovery dates precede recorded last contact by 63 days (P22) and 204 days (P27). Both contribute zero to retrieval and reciprocal rank in both directions. Among 29 date-eligible pairs, 12 had city points over 100 km apart and four of those reached the top five. Seven pairs had non-overlapping age intervals even allowing for elapsed time. P21 moved from 20th to 976th. Its recorded age was 38 at last contact and the recovery estimate was 55–70 less than two years later. P02 fell from second to 45th when the records disagreed on sex. These descriptive checks were made after scoring. The data and weights were left unchanged.

## Review alerts

| Test | Correct | Apparent errors | No alert |
| --- | ---: | ---: | ---: |
| 31 paired searches | 1 | 3 | 27 |
| 69 later-recovery controls | — | 2 | 67 |
| Same 31 pairs searched in reverse | 1 | 6 | 24 |
| Paired searches with the correct answer removed | — | 3 | 28 |
| Reverse searches with the correct answer removed | — | 9 | 22 |

The control false alert rate was 2/69, or 2.9% (95% Wilson interval 0.8%–10.0%). The 67 abstentions do not count as identifications. A wrong alert assumes one correct partner per person and no earlier separate recovery in a control. The yield of one in six depends on the chosen mix of cases. Reverse and withheld tests reuse people. Never add them to the primary denominator.

## Evidence and uncertainty

| Basis for linking published outcomes to archived rows | Pairs | First | Within five | Time and distance within five |
| --- | ---: | ---: | ---: | ---: |
| Both registry identifiers published | 8 | 1 | 2 | 1 |
| Published recovery identifier plus named, dated missing record | 6 | 3 | 4 | 3 |
| Recovery day and location linked through public accounts | 17 | 2 | 7 | 5 |

The subset with an explicit recovery ID yielded 6/14 within five. The last group involves judgment. Some locations match at county or nearby town level and some disappearance dates are approximate. Selection by date and place can favor methods using these fields. We excluded one contradictory published cross-reference before the lock because the linked recovery described an incompatible case. Treating it hypothetically as an additional miss would give 13/32 (40.6%). This is a sensitivity check only.

Public evidence includes the [Doe Network assisted register](https://doenetwork.org/cases/closed.php), its [annual lists](https://www.thedoenetwork.org/closed2025.php), [Charley Project resolutions](https://charleyproject.org/case-updates/resolved), [Othram](https://dnasolves.com/), the [DNA Doe Project](https://dnadoeproject.org/), public agencies and local reporting. Examples include [Juneau Police’s dated confirmation for P02](https://juneau.org/police/jpd-psa-individual-view/entry/117168), [the laboratory report giving both IDs for P22](https://dnasolves.com/articles/jaymie-renee-west-california/) and [the university’s recovery chronology for P27](https://www.siue.edu/news/2025/07/IllinoisStatePolicePartnerswithSIUEonColdCases.shtml).

**Enrollment.** We screened 1,689 sections of the 2021–26 annual registers. From 2,133 Charley Project index entries, 417 had a first and last name hit. Requiring a unique matching last-contact date yielded 319 distinct archived missing rows. The later-recovery screen flagged 96 possible controls. It required language describing physical recovery in 2021 or later and rejected uncertainty or earlier recovery cues. Review excluded 17 for ambiguity, timing or other eligibility problems. We took the first 69 of 79 in hash order. For the paired set, we also examined 53 potentially relevant laboratory reports and other public records. Source counts overlap. This search was selective, with no exhaustive denominator for all potential pairs.

**Time and blinding.** Inputs are frozen on May 19, 2020. Listing, confirmation or reporting years on outcome sources are proxies where the first lead is unavailable. The person assembling labels knew outcomes. There was no independent label custodian. The [design](https://github.com/monsieurmurdoch/coldcase-link/commit/f9a5663) and [cohort](https://github.com/monsieurmurdoch/coldcase-link/commit/39e18d5) were committed before scoring. No model, identifier, name or resolution text entered the comparator. This tests recovery of a documented link from selected records. It cannot show that a researcher would have solved the case first.

## A separate question about archive coverage

Of 205 eligible named recoveries, 100 were selected in hash order. **Seven** published first/final token combinations appeared in the missing-person pool (95% Wilson interval 3.4%–13.8%). Two matched multiple rows. Six had an eligible date and two appeared within five, versus zero for time and distance. Both top-five hits were among the three shared pairs. Names were checked only after ranking. A name collision can be coincidental. Aliases, punctuation, composite surnames, spelling changes and incomplete archive coverage can hide real matches. Absence of a name should never be taken as proof that no report exists.

## Reproduction

Run from the repository root with Python 3.10 or later. The standard library is sufficient.

```sh
python3 -m unittest discover
python3 -m coldcase.expanded --check
```

The replay reads the [May 2020 mapping archive](https://github.com/JSeibel55/The-Lost-People/tree/afc94202ca181437a61158e6b564d32d0e87ec65), a third-party NamUs derivative, and checks its SHA-256. Supply `--archive /path/to/city_geojson.json` for offline use. The file contained 16,655 missing and 10,147 recovery rows. The frozen filters retained 16,651 and 10,142. [Pilot scoring details](../PROTOCOL.md) apply unchanged. Rank ties count against the answer. The conservative alert requires at least 70 points, an eight-point margin, matching recorded sex and known compatible ages.

The [primary roster](cohort.csv) and [coverage roster](coverage.csv) use SHA-256 over UTF-8 text. For a missing ID M, the query is the hash of `coldcase-link-100/M`. For recovery U and query digest Q, the answer is the hash of `partner/Q/U`. Evidence is a digest of ordered source URLs separated by line feeds. Control years record recovery. Pair years record reported resolution or listing. Coverage keys hash `coldcase-link-coverage/U`, `year/registerID` and `name/recoveryDigest/first/last`. These are pseudonyms and integrity checks. Someone with the public data can reconstruct identifiers. Hashes do not verify the accuracy of a source. We do not distribute raw records, source dossiers or candidate lists.

For a separate check of coverage selection, supply local HTML copies of the [annual registers](https://www.thedoenetwork.org/closed2021.php) named `closed2021.php` through `closed2026.php` to `python3 -m coldcase.coverage_audit /path/to/registers`. It rebuilds the 100-row draw without printing names. The publisher can revise these pages. The main cohort used human review and cannot be independently regenerated from the repository alone.

A local replay took about three seconds including both directions, controls and the name audit, excluding acquisition. There were no paid data purchases or paid scoring API calls. Research and verification time were not separately metered, so total cost is unknown. Before changing any weight, set aside a fresh cohort with independent review. Prioritize source coverage and dates that distinguish last contact from report filing.
