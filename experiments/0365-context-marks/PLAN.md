# 0365 · What do the observer's context marks predict?

Earlier work in 0328 interpreted the letter a as alone and c followed by
capitals as company. There is **no verified dictionary** for most of
these marks. Can we at least establish that the two literal codes predict
a change in the relationship between the sound sources? Use the stable
microphone-delay check from 0364 as an acoustic correlate of location.

## Labels and comparisons

Use 0343's isolated calls and the literal Event field matching
`^(a|c[A-Z]+)([pgn][a-z]*)(?=_|$)`, excluding any event containing
a question mark. Name the two prefixes A and C. Compare C with A for
the **same caller, same recording and same suffix** (the second
capture group). Retain strata with both classes. Before considering
their sounds we counted 58 such strata with 1,796 calls across 17
birds, including ten strata on four birds from the smaller colony.
No guesses as to the bird names encoded by the capitals.

For each focal call find the nearest onset in either direction of a
*different named bird*, within five seconds and in the same file,
requiring a usable delay between the two sounds (stable rule of 0364).
Break ties by earlier onset. The other call need not have an event code.
No next or previous means missing for this question.

**Primary.** Is the delay difference under 72 samples (1.5 ms) more
often at C calls than at A calls? Within eligible strata take the
difference of proportions, weighting strata by nA×nC/(nA+nC) within a
bird. Weight birds equally. Use a one-sided sign randomization swapping
the two codes consistently within each bird, and a bird bootstrap.
Seek at least 10 eligible birds, an advantage of 15 percentage points
or more, p ≤ .05 and the same direction in both colonies.

Report the same at 24 and 144 samples, and how often an eligible other
bird is available at all. Report the corresponding tests for **recorded
partner** instead of small delay for birds with partners, using 0340's
external labels. Check against the **nearest call by the focal bird**
in the same five seconds as a control for how stable a single caller is
in the two conditions. Also check the nearest other bird within one
minute excluding the nearest ten seconds. Calls can repeat as anchors
or neighbours. The observers, call selection and acoustics are shared.
A positive association cannot validate the observer's exact intended
meaning or imply what a bird heard.
