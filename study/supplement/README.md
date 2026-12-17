# What historical records added to four searches

17 December 2026 · [Reproduction code](../../coldcase/supplement.py) · [Neutral results](results.json) · [Original study](../expanded/README.md)

**A missed disappearance could be reconstructed from local reporting.** In one replay, time and distance alone ranked the documented recovery first among 6,585 eligible records. The full rule put it first, fourth or seventh depending on which age we entered. The automatic threshold never flagged the correct record.

This is a selected, retrospective follow-up to four records in the original study. We knew the resolutions and selected these cases for accessible source material. All four identities had already been established by others. These results cannot be counted as new identifications, independent trials or evidence that a previously unknown lead would have surfaced at the time. The original benchmark and scoring formula remain unchanged.

## R006 · A missing report outside the archive

The 2020 file had no literal first and last name match for this published identity. Researchers later described a police report closed in 1993 after a caller claimed to be the missing woman. The [forensic team’s account](https://www.mdpi.com/2673-9461/6/1/1) explains that they found the newspaper coverage **after** identification. An absence from a registry can reflect a past administrative decision.

We reconstructed one disappearance from Clarksville, Tennessee, on December 24, 1992, with recorded sex female. Clarksville Now’s reporting of March 11, 2022 and November 2, 2023 draws on local Leaf-Chronicle coverage from the time. We used those later accounts and the forensic report. We did not inspect the original clippings. This tests how much the reconstructed facts could help **if found**. It does not test automated newspaper discovery or prove those fields were searchable online in 2020.

The recovery was 34 days later, about 226 km between archive city points. The recovery age estimate was 30–50. Clarksville Now reported 25, and the forensic paper reported 26. We retained both and tested withholding age.

| Age input | Rank among 6,585 recoveries | Reverse rank among 4,362 missing records including the added row | Time and distance only, both directions |
| --- | ---: | ---: | ---: |
| Unspecified | 1 | 1 | 1 |
| 25 | 7 | 8 | 1 |
| 26 | 4 | 5 | 1 |

A subsequent sensitivity test varied the day across all 31 days in December while leaving age unspecified. The forward rank stayed first on all 31 dates. These are variations on one case. The same result could change when more supplementary rows compete. We did not choose an age or revise the rule based on the ranks. A reproducible result would still require independent evidence before action on a real case.

## R064 · A court filing can corroborate one side

A [King County prosecutor’s summary, Count XXIV, PDF page 82](https://www.microtrace.com/wp/wp-content/uploads/2013/09/GreenRiverProsSummary.pdf#page=82) from 2003 gives a discovery date and approximate age. The document contains disturbing material. Among valid recoveries, just one shared the date nationally. County and recorded sex agreed. The approximate age of 15 fell within the archived range of 12–18. The filing supplied additional descriptive details but no name. The [later identification](https://dnadoeproject.org/case/bones-10-84-054800-jane-doe-1984/) yielded no literal first and last name match in the missing pool. The filing corroborated the recovery without producing a missing row to evaluate.

## P01 and P18 · Testing a reported time of death

We searched from each recovery toward missing records. For this sensitivity check only, we removed rows with last contact after a hypothetical latest death date and kept all earlier dates. The original ranking formula then applied unchanged. This operation can discard the truth when estimates or reported dates are wrong. It should not become an automatic exclusion rule.

| Source and scenario | Published by May 19, 2020? | Eligible before → after | Full rank | Time and distance rank |
| --- | --- | ---: | ---: | ---: |
| P01 · [WBRZ, November 2019](https://www.wbrz.com/news/calcasieu-parish-coroners-office-working-to-identify-severed-head/) · about six weeks before discovery | Yes | 14,647 → 14,569 | 458 → 444 | 48 → 35 |
| P18 · [Orlando News, December 2024](https://www.orlando-news.com/2024/12/19/ocoee-police-seek-help-identifying-human-remains-found-in-field-near-turnpike/) · by the end of 2014 | **No** | 13,257 → 12,518 | 537 → 376 | 21 → 4 |

P01’s four- and eight-week variants yielded full ranks of 450 and 442. Only six weeks was reported. P18’s estimate was published before the 2025 identification announcement but years after the archive. It belongs to a later-information scenario. Age 89 at last contact disagreed strongly with the recovery estimate of 40–60. This helps explain the large difference between the two rankings. Neither full ranking reached the top five.

## Other document checks

We also tested how to distinguish a corroborating document from a source that could have provided a lead. These checks use fields transcribed from public records with known outcomes. They do not change the locked results.

* A dated municipal bulletin matched P01’s age of 58. A county missing-person entry matched P18’s age of 89 and last-contact date. A page that is still online can describe a resolved case.
* A state cold-case register corroborated P05’s disappearance year and recovery county in Utah. The version reviewed already contained the answer.
* A separate memorial notice published after a 2022 identification described a death in Louisiana on December 5, 1981. Zero usable recovery rows in the frozen file had that exact date. Registry dates could differ. The death date is not the publication date. Treating it as such would let later information enter the historical test.

The assertions in `document_checks` compare supplied fields with the full historical archive. They do not fetch live records. The source index, including name-bearing links and direct agency bulletins, is local.

## Reproduce

From the repository root with Python 3.10 or newer, run

```sh
python3 -m unittest tests.test_supplement
python3 -m coldcase.supplement --check
```

For an offline replay, add `--archive /path/to/city_geojson.json` to the second command. The module checks the original archive hash and both roster hashes, locates the evaluated rows through their locked pseudonyms and compares all outputs with the saved results. The input facts are manually transcribed. Reproduction checks the arithmetic and records, not the source interpretation. Candidate lists and the private source index stay out of the public repository.
