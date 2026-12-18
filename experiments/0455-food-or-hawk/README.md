# 0455 · A feeder or a sparrowhawk?

**In the first three minutes after calling began, all 18
feeder trials had 0–17 D calls. All 16 hawk-model trials
had 23–165.** The count table contains only trials with
calling. These ranges apply to the group recorded at a site,
not to a single bird or a single call.

There is a second useful distinction in the way notes are
spaced. Among sites observed in the same month, the fraction
of a note cycle occupied by sound ranked the feeder higher
in **23 of 24 comparisons**. These reuse just seven feeder
and 16 hawk sites. There are no individual dates or sound
files in these tables.

[Plan](PLAN.md) · [All scores and count distributions](results.json)

The authors described differences in counts, proportions,
note length and pauses. We saw the total counts, group sizes
and study conclusions before the plan. The occupancy test and
the site prediction check are reanalyses. The ranges for D
calls emerged in a secondary comparison.

## The sound of a D call

Wild great tits in two situations, a replenished seed feeder
or a mounted sparrowhawk. Use the study's measurements of
the first D calls at a site. Our measure is mean note length
divided by the sum of mean note length and mean between-note
pause. Both are in seconds. This approximates how much of a
cycle is sound, ignoring outer silence. Median occupancy
was **65.0%** at feeders and **50.0%** at hawk models.

| Predict the feeder from | All 160 pairings | Same month, 24 | Leave a month out, balanced accuracy |
|---|---:|---:|---:|
| Greater occupancy | 97.5% | 95.8% | 91.9% |
| Shorter pauses | 95.0% | 95.8% | 86.9% |
| Longer notes | 88.8% | 91.7% | 83.8% |
| More notes | 49.4% | 64.6% | 51.9% |
| Longer call | 44.4% | 62.5% | 49.4% |
| Fewer great tits | 64.4% | 91.7% | 42.5% |

For the last column choose the smallest training cutoff in
the specified direction that maximizes the mean of sensitivity
and specificity. Test each entire held month once. Occupancy
cutoffs ranged from 56.3–58.4%. Nine of ten feeder sites and
15 of 16 hawk sites were correct. A confounding check that
uses month alone, with each month's majority learned on the
very sites it predicts, gets 22 of 26.

In February the ratio won 10/10, March 11/12 and April 2/2.
Four of the 819 label arrangements preserving the month counts
ranked as well. This one-sided reference assumes exchangeability
within month. Calendar month alone cannot match year, habitat,
individuals or procedure. April and May are outside the months
specified in the study methods. Dropping the four records in
these months gives 21/22. Matching both month and number of
great tits gives just four comparisons, all correct.

## What if all we have is how many times they called?

D calls, as counted in the call-type table, add to 98 of 235
calls at feeders and 1,359 of 1,591 during mobbing. The script
reconstructs the study's percentages for all nine types and
reconciles total counts and per-bird rates in all 34 trials.
Missing type rows count as zero. One location number occurs
under both conditions despite the description of separate
sites. Hold out the whole code together. Removing both still
leaves disjoint D ranges.

| Lower at the feeder | Correct ranking, 288 pairs | Held-out sites, feeder / 18 | Hawk / 16 |
|---|---:|---:|---:|
| **Number of D calls** | **100%** | **17** | **16** |
| All calls | 98.4% | 15 | 15 |
| Calls per minute per great tit | 93.1% | 14 | 11 |
| Great tits present | 72.6% | 11 | 13 |
| D fraction of all calls, follow-up | 68.4% | 9 | 15 |
| D calls per minute per great tit, follow-up | 97.7% | 16 | 16 |

A threshold using the highest feeder count in training misses
the largest feeder count when that site is held out. Taking
the midpoint of the training gap instead got 34/34. That rule
came **after** seeing the separation. Holding out all sites
of a particular group size gives 33/34 with the midpoint rule.
The full-sample gap could tolerate moving both extremes two
counts toward one another. Errors proportional to recording
level or missed faint calls could be much larger.

Call volume matters. Of 288 pairs, just 19 have total counts
within a factor of two. In those, the D fraction also ranks
correctly 19/19. Only one pair matches total exactly. The
separation does not isolate a difference in choice of notes.

## Limits on transfer

* The design observed visits to 24 of 35 feeders, with calls
  at 18. There was mobbing at 20 of 29 hawk presentations,
  with calls represented at 16. These tests exclude silence.
  Birds were unmarked. Recording gear varied for food trials
  in the count analysis. The study restricted fine measurements
  to one microphone type.
* The acoustic table covers 26 sites. Group sizes conflict
  between two rows and their nominal matches. The methods
  describe the first five D calls. Five nominal matches have
  fewer than five D calls in the three-minute table. The time
  windows may differ. No classifier joins the two tables.
* A companion comparison to owls reports differences in D
  rate, but no public site counts. Its playback test uses
  five calls per stimulus by construction. Neither can validate
  a three-minute count threshold. The same area, overlapping
  dates and similar methods also leave possible source overlap.

Run `python run.py` with the local workbooks.

**What changed.** For a new test with the same protocol,
fix 20 D calls in three minutes as the midpoint and 57% as a
candidate occupancy threshold. Keep silent visits, independently
coded call types, and report which sites and seasons transfer.
No inference about a bird's understanding follows from a
human observer's count.
