# 0479 · Same male, different sound

**Little sign of automatic transfer.** On the first trial with a
male's other vocalization type, his earlier reward assignment
predicted only a 2.5 percentage point difference in waits. The
same contrast was 46 points on his last ten presentations of the
earlier type. A bird might recognize an individual without applying
the same task rule.

[Plan](PLAN.md) · [results](results.json) · [reader and tests](two_sounds.py).
Run `python run.py` with NumPy and SciPy. See the local origin note in
`data/research/outside-finch-voice-memory`. This is a different study
of recognition by voice. It did not use the sequential category
changes in [0477](../0477-the-erased-calendar).

## Design checks

* 129,153 trials, 293 listener sessions and 20 listeners. A session
  label can span the next calendar date (2,629 rows). Timestamps
  increase strictly within listener and session trial numbers match
  the stored order. Each speaker × type has one reward status for
  each listener. All waits and rewards agree.
* Final discrimination, one-sided Fisher tests at .05/19, matches
  the published counts. 19 of 19 for song, 18 of 19 for distance
  calls. Two listeners each lack one of the two final conditions
  after stimulus selection issues. Keep the 20 for the specified
  first-exposure comparison and report the 18 separately.
* 144 listener × male combinations with both types. Six males
  occurred for all twenty listeners. For each listener, two of
  these six males had the same reward status for both sounds and
  four changed. Another six males occurred for four listeners.
  Each second-type first trial has zero earlier informative trials
  logged for that listener, type and male.

## A single decision per voice

| Earlier type | New type unrewarded | New type rewarded |
|---|---:|---:|
| Unrewarded | 12/20 waited | 31/40 |
| Rewarded | 31/40 | 13/20 |

The differences for the two columns point in opposite directions.
Average them equally within each listener. Seven listeners have
a positive contrast, five negative and eight tied. The .025 mean
has an upper sign-flip fraction of .441. Song first gave 0 points,
distance call first +5. With both final tests present the estimate
was +4.17 points. Including all 144 combinations gave +2.08.
Holding current status fixed matters because it affects presentation
frequency. The assignments reverse together between groups. The
same few voices recur and introduction stages differ across males.

| Trials relative to first new type | Earlier reward effect | New reward effect |
|---|---:|---:|
| Earlier type, last 10 | +46.0 points | −8.5 |
| First new | +2.5 | +2.5 |
| Second | −12.5 | −2.5 |
| Third | −7.5 | +17.5 |
| 4–6 | −5.0 | +10.0 |
| 7–10 | −12.5 | +20.0 |

Up to and including the first decision that provides feedback,
the estimated earlier effect is −1.1 points. The number of trials
in that interval depends on the listener's decisions. Subsequent
contrasts also reflect the new training.

## What changed

The study's strong memory within sound type cannot be assumed to
extend to a different kind of sound from the same male. We cannot
distinguish a separate learned response policy from failure to
recognize that male across types.
