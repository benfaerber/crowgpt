# 0390 · Do the two clocks change together?

The interiors are aligned (0388), yet the current offset adds little
to a forecast of when one whale will call again (0389). That doesn't
test whether changes of pace happen together. Here is a comparison
which uses **the same four intervals** on both sides.

## Match without looking for the answer

For every unordered pair of different whales in a bout, take every
pair of starts at most **one second** apart. Each start must have a
valid 2–8 s period immediately before and after on its own train,
using 0388's clean records. Call these before and after periods a, A
for one whale and b, B for the other. Do **not** require any other
starts to be aligned. Ties get half credit.

* Primary effect in seconds. Crossed absolute error
  (|a − B| + |A − b|)/2 minus paired error (|a − b| + |A − B|)/2.
  This is positive when both shift the same way and their changes
  span overlapping ranges of periods. It is zero for two fixed
  periods, even if perfectly synchronized.
* Also ask whether both speed up or both slow down. Score 1 for
  the same direction, 0 for opposite, half if either remains unchanged.
  Report both errors before subtraction, directional agreement,
  and the fraction of next starts still within one second.
* Give each bout equal weight within date, then each date equally,
  as in 0388. Show pooled numbers, 95% date bootstrap, deleting
  each date, exact one-sided date sign p against zero and a 2–8 s
  validity flow. Repeated comparisons in a chorus are dependent.

## Keep both whales' rhythms

Split each individual's times into uninterrupted trains (invalid
codas and gaps outside 2–8 s break the train). Rotate the observed
list of periods within each train by a uniform random whole number
of positions, independently. Start at the same first time. This
preserves every interval, each run's two endpoints and duration,
and the cyclic order of rhythms, shifting local pace relative to
other animals. Find fresh anchor pairs by the same rule. Compute
the same score on each simulation, omitting empty bouts and dates.
Report 9,999 draws with the plus-one p. This assumes the cyclic
order has no privileged starting point. Also repeat with each train
randomly **reversed or intact**. Reversal conserves every absolute
period change but can disrupt shared slow trends. Give the short
trains, unchanged by many shifts, full weight. Show number of dates
and opportunities surviving. These references are deliberately
stricter than independent renewal trains with a common start.

Call the primary result strong evidence for a shared change if
the mean exceeds 50 ms, the date lower limit is positive, both
date and rotation p ≤.05, direction agreement exceeds half and
the result is positive in bouts with only two speakers and after
omitting the most recorded unit. Report a 3–5 s version, ±.5 and
±1.5 s anchors, 50 ms guard, and the other day separately. Require
three additional-day bouts and positive gain for a repeated result.
Do not turn an association into evidence of directed imitation.
The timing that selected each anchor can induce changes mechanically,
and responses to shared events would pass this test.
