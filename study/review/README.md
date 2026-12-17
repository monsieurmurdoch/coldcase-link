# What a second review can establish

17 December 2026 · [Comparison rules](PROTOCOL.md) · [Counts](results.json) · [Private review tool](../../coldcase/death_review.py)

We selected eight previously reported U.S. deaths with an initial suicide determination and a concrete challenge. Six were in named municipalities below 25,000 in 2020. One was in a rural county whose entire population was below 25,000. The last was outside a small city whose population serves as a geographic reference only. Some small municipalities are in large metropolitan areas. The series includes both historical reversals and examples in which outside review weakened the homicide hypothesis.

## How the evidence changed

* In one file, an inquest found homicide. A prosecutor separately declined charges at the time. The evidence needed to identify someone under criminal standards was a distinct question.
* In another, a medical opinion changed to undetermined and the criminal proceeding ended in a no-contest plea to negligent homicide. That disposition alone cannot determine intent.
* In a disputed medical record, contemporaneous court testimony and later reporting described different conclusions. The review retained the conflict pending a signed amendment history. The defendant was acquitted.
* One recorded observation could be checked against a video review, its stated clock offset and an interview. The corrected interval still contained the disputed log entry. Investigators reported that the check had not taken place. The access evidence weighed against third-party entry.
* In one case, a second expert revised a critical physical finding after seeing the earlier medical record while retaining a different opinion about the proper classification.

These observations concern different questions. No percentage of erroneous suicide rulings can be estimated from these cases. A changed record, inadequate investigation, suicide, homicide and intentional misconduct require distinct evidence. No referrals or new medical determinations resulted.

## Reading the counts

The counts describe a manual reading of available records on the review date. The single record label summarizes the most informative medical or inquest status found for each file. “Uncertain” includes reported undetermined or unknown classifications, including an amended autopsy where the latest filed certificate was unavailable. “Certificate unverified” indicates a conflict between the original medical assessment and later inquest terminology without a verified final certificate. “Conflicting reports” records a direct disagreement over the subsequent designation. “Suicide retained” reflects the latest supported medical position. Proceedings summarize a separate event selected for comparison. A case can have additional proceedings. These counts are neither complete legal histories nor verified ground truth.

## Run a private review

```sh
python3 -m coldcase.death_review example/series.json
python3 -m coldcase.death_review example/series.json --html private-series.html
python3 -m unittest tests.test_death_review
```

For real work use an access-controlled folder **outside** the repository or an ignored local directory. The optional HTML contains case material and uses exclusive creation. The command prints only aggregate counts for recognized categories. Keep even these counts private if they could identify a person through a small subgroup. No network calls are made. The [fictional input](../../example/series.json) is a schema example. Its placeholder references do not contain evidence.

Source zero documents the population benchmark. Each note must include at least one other source by numeric index. Two URLs with different page fragments on the same report count as one document. Multiple documents may rely on the same interview. A human reviewer still needs to check independence, context, dates and whether the linked evidence supports each claim. The checker verifies format, scope, dates and references only. It never ranks people or estimates a homicide probability.

Optional clock data take two minute-resolution timestamps on the same date, the estimated seconds a camera ran fast and an independent local log time. The correction subtracts the offset from both endpoints and rounds displayed times to the nearest minute. It cannot show what happened off camera. Do not use it across midnight, timezone changes or a drifting clock without separately reconstructing the timebase.

We publish only counts, software and fictional examples for this series. The case-level documents and notes are local. The public can reproduce the checks on the example but cannot independently regenerate the eight judgments from this repository.
