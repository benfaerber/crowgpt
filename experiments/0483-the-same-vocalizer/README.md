# 0483 · The same vocalizer

**11 of 12 zebra finches waited more often for a related foil.**
Here a wait means no interruption response was recorded. On the final test day, if neither foil type had
previously been a target, they waited on average **58.7%** for a
related call and **46.6%** for unrelated calls from the **same
speaker**. This gives a 12.1 point gap. The two alarm types stand
out more consistently than DC and Te.

[Plan](PLAN.md) · [analysis](same_voice.py) · [numbers](results.json).
Run `python run.py` with [0481](../0481-subtracting-the-calendar)
available. Start with the 73,329 decisions from 131 final days.
Omit 3,472 without an identified speaker. Hold listener, day and
speaker fixed. Compare a call in the target family to calls from
other families, all unrewarded in today's task. Give equal weight
to each available type on its side, then groups within day, days
within listener and listeners. Recorded histories include shaping.

## Neither type had previously been assigned a reward

| Additional condition | Speakers | Days | Related / other trials | Related | Other | Positive listeners | Flips as high of 4,096 |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 32 | 42 | 1,419 / 2,745 | 58.7% | 46.6% | 11/12 | 3 |
| Target also played from this speaker that day | 19 | 33 | 488 / 998 | 66.1% | 47.1% | 11/12 | 2 |
| Same block of 100 starts | 32 | 42 | 878 / 1,158 | 59.0% | 45.1% | 11/12 | 2 |

Flips are a reference under independent symmetric listener
effects. Listeners share call types, speakers and some stimuli.
The second and third checks alter the sample composition. Original
unmatched gap was 17.1 points. The changed gap conflates selection,
reweighting and any influence of speaker.

## Which direction?

Read DC → Te as DC is the target, Te is the related foil. Entries
are excess wait probability for the named foil over unrelated
foils from that same voice, in percentage points. Parentheses give
positive listeners / available listeners. Match previous target age
in seven bins (never, 1, 2, 3, 4–5, 6–10, 11+ days). Last column
instead adds the change estimated in 0481 to the corresponding
day × type mean, assuming a common additive change across speakers.
These adjusted differences are model diagnostics.

| Target → foil | All | Matched | Neither before | Adjusted |
|---|---:|---:|---:|---:|
| DC → LT | +7.2 (7/12) | +8.9 (3/5) | +12.2 (3/4) | +14.3 (8/12) |
| DC → Te | +10.4 (9/12) | −0.7 (3/6) | −14.2 (1/2) | +4.0 (9/12) |
| LT → DC | +18.7 (11/12) | +22.7 (4/4) | +0.4 (1/1) | +14.9 (11/12) |
| LT → Te | +9.1 (9/12) | +13.5 (6/9) | +5.6 (1/2) | +7.0 (7/12) |
| Te → DC | +10.0 (9/12) | +18.6 (6/6) | +12.6 (2/2) | +9.4 (10/12) |
| Te → LT | +10.8 (8/12) | +0.8 (3/5) | +0.7 (2/4) | +7.4 (8/12) |
| Tu → Th | +23.9 (11/12) | +24.1 (8/10) | +30.4 (5/6) | +21.8 (9/12) |
| Th → Tu | +27.4 (10/12) | +25.7 (10/10) | +23.4 (4/4) | +25.0 (11/12) |
| Ag → Di | +14.5 (9/12) | +19.1 (8/9) | +18.7 (5/6) | +17.6 (11/12) |
| Di → Ag | +5.9 (7/12) | +2.3 (5/9) | −3.2 (2/5) | +0.8 (5/12) |
| Wh → Ne | +6.3 (8/12) | +5.8 (7/8) | +5.6 (5/6) | +9.4 (9/12) |
| Ne → Wh | +20.9 (10/11) | +7.0 (4/7) | +22.1 (2/2) | +15.5 (11/11) |

DC → Te is particularly sensitive to the comparison. Against Ag,
Wh or Ne it is +22 to +27 points before adjustment. Against song,
Tu, Th or Di it is between −5 and +5. Conversely Te → DC is
positive for six of seven comparisons before adjustment. It has
only two days with neither foil type previously a target after
requiring common speakers. These two directions have different
sets of matched days. No clean evidence of asymmetric perception.
LT speakers here offer only begging as the out-of-family comparison.
The target need not come from the same voice as the foils in this
table. The results file lists individual comparisons and support.

## What changed

Same-voice choices make a simple caller explanation less likely
for the overall pattern. The two alarm types are also the hardest
related pair for the binary acoustic classifier in
[0482](../0482-an-acoustic-yardstick). The cleaner behavioral result
therefore leaves substantial room for acoustic similarity. The DC
and Te comparison alone is too fragile for the stronger inference.
