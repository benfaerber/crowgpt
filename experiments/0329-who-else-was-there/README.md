# 0329 · Can crow sound tell that a raptor was around when nobody said so?

**Not shown.** On short outings, crow calls ranked an observer's raptor outings
above their others 58.7% of the time, where chance is 50% (95% interval 47 to
70%, 40 held-out observers). That reaches the 58% bar, but the interval
includes chance, so it fails. Across all complete checklists, with five times the
observers, the calls scored 52.7% (47 to 58%) and crow-free background 53.2%.
The short-outing test was much too small to say "no" by itself. The larger one
makes an easily heard difference unlikely, though its labels are looser.

[Plan](PLAN.md), written before the checklists were fetched ·
[Results](results.json) · [Later looks](exploratory.json) · 2026-12-17

## What was measured

Every Macaulay recording belongs to a checklist of what the observer saw on
that outing. It is filled in whatever the crows sounded like, so it labels the
sound without anyone interpreting it. 4,182 outings from 710 observers had
usable crow calls and usable quiet. Each observer is compared only with
themselves. Windows in which a raptor can be heard were dropped.

| Held-out observers | Short outings (40) | All complete (197) |
|---|---:|---:|
| **Calls** | **0.587** (0.473 to 0.696) | 0.527 (0.473 to 0.581) |
| Background, no crow | 0.537 (0.422 to 0.649) | 0.532 (0.477 to 0.584) |
| Calls less background | +0.049 (−0.105 to 0.209) | −0.005 (−0.070 to 0.062) |
| Calls, circumstances removed | 0.520 (0.401 to 0.631) | 0.499 (0.447 to 0.553) |
| No sound, circumstances only | 0.609 (0.491 to 0.719) | 0.748 (0.703 to 0.790) |

Short outings lasted 30 minutes or less and covered 1 km or less. That was the
planned test. Circumstances are crow count, length, distance, number of
species, month and hour.

The length of the outing and of the species list say far more about a raptor
than the crows do: the number of species alone ranks raptor outings first 73%
of the time. With those removed, nothing is left in the calls.

## The positive control

It passed as planned. The frozen 0109 crowd score followed the number of crows
the observer reported, within observer: rank correlation 0.136 (0.064 to 0.207,
200 observers).

It is weaker than it looks. In a check made afterwards, the same score read
from crow-free windows followed the count nearly as well, 0.101 (0.028 to 0.173)
against 0.131 for calls. The difference is +0.030 (−0.066 to 0.120). So the
score may partly be reading the place, or distant crows below the detector's
limit, and not only the calls.

## Limits

- **The planned test came out far smaller than expected.** The plan assumed a
  third of short outings would list a raptor and 128 held-out observers would
  have both kinds. 22% did, and 40 observers had both. It could see 0.66 four
  times in five, not the 0.595 in the plan.
- A raptor on the list may have been a mile off and an hour later. That hides a
  difference and cannot create one. The larger test could see 0.577 four times
  in five, as an average over outings where the crows mostly may not have met
  the raptor.
- The model was fitted on averages over each recording. A few alarm calls
  among many ordinary ones would be diluted.

## Running it again

`crowgpt/.venv/bin/python experiments/0329-who-else-was-there/run.py`, then
`explore.py`. The checklists need `fetch.py` and a key, about nine hours.

## What changed

No model or feature. Do not offer "a hawk may be near" from crow calls on the
strength of archive recordings. Do not use checklists as raptor labels again
without a time for the sighting. The 0109 crowd score should be checked against
crow-free sound before it is described as counting crows from their calls.
