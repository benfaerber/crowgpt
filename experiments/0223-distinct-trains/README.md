# 0223 · How many additional recordings support the pattern?

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0228-hear-the-rattle/README.md)

The audio match found **two prior examples and one duplicate within
the candidate set**. Of the remaining 118 recordings, 55 looked
clearly rattle-like. The 0213 classifier scored all 55 above zero,
23 of 31 possible examples, and one of 32 incompatible examples.
The model ranked clear over incompatible 98.1% of the time.
These methods share acoustic cues and neither verifies the species.

| Group after matching | Files | Contributors | Gap change in ms, 95% interval |
|---|---:|---:|---:|
| All strong candidates | 118 | 100 | +2.46 (1.88–3.04) |
| Clear | 55 | 52 | +2.97 (2.15–3.78) |
| Clear, American Crow listing | 42 | 40 | +3.01 (2.24–3.78) |
| Clear, contributor outside training pool | 36 | 35 | +2.92 (1.85–4.02) |
| Clear, stricter metadata exclusions and one per contributor | 50 | 50 | +2.93 (2.13–3.76) |
| Incompatible | 32 | 27 | +1.42 (0.44–2.47) |

Among clear examples the gaps grew from 62.35 to 65.33 ms, with
46 of 52 contributor averages positive. The actual train window
outscored the nearest eligible disjoint window for 44 of 46
contributors and the best disjoint window for 35. Twenty-nine
clear examples had accessible description text, and just six
mentioned a rattle. Other examples lack usable notes or may have
descriptions in other languages.

Search for 512 ms of matching audio, allowing shifts, crops and
inverted polarity. Screen by envelope correlation and check waveform
alignment and quarter intervals. An initial implementation missed
15 self-matches because of alignment and normalization near silence.
After the fix, all 121 recovered their own waveform with correlation
above .99. The three matched pairs had correlations above .999.
Keep the lowest catalog ID per connected component, excluding
components with earlier recordings. Different versions of a performance
can still evade the screen, especially beyond the first five minutes.
The 30 weaker 0222 comparisons were outside the duplicate search.

**What changed.** Use the 55 examples as a third acoustic check. Keep
annotated recordings separate, and test retrieval without selecting for
regularity at the start.
