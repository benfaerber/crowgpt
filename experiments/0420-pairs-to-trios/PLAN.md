# 0420 · From pairs to trios

A test of the 0415 idea in an independent species. Can an
individual marmoset's reply timing with one partner help identify
the same individual when two potential partners are present
roughly a year later? The original analysis found similar
turn-taking distributions across contexts, stable individual
call rates, a relation of rate and delay, and suppression of
individuals in trios. We inspected metadata, sample counts,
frame rates, file versions and overall call lengths, without
scoring links or comparing timing profiles.

## Data decisions

Use the 107 two-animal v2 records for enrollment and all 25
three-animal v2cleaned records for queries. Divide frame counts
by the exact supplied frame rate, with no integer rounding of
seconds. Read names in file order. Check the ordered callers
of all 11,450 pair calls against the feature table. Correct
one reversed interval in a trio only with the exact earlier
record of the two endpoints. Keep silent individuals and empty
files in the inventory.

## Test

* Typical replies start about three seconds after the previous
  caller finishes. Measure from **end to next start**, requiring
  consecutive calls by two different animals with gap 0–7 s.
  Discard ties of onset and any intervening or overlapping
  earlier calls. Pool each animal's reply delays over pair
  sessions as a reference, and independently across trio sessions
  for the query. Require ≥20 delays for a reference and ≥10 for
  a query. Use the shape only, with the same 14 equal bins,
  smoothing and distance as in 0415. Give each query identity
  equal weight. Include all eligible enrolled animals as rivals.
* Seek at least 65% of rivals beaten by the true listener,
  ten or more query animals and p ≤ .05 permuting whole
  references among the represented identities (99,999 shuffles).
  Show first choices, rank among the other represented animals,
  a one-per-trio profile variant and a sex-restricted comparison
  when possible. Compare median delay and total number of calls
  per session, since the animal's propensity to call could
  explain much of the identification.
* Sensitivity. Vary the minimum to one per pool, exclude the file
  with a timestamp repair, count only the first 30 minutes, and
  exclude responses to callers encountered in pair sessions.
  Distinguish limited coverage from a finding of no effect.
* Secondary question. Given the immediately preceding caller and
  one delay in a trio, assign the actual responder among the two
  alternatives using the older profile probabilities of 0417.
  Keep only session × caller comparisons where both alternatives
  have references and both answered at least once. Give each
  responder equal weight within a comparison and comparisons
  equal weight, splitting ties. Compare with assigning shorter
  delays to the bird with the shorter median at enrollment by
  using the midpoint of the two medians as a threshold.

These are new tests of a known timing phenomenon. The clock
and selection requirements have been adapted to the new data.
The rules do not infer whether a particular call was addressed
to either listener.
