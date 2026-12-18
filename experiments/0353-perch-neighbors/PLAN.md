# 0353 · Beyond the mate list

In colony A, a researcher checked which birds were close to each other
at 15 minute intervals. A published network shows connections from these
scans. Can the timing of calls tell close neighbours apart from other
birds even **outside** the documented partnerships? Also ask how much
of 0340's result survives if all candidates have a visible connection.

This is a new use of the same birds. We've seen the figure and the
0340 results. The graph reflects both 2020 and 2021. Use only 2020 calls,
omitting the pair formed later as a nonpartner comparison. Exclude all
within-unit links from the neighbour target. The picture can't say who
was on which perch when a call was made.

Use the original 1024 pixel network in Figure S5. Recover binary ties
without consulting the calling statistics. Look for a straight dark
line between each pair of node labels. Check uncertain cases visually,
check every degree against the plotted sex distributions, freeze the
reconstruction in a separate step. Identify any ambiguous edges explicitly.
Do not infer exact scan counts from line width. If a raw matrix is
available prefer it to the figure.

For each focal bird that has both a neighbour and a non-neighbour
eligible, score a win if the neighbour gets a higher timing score.
Count ties as half, average within bird, then across birds. Primary
score is 0340's normalized first second. Compare with the 2–12 second
measure and the first-to-later ratio. Quantify variation over dates
holding the proximity network fixed. For the primary statistic enumerate
permutations keeping the nesting units and sex intact, i.e. swap whole
pairs, whole triads, males within triads, unpaired females. Only the
timing graph moves. Use the full permutation distribution including
identity. One-sided, require p <= .05 and lower date interval above .5.
The small permutation space, variable degrees and uncertain change of
partner make this a limited check. Also show a version excluding both
members of the later pair altogether, and a version with same-sex rivals.

Separately score 0340, restricting rivals to birds connected to the focal
in the proximity network, with and without sex matching. Check whether
pairs rank above other neighbours and the strongest nonpartner edge.
Describe proximity strength using line width only as a sensitivity.
If the published graph already singles out mates by that measure, state
it. This cannot control for differences in how long birds sat together.
