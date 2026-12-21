# 0250 · Sound during bill contact

**A modest shift in rhythm accompanies sustained bill contact.**
This holds within visible solicitation displays. The score also rises
in quiet moments. It cannot locate contact by itself in arbitrary audio.

[Plan](PLAN.md) · [Silent observations](intervals.tsv) ·
[Visual totals](visual.json) · [Decision rule](LOCK.md) ·
[Numbers](results.json)

## What was visible

Revisit all 98 initial landmarks from D displays in 0238 and 0241.
At eight frames per second, the two sets contained 1,176 and 1,175
silent frames. One AI reader marked the first and last frames of
apparent joining at an open gape, possible objects, brief or
uncertain touches, obstructions and unsupported marks. The reader
knew the previous aggregate findings. Seven extra intervals were
added. Merging overlapping marks of the same grade left 33 and 23
apparent insertions, including 11 and eight with possible objects.
These lasted a median 1.00 and 0.875 s in the observed windows. Some
were truncated. The original estimated landmark fell inside the
refined interval in 31/34 and 25/26 cases graded I before merging.
One second-set clip with one insertion and one obstruction had no
usable audio. These are selected scenes, with uncertain species,
age, sex, relatedness, recipient and caller. The labels do not
establish that food changed hands.

## The locked sound test

After exploring 41 acoustic measures on the first set, freeze one
sum before measuring modulation in the second. For each 640 ms
window, compare how much the spectral shape changes across 70 vs
150 ms, then add two fractions of modulation power at 5–10 Hz.
One uses an estimated pitch trace and the other the amplitudes in
two bands. A rapid wobble can raise the score. Changing mixtures,
a pitch estimator jumping octaves, and background can do so too.

Take window centers at 50 ms steps inside the marked active display
and insertion. Compare to all other active centers in the same clip
more than 320 ms from any apparent, possible or obscured contact.
Give ties half credit. Average this rank equally by clip within
uploader, then by uploader. The overlap between windows and between
repeated movements makes individual centers poor independent units.

| Comparison | First groups | Rank | Second groups | Rank |
|---|---:|---:|---:|---:|
| All I | 15 | .708 | 17 | .613 |
| Sound level alone | 15 | .528 | 17 | .700 |
| 0242 begging score alone | 15 | .436 | 17 | .579 |
| Match level within 1 dB | 15 | .767 | 15 | .642 |
| Match level and 0242 score | 13 | .642 | 14 | .696 |
| Match time left in display within 300 ms | 11 | .678 | 13 | .608 |
| Match time left and level | 9 | .681 | 12 | .550 |
| Match prior level within 1 dB | 14 | .676 | 16 | .592 |
| At least 6 dB above clip's 10th percentile | 15 | .718 | 14 | .646 |
| Active interval containing I only | 15 | .704 | 15 | .619 |
| Compare to prior 1.5 s | 15 | .769 | 12 | .651 |
| Compare to following 1.5 s | 9 | .510 | 12 | .616 |
| First 400 ms of I | 15 | .654 | 17 | .504 |
| Last 400 ms of I | 15 | .748 | 17 | .645 |
| Possible object | 6 | .809 | 6 | .658 |
| Brief or uncertain touch (T) | 8 | .493 | 8 | .566 |
| Coarse original marks | 17 | .593 | 22 | .545 |
| Compare I to **inactive** | 13 | .468 | 17 | .414 |

On the second set, 22 events in 17 clips from 17 uploaders pass
the eligibility rule. Rank .613 has a 95% uploader bootstrap interval
of .517–.707. The one-sided sign-flip p is .01888, enumerating all
131,072 patterns under the symmetry assumption. Removing any one
group gives .591–.634. The simpler sign test is weaker at 12/17,
p = .0717. These videos have been used for other questions. The
decision rule was new, and the result is nominal across the wider
research program. The other rows are diagnostic. The combined match
uses 0.75 score units. All matches need at least two centers each
way and can favor small parts of the display.

## Where it breaks

On the second set the level-matched interval is .564–.722. The
advantage over residual level ranges from −.049 to .228. Further
matching for position in the display widens the score's interval to
.353–.739. The spectral change component alone fell from .659 to
.482. A shift forward by .75 s still gives .616. It may be the
waning of the preceding call that matters. Inactive intervals often
score higher than contact. A gate for ongoing vocal activity and a
separate evaluation of genuine pitch movement would be essential for
search. No evidence here establishes a deliberately produced signal,
its function, or a way to anticipate success.

Run landmarks.py and touch.py with the earlier decks and visual
indexes present, then run.py in the representation environment.
The silent marks are frozen by digest. episodes.py 1 and 2 render
local diagnostic spectrograms, including failures. Videos, individual
soundtracks, sheets and identities stay in the local data tree.

**What changed.** Time-locking to visible contact provides a target
separate from generic begging. Test whether a change in the ongoing
call predicts a change in the following sequence. Keep the visible
landmarks separate from inferences on audio-only recordings.
