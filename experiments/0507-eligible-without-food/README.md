# 0507 · What happened during 466 eligible waits?

**The bird may have ended food access early.** A false
reward flag after waiting for an eligible sound does
not establish that food was withheld. The laboratory
controller can clear the flag when a bird pecks to
start the next trial while the feeder is up. In **364
of 365** distinct pairs on the same filename, the next
trial came earlier with the flag off.

[Plan](PLAN.md) · [Numbers](results.json) ·
[Chronology](../0494-did-they-hear-it-before/)

## Three different events

First the bird hears a six-second playback and either
interrupts or waits. On eligible trials, a wait can
give access to a feeder for ten seconds. Then a bird
can peck again. The available version of the laboratory
controller from before the trials has these steps.

1. A correct response under the appropriate contingency
   and reinforcement schedule sets the reward flag.
2. The panel raises the feeder and monitors the key,
   then lowers the feeder on a peck or timeout.
3. The laboratory's test can set the flag back to false
   when the key was pecked during the reward period,
   starting the next trial immediately.

This description comes from program text. We cannot
verify which version, settings or physical apparatus
was in use. A different reinforcement schedule could
also leave the flag off. Neither flag measures intake.

## Test against the timestamps

Read all starts independently for matching subject
identifiers, including earlier trials and all eight
subjects, then combine identical records at the same
timestamp. Keep the interval between starts as long as
both are on the same date, in the same phase and box
for the same listener. Use all strictly positive intervals
including long pauses. The two views overlap extensively.

| View | Starts | Eligible waits | Flag off | Matched pairs¹ | Shorter with flag off |
|---|---:|---:|---:|---:|---:|
| Selected folders including initial training | 25,445 | 4,311 | 266 | 224 | 223 |
| Dated files | 35,330 | 6,539 | 466 | 365 | 364 |
| Union | 35,971 | 6,646 | 466 | 365 | 364 |

¹ A flagged and an unflagged eligible wait on **the same
file**, with no reuse. Match in the same listener, date,
phase and box. Assign pairs greedily by smallest distance
in trial order, then by position. Of the seven listeners
with matches, all had shorter median intervals with the
flag off.

| Union, seconds | Valid intervals | Minimum | 25% | Median | 75% | Within 16 s |
|---|---:|---:|---:|---:|---:|---:|
| Eligible, off | 466 | 6.37 | 11.55 | 13.58 | 15.04 | 436 |
| Eligible, on | 6,135 | 16.31 | 30.65 | 44.96 | 71.15 | 0 |
| Ineligible wait | 8,560 | 6.51 | 10.85 | 16.06 | 33.94 | 4,264 |

After eligible unflagged waits, 463 of 466 new trials
started within 17 seconds. The distributions fit the
possibility of a peck during the interval. Foil trials
allowed another start at any point after playback and
can include very long pauses.

| Match against flag off | Unique pairs | Shorter when off | Median paired difference¹ |
|---|---:|---:|---:|
| Flag on, same filename | 365 | 364 | +21.28 s |
| Same, both ≤60 s | 334 | 333 | +15.54 s |
| Flag on, same speaker label and type | 421 | 421 | +15.99 s |
| Same, both ≤60 s | 412 | 412 | +13.12 s |
| Foil wait, any voice or type | 434 | 193 | −0.82 s |
| Same, both ≤60 s | 432 | 172 | −1.24 s |

¹ Other interval minus unflagged interval. Exclude empty
speaker labels for speaker matching. Allowing reuse gave
398/399 and 445/445 in the first and third comparisons.

The flag was off in 251/1,903 eligible waits for listener
1, 92/642 for 2 and 104/1,087 for 5. These three account
for **447/466**. Across four successive quarters of session
positions it occurred 167/1,492, 99/1,669, 98/1,688 and
102/1,797 times. Considering consecutive eligible waits
within session, it occurred 161/466 times after an off
flag and 298/6,106 after an on flag. These counts mix
listeners, phases and circumstances.

Run `python run.py` with the local archive used in 0494.
The origin note in the data folder identifies the controller
version and relevant methods.

**What changed.** Retain eligibility, response and flag
separately. Interpret the last as a possible sign of
completing feeder access. Avoid using unflagged waits as
if the experimenter had randomly withheld the reward.
The [0497](../0497-the-missed-reward/) interruption
contrast and choices in the separate first task stand.
