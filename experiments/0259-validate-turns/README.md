# 0259 · Which bird tends to follow quickly?

**In a different population the short-gap asymmetry recurred across
dates.** The planned comparison passed (p = .0042). The pattern is
concentrated in a few pairs and unusually short gaps. It is weak
as a general predictor of the faster direction on an arbitrary day.

[Plan](PLAN.md) · [Results](results.json) ·
[Development](../0258-who-follows/README.md) · [Checks](../0262-repeatable-handoffs/README.md)

## What was tested

Of 687 adjacent changes between clean sequences, 685 survived
the overlap checks. 509 gaps were at most a minute. Require both
A→B and B→A to occur in a recording for a pair and at least three
different days per pair. This leaves 385 switches, eight pairs,
93 pair-days and 47 distinct calendar dates.

Give a gap of t seconds weight exp(−t). Take the difference in
average weight for the two directions within file, then average
files within a pair and day. Multiply differences for two distinct
days for that pair. Positive products mean that the direction of
faster switches agrees across days. Average products first within
pair, then across pairs. The mean was .00798 in squared weight
units. In 200,000 permutations flipping every difference on one
day together, 838 draws were at least that high. This conditional
test assumes independent symmetry across days. Birds can be
shared by different pairs, and behavior can persist for many days.

## Scale and limitations

Six of eight pairs contributed positive means. The largest alone
accounts for about 73% of the sum. Dropping one pair at a time
gave .00245 to .00912. Dropping one individual gave .00120 to
.01260. Just 264 of the 629 date comparisons had an appreciable
positive product and 251 were negative. The remainder had magnitude
at most 1e−14, usually because of very long gaps. The test weights
the direction of very close events particularly strongly.

Requiring fully clean files gave .00999. Excluding abutting calls
gave .00445, excluding gaps through 100 ms gave .00257, and limiting
to two birds in the file gave .00805. Using only multi-call sequences
gave .00492. Predicting the score with activity, count and duration
features in other pairs and subtracting those forecasts gave .00793.
That adjustment can still use the same individuals and is
descriptive. Exact count and approximate width matching left just
two pairs on seven dates and the sign reversed (−.013). Very little
information separates response timing from the type of sequence.

The result does not rule out different calling rates, recording
choices, unobserved third calls or reactions to a common stimulus.
A switch is the next identified sequence in the table. The
observer sometimes omitted overlaps, and this analysis cannot
verify that the second bird heard or answered the first.

Run `run.py` after 0256 and 0258. It reads the development and
test populations separately. The development result is included
only to make the selection transparent.

**What changed.** Check how often a fast direction learned on
other dates works in single exchanges, look for date errors, and
test the role of ordinary activity within each bird.
