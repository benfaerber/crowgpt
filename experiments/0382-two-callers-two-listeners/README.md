# 0382 · Two callers and two listeners

**Only five quartets met the matching requirements.** The main sound
features matched two of five. Both callers directed the longer rumble
to the same elephant in all five quartets. That last comparison was a
secondary check. Four quartets could be formed without reusing any
animal and four of the five longer calls went to the younger recipient.

[Plan](PLAN.md) · [Scores](results.json) ·
[Age follow-up](../0383-rumbles-and-age/PLAN.md)

## What can be compared?

A and B each call to both X and Y. Each caller must be in the same
behavioral context for both calls. Contexts can differ between A and B.
Keep the two callers on disjoint dates. This is a demanding test of
a *shared* acoustic distinction and could miss a private cue.

The study measured 469 wild African elephant rumbles. The 437
high-certainty observations have 99 callers, 115 recipients and 207
directed links across 151 dates. The largest column below counts the
maximum number of quartets that share no animal in any role.

| Requirement | Quartets | Call combinations | Largest disjoint set |
|---|---:|---:|---:|
| All four directed links | 13 | 48 | 7 |
| Also disjoint dates between callers | 12 | 40 | 6 |
| **Also same context for each caller** | **5** | **6** | **4** |
| Also one common context across both callers | 2 | 2 | 2 |
| Main test with each caller's calls on one day | 0 | 0 | 0 |

Requiring high certainty of context left all five. Including the 32
less certain caller labels increased the five to six. The primary set
used only 21 calls, 19 links and 19 dates from 18 individuals. The
recording file labels were all different. A file label can itself
denote an excerpt of a longer recording.

## Five assignments

For each caller subtract the acoustic measurements toward Y from
those toward X. A positive cosine between the two differences means
the real assignment gives a closer match than swapping recipients
for one caller, using squared distance. Each column below is the
fraction of correct assignments within the quartet. Only the last
row has two eligible four-call combinations.

| Callers | Recipients | Contexts | Cepstral | Spectral | Duration |
|---|---|---|---:|---:|---:|
| 3, 4 | 1, 2 | Greeting, contact | 1 | 0 | 1 |
| 5, 6 | 7, 8 | Both greeting | 0 | 0 | 1 |
| 9, 14 | 11, 13 | Both greeting | 0 | 0 | 1 |
| 12, 14 | 10, 11 | Greeting, contact | 0 | 1 | 1 |
| 16, 18 | 15, 17 | Greeting, contact | 1 | ½ | 1 |
| Equal quartets | | | **40%** | **30%** | **100%** |

Numbers identify anonymized animals. We used the twelve means of
cepstral components and separately the 74 spectral ones, each
scaled by its sample standard deviation over the 437 calls. Mean
cosines were −.163 and −.011 respectively. The component bases
came from the original study. No classifier was fit. For log
duration only the ordering matters. Three measurements enter more
than one four-call comparison counting multiplicity.

Within caller, four separate dates with two observations per listener
were available for only four caller, context and recipient-pair
combinations from three callers, all greeting. Using daily means,
averaging across the two assignments of dates and then combinations
gave 75% with either feature set and 70.8% with duration. Dropping
context increased the design count to eleven.

## Reproduce

```sh
d=experiments/0382-two-callers-two-listeners
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/run.py"
"$py" -m pytest -q "$d"
```

Local inputs are three checked observational tables, joined on unique
call ID. The output omits the identity mapping and all raw recordings.

## What changed

A study with hundreds of calls can give only a few balanced comparisons
for a shared cue. The duration pattern deserves an age check and a
new sample with repeated receiver swaps for every caller across dates.
These observations cannot establish or disprove naming. They do not
test recognition or reanalyse the playback experiment.
