# 0205 · Independent sources can appear to alternate

**The input midpoint rate was 50%. The detector returned 82% with
natural stereo and 76% under idealized panning.** That covers the
73–78% seen in natural data in 0204.

Take a regular American Crow sequence from each of 1,859 stereo files
and pair it with a train from a different contributor. Shift the
partner to four equally spaced positions starting at a random offset
in the first quarter. Use known input timings from 0160 and vary the
level balance by up to 6 dB. The pulses are real, separated in advance
by the analysis. There is no possible coordination between sources.

| Measurement | Overlapping pairs | Middle half | Three successive middle starts |
|---|---:|---:|---:|
| Inputs passing the overlap definition | 7,420 | 50.1% | 6.9% |
| Original channels, surviving inputs | 74 | 68.8% | 21.6% |
| Original channels, recovered | 74 | 81.9% | 29.7% |
| Panned, surviving inputs | 1,200 | 63.7% | 16.0% |
| Panned, recovered | 1,200 | 76.2% | 22.4% |

There were 7,436 attempted overlays per placement. Both selection of
easy examples and shifts or losses in measured timing bias the result.
The original detector returned no overlapping pair on the 1,859
isolated A excerpts. Many two-channel files contain nearly identical
channels. The exercise estimates a possible artifact, without giving
an exact correction for real duets.

Run `mixture.py`, then `run.py` with the BirdNET Python after 0160.
[Design](PLAN.md) · [All results](results.json)

**What changed.** Retire the apparent preference for taking turns as
evidence. Make controls from the same microphone and background,
with known directions that can be studied independently.
