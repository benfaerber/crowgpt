# 0488 · Who was in view?

At nine chaffinch territories observers saw a female on one
predator playback visit but missed her on the other. The male
rain-called on **9/9 visits with a sighting, 1/9 without**.
In the eight territories with different outcomes the response
always went with the sighting. Four were crow visits and four
were hawk visits. The original work reported more calling with a
female visible. Pairing the visits brings that association into
particularly clear focus.

[Plan](PLAN.md) · [Exact counts and sensitivity checks](results.json)
· [Code](chaffinch_audience.py) · [What the chaffinch heard](../0487-what-the-chaffinch-heard).
Run `python run.py` with NumPy and SciPy and the four local tables.
The analysis reuses published data and the known direction of
the association.

## Predator playback

Twenty territories each had three visits. Each trial began with a
singing male. Record whether he produced a rain call by 360 s and
whether observers saw a female nearby. Individuals were unmarked.
The first two columns describe all visits, the last two the nine
territories where female visibility differed between predators.

| Playback | With sighting | Without | With sighting, paired | Without, paired |
|---|---:|---:|---:|---:|
| Hawk | 5/7 | 5/13 | 4/4 | 1/5 |
| Crow | 7/8 | 1/12 | 5/5 | 0/4 |
| Control | 1/6 | 1/14 | — | — |

Require a first call strictly before second 300 in those nine
pairs and the counts become **8/9 versus 0/9**, still four
differences each way by stimulus. A response at exactly 300 s
does not count under this definition. This check deals with late
starts in the follow-up minute.

## Fix the response totals

Each territory keeps its own number of responses. So does each
stimulus. Enumerate all possible binary response tables with
those margins. Count the coincidences between calling and a
sighting. Under additive log odds by territory and stimulus,
conditional on measured covariates, tables satisfying these
margins have equal probability. For an extra crow effect hold the
total coincidences fixed too, counting just those on crow visits.

| Test | Observed | Expected | Tables | One-sided tail |
|---|---:|---:|---:|---:|
| Sighting, all stimuli | 13 | 9.12 | 20,940 | .0110 |
| Before 300 s | 12 | 7.98 | 19,371 | .0039 |
| Omit territory with month discrepancy | 13 | 9.15 | 11,550 | .0133 |
| Only the two predators | 12 | 8.00 | 792 | .0051 |
| Extra crow effect, all stimuli | 7 | 5.95 | 214 | .0607 |
| Extra crow effect, two predators | 7 | 6.25 | 4 | .2500 |

For the first comparison each leave-one-territory-out tail was
.0011–.0236. With only the two predators, 12 territories had
different response outcomes. Fixing how often each predator
elicited the response leaves 792 assignments, only four at the
observed maximum. The larger apparent audience association in the
crow condition alone has much weaker support. The exact counts
are model-based. Visibility was observed during trials, durations
could vary with calling, and the sighting has no timestamp.
Female movement in response to a call could contribute. We do
not know if the same male was observed twice or whether the
female was his mate.

## What about other settings?

**Natural observation.** Five territories, 40 sessions and 169
observation blocks, each nominally ten minutes. Use any detection
in the block. Predator detection included alarm calls of other
species. After holding session and predator response counts fixed,
25 rain-call blocks coincided with female sightings against 22.72
expected (p = .163). Also adjusting for another singing male
gave .166. The association with predator detection given female
visibility was strong, 18 against 12.21 expected (p = .000046).
The joint count was fixed under both constraints. Restricting
to the 32 sessions with four blocks, as in the methods, gave
p = .688 for female and .000176 for predator detection. The
published analysis used the fraction of a block with a sighting.
Our binary version cannot test the same dose relationship.

| Natural blocks with rain calls | No predator detected | Predator detected |
|---|---:|---:|
| No female detected | 25/107 | 7/9 |
| Female detected | 14/42 | 11/11 |

**Conspecific playback.** In 45 other visits to 15 territories
with song, rain calls and control playback, verify all pre-trial
and during/after rain-call flags against 315 phase records.
Initial distance, playback amplitude and time to broadcast
also match. The visibility fields disagree in **eight trials**.
All seven phase rows say yes where the summary says no. Both
sources agree on the other 37. Use both readings separately.
With responses per territory and stimulus and coincidence
with pre-trial rain-calling fixed, female overlap was 3 vs
3.73 expected by the summary, 6 vs 5.97 using the phase table.
Pre-trial overlap alone was 5 vs 4.45 and 6 vs 6.11. The
inconsistency concerns this separate experiment only.

## What changed

Within-territory comparisons of predator visits are more
informative about female visibility than predator identity.
The same coincidence test is weak in the natural observations.
A replication should record who was present **before** the call
and how that individual behaved after it. The present data
cannot settle whether a female was the intended listener.
