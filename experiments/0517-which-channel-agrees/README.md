# 0517 · The waveform check trades one set of errors for another

**22 of 24 level errors corrected. But 26 of the 239 other
answers were lost.** The rule misses the 90% retention
requirement by three calls. It improves the mean when each
of eight pairs has equal weight and loses four answers
when each segment counts equally.

[Plan](PLAN.md) · [Pre-score correction](CORRECTION.md)
· [Results](results.json) · [Level comparison](../0516-which-backpack/README.md)

### Four room microphones

Use the same 263 clean zebra finch segments. The two body
sensors are often at different levels. For the exact
annotated interval take the waveform on each, filtered to
700–3,200 Hz. Compare to an equal-length region of a room
microphone by absolute Pearson correlation, with up to
5 ms displacement. Keep its maximum for each combination
of body sensor and room microphone. Pick the body sensor
with the higher mean of four maxima. This is invariant
to a constant gain on any channel. Both kinds of sensor
were used in annotation.

| Comparison | Of 24 misses | Of 239 correct | Clean total | Mean by pair |
|---|---:|---:|---:|---:|
| Body level in 0516 | 0 | 239 | 239 | .921 |
| Waveform, ±5 ms | 22 | 213 | 235 | .942 |
| Room shifted a second | 19 | 97 | 116 | .452 |
| 300–6,000 Hz | 22 | 195 | 217 | .857 |
| ±10 ms | 23 | 216 | 239 | .949 |

For the control, use a second later where possible and
a second earlier near the end. The control recovered
19 of the level errors by itself. The answer depends on
**which** cases the level rule got wrong. Repeated
sounds, persistent differences between the sensors
and longer sequences can give a spurious advantage.

### The weak channel

All 24 errors came from pair two. The first sensor
accounted for **23**, with one error on the second.
In that pair, 21 of 24 **first sensor** labels were
recovered and 14/14 second sensor labels. No blanket
swap is justified. On the 24 errors, individual room
channels gave 20, 21, 21 and 19 agreements. All four
favored the labeled bird 16 times and never unanimously
picked the other one. The median across-room maximum was
.207 on the labeled side and .160 on the other. For
all 263 clean cases these medians were .381 and .160.

The main results per pair were 8/9, 35/38, 7/7, 75/96,
10/10, 21/21, 53/56 and 26/26. Where the four room
channels made the same choice, 211 of 222 agreed
with the labels. With less clear marks it was harder.
On the original eligibility interval, counting decisions
of the mean rule, it agreed with 46/51 consolidated
body labels, 186/257 with uncertain boundaries, 29/80
microphone-only marks and 2/3 explicit crosstalk marks.
One clean entry named a different bird from its body
channel and was excluded, as in 0516. The room matched
the channel more strongly on that event. We changed
no labels.

Run `python run.py` with the 0516 packages and files.
The 10 ms and broad-band results are sensitivity checks.

**What changed.** Use both sensors as a cross-check,
especially on the second excerpt. The waveform rule
alone does not justify replacing level or deciding
where a faint call came from.
