# 0329 · Can crow sound tell that a raptor was around when nobody said so?

*Changed by an [audit](AUDIT.md) on 2026-12-17: 77 raptor outings had been
labelled "no raptor". The table now uses the corrected labels.*

**Not shown.** On short outings, crow calls ranked an observer's raptor outings
above their others 54.8% of the time, where chance is 50% (95% interval 43 to
66%, 43 held-out observers). Background sound without crows did as well, 55.7%.
The planned bar was 58%. Over all complete checklists, with every one of 388
observers scored in turn, calls gave 52.8% (49 to 57%) and background 53.8%.

The short-outing test was much too small to say "no" by itself. The larger one
makes a clear change on half of raptor outings unlikely. It could miss one on a
quarter of them and would miss one on a tenth. That is possible, since a listed
raptor may never have been near the crows.

[Plan](PLAN.md), written before the checklists were fetched ·
[First results](results.json) · [Corrected results](audit.json) ·
[Later looks](exploratory.json) · 2026-12-17

## What was measured

Every Macaulay recording belongs to a checklist of what the observer saw on
that outing. It is filled in whatever the crows sounded like, so it labels the
sound without anyone interpreting it. 4,182 outings from 710 observers had
usable crow calls and usable quiet. Each observer is compared only with
themselves. Windows in which a raptor can be heard were dropped.

| Held-out observers, corrected labels | Short outings (43) | All complete (196) |
|---|---:|---:|
| **Calls** | **0.548** (0.433 to 0.660) | 0.555 (0.503 to 0.606) |
| Background, no crow | 0.557 (0.448 to 0.664) | 0.525 (0.470 to 0.580) |
| Calls less background | −0.009 (−0.169 to 0.147) | +0.030 (−0.037 to 0.094) |
| Calls, circumstances removed | 0.504 (0.390 to 0.618) | 0.508 (0.457 to 0.561) |
| No sound, circumstances only | 0.577 (0.466 to 0.684) | 0.740 (0.696 to 0.783) |
| *Calls, as first published* | *0.587 (0.473 to 0.696)* | *0.527 (0.473 to 0.581)* |

The 0.555 leaves out chance, but it is a lucky split of the observers. Over 100
other splits the middle value is 0.522, and background gives 0.538.

Short outings lasted 30 minutes or less and covered 1 km or less. That was the
planned test. Circumstances are crow count, length, distance, number of
species, month and hour.

The length of the outing and of the species list say far more about a raptor
than the crows do: the number of species alone ranks raptor outings first 73%
of the time. With those removed, no sign of a raptor is left in the calls.

A separate score for mobbing and scolding, which never saw a checklist, was no
higher on raptor outings: 0.502 (0.466 to 0.539, 388 observers).

## The positive control

It passed as planned. The frozen 0109 crowd score followed the number of crows
the observer reported, within observer: rank correlation 0.136 (0.064 to 0.207,
200 observers).

It is weaker than it looks, for two reasons. The score was trained on calls
from 616 of these outings. Without them it still passes, 0.110 (0.031 to
0.188). And the same score read from crow-free windows follows the count just as
well, 0.099 against 0.096, on recordings it had not learned from. So it partly
reads something in the whole recording. The audit could not settle what. Season
and the kind of outing do not explain it. The place may, in part.

## Limits

- **The planned test came out far smaller than expected.** The plan assumed a
  third of short outings would list a raptor and 128 held-out observers would
  have both kinds. 24% did, and 43 observers had both. It could see 0.66 four
  times in five, not the 0.595 in the plan. That takes alarm calls on half of
  the raptor outings.
- A raptor on the list may have been a mile off and an hour later. That hides a
  difference and cannot create one. With alarm calls planted in half of the
  raptor outings the larger test always found them. In a quarter it found them
  63 to 87% of the time, and in a tenth 9%.
- The model was fitted on averages over each recording. Scoring each outing by
  its most telling window did no better.

## Running it again

`crowgpt/.venv/bin/python experiments/0329-who-else-was-there/run.py`, then
`explore.py`. The checklists need `fetch.py` and a key, about nine hours. These
two give the first published numbers: `checklists.py` still misses raptors
entered as a subspecies or as "hawk sp.". `audit.py` gives the corrected ones.

## What changed

No model or feature. Do not offer "a hawk may be near" from crow calls on the
strength of archive recordings. Do not use checklists as raptor labels again
without a time for the sighting. Match subspecies and "sp." codes, not only full
species. The 0109 crowd score should be checked against crow-free sound, on
recordings it was not trained on, before it is described as counting crows from
their calls.
