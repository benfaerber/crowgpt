# 0327 · Can sound alone tell a flying caller from a perched one, on fresh recordings?

**Partly, and distance could explain much of it.** A rule trained on the existing
corpus and frozen ranked a flying bird's recording above a perched bird's 72%
of the time on recordings it had never met (95% interval 60 to 85%, p = 0.0005,
70 people with flying birds and 51 with perched ones). That repeats the earlier
lead of 0.70 from [0128](../0128-flying-vs-perched-caller/README.md) on a much
larger sealed set. It did not meet the full bar, which also asked the call to
beat the background by a margin clear of zero. That margin was 15 points with
an interval from -1 to 31.

A later check, not planned, points to a likely reason. Much of the score
depends on treble, which fades as a bird gets farther away. Using only 500 to
2500 Hz, where distance matters little, it fell by 14 points (6 to 22) to 0.59.
These recordings do not show that a crow changes its voice in flight.

**Audited.** The score was reproduced with separate code and the headline stands.
The audit adds that distance explains about a third of the gap here (none to
three quarters), and that the background margin was too uncertain to pass
reliably: it had a 45% chance at the gap seen. See [AUDIT.md](AUDIT.md).

[Plan](PLAN.md) · [Results](results.json) · [Exploratory results](exploratory.json) · [Rule selection](development.json) · [Detector check](detector.json)

## What was tested

The written remarks were shuffled and read without audio, tags or the
recordist, though many remarks name the species themselves. Each caller was
marked flying, perched, both or unclear. Labels were committed before any audio
was fetched. After a cap of 12 per person,
species and class, 388 recordings were eligible and 329 from 118 people gave a
usable call: 193 flying, 136 perched. Training used 618 corpus recordings from
280 other people. Their remarks were read the same way.

Each recording is the average of up to eight single calls, cut out, centred in
silence and set to one level. Scores compare recordings of the same species
whose calls stand within 6 dB of the same height above background. Each person
counts equally within a species and class.

| Planned test on the sealed recordings | Score | 95% interval | p |
|---|---:|---:|---:|
| **Calls, frozen rule** | **0.722** | 0.604 to 0.846 | 0.0005 |
| Background, same rule | 0.569 | 0.456 to 0.693 | |
| Background, rule trained on background | 0.645 | 0.516 to 0.774 | |
| Calls minus background, same rule | +0.149 | -0.013 to 0.305 | |
| Calls minus background, background rule | +0.073 | -0.060 to 0.216 | |

| Part of the bar | Met? |
|---|---|
| 1. At least 0.65, lower bound above 0.5, p below 0.05 | yes |
| 2. Beats the same rule on background, interval above zero | **no** |
| 3. Background-trained rule scores lower | yes, by point estimate only |

In development the calls scored 0.721 and background 0.663, so the sealed
result is what the corpus predicted. The chosen rule was a logistic regression
on averaged BirdNET embeddings of isolated calls.

## Are calls in flight shorter?

**Slightly, and it is not settled.** Width at half height passed its declared
one-sided test (p = 0.046), ranking 0.590 with an interval of 0.443 to 0.710
that includes no difference. Matched flying calls were 13 ms narrower. Measured
from onset to offset they were 37 ms shorter (0.615, p = 0.02). On calls of
known length, a 6 dB change in level moved the measured width by 5 to 10 ms
once the peak stood 9 dB up. The effect is therefore only just larger than
the instrument's own error. 0128 found no difference in 548 archive recordings.

## Declared extras

| Comparison | Score | 95% interval | People, flying / perched |
|---|---:|---:|---:|
| No level matching | 0.700 | 0.592 to 0.812 | 73 / 52 |
| Call height above background alone, unmatched | 0.597 | 0.492 to 0.695 | 73 / 52 |
| Never on this machine before | 0.652 | 0.401 to 1.000 | 17 / 12 |
| Already on disk, never asked this | 0.749 | 0.606 to 0.891 | 57 / 42 |
| Remark names one caller | 0.752 | 0.571 to 0.907 | 19 / 19 |
| Same person, same species | 0.759 | 0.631 to 1.000 | 8 / 8 |
| Common Raven | 0.769 | 0.547 to 0.946 | 41 / 12 |
| Carrion Crow | 0.744 | 0.443 to 0.972 | 8 / 11 |
| Eurasian Jackdaw | 0.684 | 0.392 to 0.914 | 16 / 11 |
| Rook | 0.625 | 0.307 to 0.933 | 10 / 9 |
| Hooded Crow | 0.517 | 0.104 to 0.870 | 5 / 9 |
| 15 timbre-free measurements | 0.671 | 0.554 to 0.785 | 70 / 51 |

Leaving out any of the three largest contributors gave 0.730 to 0.741. Ravens
carry most of the flying side. American Crow had too few people to score.

## Exploratory, after the score was known

None of this was in the plan.

- **The background under a call is not what the rule hears.** Clear calls
  were laid over background from other people's recordings, flying and perched
  in equal measure, 12 dB below the call. They still scored 0.672 (0.565 to
  0.783), against 0.684 over their own background. Changing the background's
  origin moved the score by 0.04, and changing the call's origin by 0.78. This
  used 214 recordings with loud calls.
- **Distance can imitate most of the effect.** Taking away the treble that
  200 m of extra air would absorb moved perched calls 83% of the way to the
  flying average. 100 m moved them 41%.
- **With the treble gone, the score drops on both sets.** The rule retrained
  on 500 to 2500 Hz scored 0.586 on the sealed set (0.449 to 0.731, p = 0.09),
  0.136 below the full rule (0.063 to 0.224). In corpus folds it went from 0.721
  to 0.630, a drop of 0.026 to 0.160. Within that band 100 m moves a perched
  call about 5% of the way. Something smaller may remain, since the corpus score
  stays above chance. BirdNET was not built for such narrow sound, and a real
  difference in treble would vanish too, so this weakens the voice explanation
  without ruling it out.
- In both the corpus and the sealed set flying calls had a lower spectral
  centre, less bandwidth and less flatness. All three fit a farther bird.

## Limits

- The task called these recordings never analysed. The database marks all
  7,221 as not downloaded, yet 5,625 already had a file under `data/species`,
  fetched for call-type heads, and some were used in 0276 and the named-crow
  series. Of the 329 scored, 109 had never been here. That part alone is too
  small to judge.
- BirdNET may have heard some of these recordings in its own training.
- One AI reader judged the remarks. A remark describes the recording and may
  not describe every call cut from it.
- In a third of recordings the background had to come from three-second windows
  that also held a crow, so it can contain a distant one.
- The 59 recordings lost to the crow gate were 13% of flying and 18% of perched.
- Matching level above background does not match distance.

## Departures from the plan

- Standardised features were clipped at five deviations. This was added before
  any score was computed.
- The "person" counts above are people who still had a matched partner.
- Training remarks were capped at 12 per person before reading, to limit
  reading, as well as before scoring.

## Re-running

`witnesses.py` builds the reading decks, `labels.py` joins the judgments,
`fetch.py` gets audio, `extract.py` cuts calls, `detector.py` checks the
cutter, `rule.py` freezes the rule, `run.py` scores the sealed set and
`followup.py` runs the exploratory checks. The crawler ran with its own data
folder: 120 recordings fetched, none failed, and `data/corvid.db` unchanged.

## What changed

The 0.70 flight lead from 0128 replicates as a property of recordings and
should stop being described as a difference in the caller's voice. Do not add
a flight field to the analyzer from archive audio. This sealed set is now
spent. Another archive test would meet the same problem, because flying birds
are farther away and nobody writes down the distance. The test that could
settle it is the same bird at a known distance before and after take-off, on
a fixed microphone. "Flight calls are shorter" goes back to open, with weak
support here against a null in 0128.
