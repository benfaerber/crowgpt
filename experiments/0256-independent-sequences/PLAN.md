# Can we test sequence timing on calls with named callers?

Evaluate a new public annotation table. It has 13,308 calls with
onset, offset and a subject field, alongside 33 individual records.
The original comparison concerns call duration and sequence size.
Our interest is in how timing changes over a sequence and when
other identified birds are present. The methods describe opportunistic
sampling of captive birds, omissions of unknown and overlapping
vocalizations and separation at pauses over one second. A gap in
this table therefore need not be silence. Never infer avoidance of
overlap or the absence of an answer from a missing mark.

## Audit before any sequence experiment

Check file keys, dates, population and group inconsistencies,
duplicate call times, completeness and explicit comments. A first
look at structure shows that the same sequence number often recurs
for multiple birds within one file. Preserve the individual in the
key. Check that counts and durations agree and times are monotone
after sorting. Examine how the completeness flag, duplicates,
implausible timings and decisions about boundaries affect coverage.
Preserve recorded flags as separate fields. No editing of source
tables. Work with local anonymized within-table IDs. Document
numbers by population without exporting raw timing data.

Only consider a recording for cross-bird analysis if we have
a credible shared clock. Reserve the larger population for a future
held-out cross-bird test after developing in the smaller. The audit
and single-bird questions can use both.
