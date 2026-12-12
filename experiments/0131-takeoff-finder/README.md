# 0131 — a take-off finder that reads boxes, not crops

**Question.** 0130 could not test whether a caw changes when the caller takes
off, because 7 of 109 of the take-offs 0129's index proposed were real. Can
the same index find real take-offs and landings if it is read differently,
and are there then enough of them with caws on both sides to run 0130's test?

## The finder

0129 called a take-off when one track's crops went from reading "perched" to
reading "flying". On 0130's sheets that was the crop reading flickering, or
the tracker hopping to a neighbour. `finder.py` reads where the boxes are
instead. A take-off is a track that

- held still for 1.6 s (five looks or more, none further than half a body
  length from the middle one),
- then travelled at least two body lengths within 1.6 s, with one step of at
  least a body length between consecutive looks (a walking bird does not),
- left no bird box of any kind on the place it stood for the two seconds
  after (a tracker hop to a neighbour leaves the first bird where it was),
- is at least 3% of the frame's side in size, and does not read as *less* in
  flight while travelling than it did standing.

A landing is the same rule with the clip read backwards.

## Tuning, on 0130's sheets

The settings were chosen on 0130's 269 double-coded sheets
(`tune.py`, `development.json`). With the settings frozen the finder fires on
8 of the 19 sheets with a verified event, all 8 at the right moment and of
the right kind; on 10 of the 16 sheets where a coder saw an event that did
not verify (mostly scuffles and hop-flights); on 2 of 18 unclear sheets; and
on 3 of the 216 where both coders saw nothing. Two of those three are a
real landing by the bird next to the boxed one. These numbers are what the
settings were fitted to, on 19 events, and are not a test.

Over the 1,912 steady clips the finder proposes 320 take-offs and 313
landings in 239 clips from 179 uploaders, where 0129's reading proposed 1,267
and 1,227. Of them 43 take-offs (21 uploaders) and 49 landings (26 uploaders)
have a whole caw within 10 s on both sides.

## Protocol for the test, written before any fresh sheet was rendered

Sheets in 0130's format, coded blind by two independent coders with 0130's
instructions word for word, shuffled under opaque numbers:

- **sample**: 60 take-offs and 40 landings drawn at random (seed 131, at most
  two per uploader per kind) from events with no caw on both sides, in clips
  0130 never drew a sheet from. This is the estimate of how often the finder
  is right.
- **heard**: all 92 events with a caw on both sides, whichever clip they are
  in. These are the ones 0130's test could use.
- **decoys**: 50 moments on a tracked bird in clips where the finder found
  nothing, one per uploader.

A sheet verifies an event by 0130's rule (`Coded.verified`): both coders, the
same lasting event, times within a second, neither calling the bird a
non-corvid.

Declared in advance:

- **The finder works** if at least half of the sampled take-off sheets verify
  as take-offs and no more than one decoy in ten holds any event either coder
  called. Landings are reported the same way without a bar.
- **Partly**: between a quarter and a half. Below a quarter it has failed.
- Also reported: the share of sheets where either coder saw some event
  (take-off, landing or both), since a hop-flight is a real departure that
  fails "lasting".
- **Whether 0130's test can run**: it needs verified take-offs with caws on
  both sides from 20 uploaders. With 21 uploaders proposed that needs nearly
  every one to verify. Whatever verifies is put through 0130's `paired.py`
  unchanged, which applies its own "underpowered" rule.

## Results (2026-12-12)

242 sheets, each coded by two coders who agreed on the event for 93%. The
answers were frozen (`labels.json`, SHA-256 `37cc912ec4c3cd99…`) before
`validate.py` scored them; `results.json` has every number.

| Sheets | n | Verified as proposed | Both coders: left the ground and came back within the sheet | Both coders: nothing happened |
|---|---:|---:|---:|---:|
| Sampled take-offs | 60 | 16 (27%) | 17 | 20 |
| Sampled landings | 40 | 10 (25%) | 13 | 10 |
| Take-offs with caws both sides | 43 | 16 (37%) | 11 | 6 |
| Landings with caws both sides | 49 | 16 (33%) | 6 | 15 |
| Decoys | 50 | 5 (10%) hold a verified event | 2 | 43 |

**Verdict by the declared rule: partly.** 27% of sampled take-offs verify,
against a bar of 50%, and 7 of 50 decoys held an event a coder called,
against a bar of 5. 0129's reading managed 6%.

What the table says beyond the verdict:

- The finder is mostly finding flight. On 34 of the 60 sampled take-offs both
  coders saw the bird leave the ground; on half of those it was down again
  within the six seconds of the sheet (a hop, a scuffle at a feeder), which
  0130's rule does not count as a take-off. A third of the time nothing
  happened at all.
- The decoys are not quiet. One decoy in ten holds a verified take-off or
  landing the finder did not propose, so its recall on birds it tracks is
  well short of complete (8 of 19 on the sheets it was tuned on).
- The one fresh sheet looked at before coding, to check the rendering, showed
  a "take-off" that was the camera zooming on a standing bird. The settings
  were left as frozen.

**0130's test still cannot run.** 38 take-offs verified across all sheets,
from 28 uploaders, but only 12 of them, from 7 uploaders, have a caw within
6 s on both sides. `paired.py` returns "underpowered" for take-offs and for
landings (8 events, 6 uploaders). For the record and nothing more: across
those 7 uploaders the caw after take-off was a median 10 ms narrower, 5 of 7
narrower, where 0130's three were all wider.

## What it changed

- The take-off question is now limited by the corpus, not by the finder. All
  the events the finder proposes with caws on both sides come from 21
  uploaders, so a perfect finder at this recall would only just reach the
  twenty the test needs, and this one keeps 7. Getting there means either
  roughly tripling recall or dropping the steady-camera restriction, which
  0130 imposed and which removes two thirds of the indexed clips.
- `finder.py` replaces 0129's take-off and landing lists for any use: about
  four times the precision on a quarter of the candidates. It is a way to
  choose what to look at, not a label; one in three of its events is nothing.
- "Lasting" is doing a lot of work in the definition. Half of the real
  flights the finder found were hops. Whether a hop should count for the caw
  question was never decided and should be before the next attempt.
- There are now 511 double-coded sheets with 65 verified events
  (0130's 19 and 46 here), which is enough to fit a finder rather than
  hand-set one.
- No threshold or shipped model changed.
