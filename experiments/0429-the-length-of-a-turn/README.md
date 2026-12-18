# 0429 · A longer call does not consistently predict a longer wait

In the separate marmoset pairs, **nine of 18** individuals
restarted less often within five seconds after longer partner
calls. The difference of **−1.31 points** fell short. By ten
seconds it was +3.79. The more consistent difference appeared
in youngsters hearing their parents. Even solo tracks paired
on different days show sizeable associations in the other
direction. A partner's duration is a poor experimental control.

[Plan](PLAN.md) · [Results](results.json) · [First onset](../0428-delaying-the-next-turn/)

## Compare two exchanges, A then B

Match exchanges from the same two animals in the same roles.
B starts up to five seconds after A and is the first to do so.
Match A's call duration and B's delay within 750 ms each.
Keep exchanges in the same recording 20–600 seconds apart where
B's calls differ in length by at least 750 ms. Look for the
next **A** start from the moment B **begins**. Compare longer
B minus shorter B, averaging all comparisons for A and giving
each A with ten or more comparisons equal weight.

| A hearing B | Units | Comparisons | 5 s change | 10 s change | Change in wait capped at 10 s |
|---|---:|---:|---:|---:|---:|
| Separate pairs | 18 | 963 | −1.31 pp | +3.79 pp | −192 ms |
| Siblings | 10 | 16,337 | −0.31 pp | +2.38 pp | −96 ms |
| Parent hearing youngster | 10 roles | 8,881 | −4.47 pp | −4.50 pp | +259 ms |
| Youngster hearing parent | 10 | 7,981 | −6.26 pp | −0.62 pp | +415 ms |
| Solo tracks, different animals and dates | 26 | 5,838 | +4.93 pp | +6.10 pp | −391 ms |

The first row uses 778 distinct exchanges in 44 recordings.
Its count of 963 comparisons happens to coincide with 0428's
number of cases in a different analysis. Reassigning the next
delays as whole episodes within each recording and direction
gives lower-tail fractions .2921, .4587, .0035 and .0026 for
the first four rows in 9,999 draws. This breaks timing and
preserves shared uses of each delay. It also breaks time trends.
Two parental pairs recur across the ten adult roles.

## If A is still quiet when the longer call ends

In the separate pairs the longer B calls averaged 3.40 s and
the shorter 1.89 s. Two seconds after each call's **own** end,
18.03% vs 11.18% had restarted. A has had more time to restart
after a longer call. By the **same** elapsed time, two seconds
after the longer duration, 18.03% vs 21.74% had restarted.
Among pairs where neither A had restarted by the longer duration,
the next two seconds gave 10.25% vs 15.86%. This selection
excludes early restarts that may already depend on B.

Using each episode once gives −6.02 points at five seconds
in 13 animals. Tighter duration and lag matching gives −3.38
in 11 and a 100 ms lag tolerance alone gives +1.48 in four.
The longer B calls began on average 47 ms sooner after A,
and B had 0.40 more starts in the prior 30 s before A's call.

## A remaining difference in time

Across the five rows, longer B calls occurred on average **85
to 151 seconds earlier** in the recording. Time within a session
can affect both length and calling rate. In extra checks after
seeing this, require exchanges within two minutes and both prior
30 s counts within one start. The separate pairs give −6.35
points at five seconds and +10.12 at ten with only seven animals.
The corresponding figures are −7.19 and −1.33 for youngsters
hearing parents and +4.15 and +6.56 for solo tracks. Those
pseudo-exchanges have neither social access nor independent
uses of a recording. Call structure, state, detecting overlaps
and selection remain alternatives to a response to duration.

Run `run.py` with 0428's inputs. Tests cover order, strict
response windows, matching tolerances, role inversion, censoring
and the reassignment of reused episodes.

**What changed.** Retain the temporary pause relative to other
moments in 0428. Do not scale its length from the duration of a
partner's call based on this evidence.
