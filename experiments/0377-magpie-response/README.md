# 0377 · A brief lead in the first eight seconds

During territorial playback to wild Eurasian magpies, **10/25** trials
with long chatter and **6/52** with shorter chatter had a reply by
eight seconds. At the end of the playback minute there was little
difference, 18/25 versus 36/52. Eight seconds was selected from the
data. The planned test over the whole minute was inconclusive.

[Plan](PLAN.md) · [Results](results.json) · [Checks after seeing the peak](CHECKS.md) · [Follow-up results](followup.json)

## Keep the silent trials

The original study reported faster responses to longer calls among
birds that responded, especially relative to the slower short treatment.
Here the denominator is **all 77 trials**, including 19 with no reply
in three minutes. A reply is the first reported chatter, whether
overlapping or alone. It need not be addressed to the loudspeaker.
Both short treatments are shown because one was designed to have a
similar overall amount of chattering to the long condition.

| By second | Long A (25) | Short B (26) | Short C (26) | Both short (52) |
|---:|---:|---:|---:|---:|
| 5 | 4 | 1 | 2 | 3 |
| **8, selected** | **10** | **3** | **3** | **6** |
| 10 | 10 | 5 | 5 | 10 |
| 15 | 10 | 7 | 8 | 15 |
| 30 | 15 | 12 | 14 | 26 |
| 60 | 18 | 17 | 19 | 36 |
| 120 | 18 | 18 | 20 | 38 |
| 180 | 18 | 20 | 20 | 40 |

The variable key describes unrelated playback treatments. Checking
against the publication, A is the only code with 25 trials and 18
responses, the sample sizes for long calls. Both other codes have
26 trials and 20 responses, so we leave them unnamed as to rate.
All row totals and first response times agree with their components.

## The full minute

Give each trial the number of seconds remaining in the first minute
when a reply begins, zero if there was no reply by then. This
measures an earlier reply and gives no credit for calls after the
minute. Average remaining time was 31.46 s after long playbacks
versus 26.92 s after short ones. Adjusting for trial day and square
root of starting distance gave **+7.21 s**, p = .127 on 19,999
within-day reassignments. The 95% interval was −1.78 to +17.00 s
resampling 17 dates and −8.81 to +26.81 s resampling 14 recording
codes. Use 20,000 refits in each, 19,999 estimable in the latter.
Merging two codes with the same suffix gave −11.01 to +26.59 s.

If we keep only responders, the adjusted difference is +10.78 s
over the first minute. Without truncating the response times the
average among responders was 16.3 s under A versus 30.5 s under
B and C together. Across all trials and all three minutes the
unadjusted difference in time gained was just +2.88 s.

## Does the early peak hold up?

- The adjusted excess in cumulative response reached 33.1 points
  at second eight. A date-stratified permutation comparison with
  the largest excess anywhere on the 180-second grid gave p = .0296.
  Scanning all observed response times gave p = .0336. Holm correction
  across the minute test and the grid test gives .127 and **.0591**.
- Each short treatment had exactly three early replies. Among trials
  with a starting distance below 19 m the gap was 5/9 versus 4/27.
  At or above 19 m it was 5/16 versus 2/25. Under A the ten early
  replies came from nine dates and six merged recording origins.
- The adjusted gap at eight seconds was 23.2–46.7 points omitting
  one merged origin at a time. Adding both date and origin effects
  gave 30.1 points, with a less convincing maximum test (p = .0946).
- After seeing the peak we repeated cutoff selection for each trial,
  removing its date and recording origin. The remaining 56–74 trials
  chose eight seconds in 75 cases and seven in two. This gave the same
  counts (exploratory p = .0084 when repeating all cutoff choices on
  4,999 reassignments). This reuses the original sample.

The paper describes assignment in sets of three. Gaps in the numbered
sequence prevent exact reconstruction. Shuffling within day assumes
exchangeability, and each playback file was used only once. The same
locations supplied multiple source clips.

**What changed.** A prospective replication can fix eight seconds
as a single endpoint, retain silent trials and match the amount of
chattering and the source of each stimulus. The observed pattern
concerns when a reply occurs. It gives no evidence for a particular
translated alarm or a sustained increase in response probability.

## Reproduce

With the two local supplementary tables, from the repository root run

```sh
d=experiments/0377-magpie-response
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/run.py"
"$py" "$d/peak.py"
"$py" -m pytest -q "$d"
```
