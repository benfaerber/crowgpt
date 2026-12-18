# 0409 · Does the reply shift later after two calls?

There is a shift toward later replies during random-interval
playback, **+3.01 starts per 100 opportunities**. The estimate
on natural replays is similar, **+3.17**, but with substantial
differences across the seven original sessions. This missed the
joint criterion. The effect also depends on where we put the
boundary between early and late.

[Plan](PLAN.md) · [Results](results.json) · [Random intervals](../0407-the-second-call/)
· [Natural sequences](../0408-pairs-on-replay/)

## Subtract equally long windows

Count every listener start in 100 to under 300 ms and 300 to under
500 ms after the second slot B. Measure how many extra calls follow
B when an earlier slot A is quiet versus occupied. Take the late
change minus the early change. A constant background contributes
equally to both windows. This statistic measures differences
between groups of events. The recordings cannot tell us how any
one reply would have moved.

| Presentations 0.5 s apart | Early | Late | Late minus early |
|---|---:|---:|---:|
| Random, B effect after quiet | +5.46 | +2.89 | −2.57 |
| Random, B effect after A | +4.52 | +4.95 | +0.43 |
| **Difference, random** | **−0.94** | **+2.07** | **+3.01** |
| Natural, B effect after quiet | +8.27 | +3.21 | −5.06 |
| Natural, B effect after A | +6.05 | +4.15 | −1.90 |
| **Difference, natural** | **−2.22** | **+0.94** | **+3.17** |

Values are starts per 100 comparison opportunities. Natural
spacing is 400–600 ms. For that condition use both isolated
call timings, the pair itself and the pooled pre-call baseline
of 0408, here in two equal 200 ms windows ending 200 ms before A.
For random stimuli the specific silence and sound assignments
come from 0406. Both analyses use the corresponding earlier
block weights and subject or source averaging.

Eight of nine recipients showed the shift on random timing
(3,468 pairs, one-sided sign flips p = .0039). On natural
replays four of seven originals did (1,630 pairs, p = .086).
The largest source difference was +13.56, and omitting it
reduced the natural estimate to +1.43. Giving each new listener
equal weight gives +4.80, including one with +29.91. Seven of
nine listeners also appear in the random comparison.

## How stable is the change?

| Same statistic, starts per 100 | Random | Natural |
|---|---:|---:|
| Before A | +0.42 | −0.63 |
| Just before B | +0.15 | −0.43 |
| Only confirmed playback assignments | +3.17 | +3.11 |
| No listener start between A and B | +2.46 | +0.83 |
| Also no listener start in 2 s before A | +1.51 | +2.26 |
| First half | +4.68 | +3.32 |
| Second half | +1.29 | +2.84 |
| Windows start at 150 and 350 ms | +1.27 | +4.14 |
| Windows start at 200 and 400 ms | −0.49 | +1.49 |
| Spacing of 1 s | +1.14 | +1.92 |
| Spacing of 1.5 s | +1.63 | −0.07 |
| Spacing of 2 s | +2.19 | +3.55 |

The spacing rows use the same half-second grids with no assigned
sound in between and natural delays within 100 ms of each spacing.
Four one-second grids give +3.62 at 1 s. For natural replays,
subtracting each cell's own pre-call change gives +4.01 and
excluding detections near the projected original partner gives
+2.63. Conditioning on an absence of intervening replies selects
after exposure to A. It cannot isolate a direct effect of A.

Run `run.py` after 0406 and 0401 in the 0396 environment. The
earlier estimators now accept spacing as an argument. With their
original defaults the results reproduce byte for byte. The 0.5 s
windows were suggested by the preceding analyses. All p-values
are descriptive.

**What changed.** Inspect response time courses in addition to
reply rates. The data do not establish a special half-second
spacing, a definite postponement, or a new message carried by
two sounds.
