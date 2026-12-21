# Does the 0257 slowing travel to wild recordings?

A second independent set contains wild and numerically cued crow
sequences. Both provide individual call duration and ordinal
position. Only the wild set includes a timestamp. An inspection of
column names, counts, and an example sequence suggests that these
are onsets. Verify monotonicity and compare possible conventions.
The published comparison already concerns final lengthening
and shorter calls in longer sequences. The primary here is the
change in start-to-start interval and the relative roles of
silent gaps and call lengths.

## Decision

Take all complete wild sequences of at least three calls with
positions 1 through n in the same file and a consistent recording
ID. Interpret DateTime as the time of call onset. Require positive
durations, no overlap exceeding 5 ms, and gaps of at most one second.
Compare the final inter-onset interval to the opening interval,
with the same weighting as 0257. The outer grouping field in this
collection is a recording block, not verified identity. Test
positive mean by one-sided sign flips over recording blocks with
the 0239 settings. Require at least 30 blocks and p < .05.

Report last vs first widths, last vs first silent gaps, penultimate
vs first width, reset coverage, possible interpretation as offsets,
and sensitivities to gaps and missing data. A time repeated across
nominally different files may signal shared audio. Check patterns
of rounded durations. Compare widths and the shape of the last
several calls in the lab and in the wild separately by sequence
length. Individual bird is known in the lab but recording days
and cued numbers are absent from the table. Do not conflate
completed sequence size with the number that was requested.
