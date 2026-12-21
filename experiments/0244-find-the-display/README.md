# 0244 · Searching by sound found no clear solicitations

The earlier result transfers between **known** displays and calls.
A harder test is to find an unknown display in a large pool of
unusual videos. Here there were zero qualifying displays on either
side. There is no evidence for using these scores as detectors on
the remaining archive.

[Plan](PLAN.md) · [Selection and blind read](LOCK.md) ·
[Silent grades](marks.tsv) · [Results](results.json)

## What was searched

Remove the entire uploader pools of 0238 and 0241. The remaining
3,082 clips produced 244,570 sound patches, 62 clips without patches
and 280 clips failing the clock or duration test. These exclusions
can overlap. Two plausible bird boxes occurred at 19,005 centers
from 802 clips. Requiring two distinct times at least five seconds
apart, with comparable bird sizes and sound levels within 1 dB,
left 174,740 comparisons in 386 videos by 320 uploaders. Use the
highest score plus a quarter of the gap to select one comparison per
uploader. A second screen for near-identical scenes removed five
proposals. The two nearest scene vectors only partly captured copies.
The silent read identified shared footage across several shuffled
pairs, including the same two birds in a puddle and the same flagpole.
Uploader counts can overstate independent opportunities.

Take 150 pairs by the 0242 human-label model and 80 from the remainder
by the 0243 gesture model. The latter are a different population.
Shuffle all 460 moments together. One AI reader graded the silent
grids and examined 48 ambiguous moments again at 8 Hz. Freeze both
reads before revealing pair identities or scores. Fifteen codes
changed, including changes to the ancillary flags. Seven final P
moments were ambiguous, often with heads close together and no
clear flutter. The final counts also include 305 other behaviors,
18 human-directed or nestling scenes and 130 out of scope or unclear.
Some frames featured raptors, flight, transitions between stills,
reflections or birds too distant to see the beak.

## What the scores selected

Each entry gives the number of targets and controls with the mark.
The primary endpoint is D in the first row.

| Selection | Pairs | Clear D | D or P | Two crow-like birds | Open bill | Apparent bill contact |
|---|---:|---:|---:|---:|---:|---:|
| Reviewed | 150 | 0 / 0 | 2 / 3 | 78 / 78 | 4 / 5 | 1 / 0 |
| Gesture | 80 | 0 / 0 | 1 / 1 | 51 / 51 | 9 / 8 | 1 / 1 |

No discordant D pairs means no information for the exact paired test.
The stored p = 1 is a convention. Requiring both sides readable gives
98 and 62 pairs. Requiring two visible crow-like birds on both readable
sides gives 69 and 48. The D and P counts are unchanged.

The first set had a median reviewed-score gap of 2.65 while the
average levels were −39.70 and −39.71 dB. The generic crow score also
rose by a median 1.20. Even a relatively high score can be a poor
absolute match. Both previous decks were chosen for likely visible
displays. This search started in the remainder and required two
comparable moments within each clip. It cannot measure sensitivity
on known positives or precision in the whole corpus.

Use the representation environment. Run unseen.py, opportunity.py
and search.py for selection. blind.py and detail.py render the grids.
Run run.py with the saved local pairs and frozen grades. The script
checks the order and mark hashes before joining the key.

**What changed.** Keep silent visual screening first when seeking
new displays. Use sound to compare moments within those displays.
Do not use a high score plus two bird boxes as an automatic label.
