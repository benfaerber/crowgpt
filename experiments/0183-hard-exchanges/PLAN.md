# How much does correct segmentation matter?

Prompted by 0182. Freeze all 28 text-coded 0140 pair exchanges as
targets and exclude all their dates from training on 0139 solos.
Independently verify the 0182 key against 0140. For all 28 use the
0139 detector and the first/last thirds of events. Count missed files
and report the 13 marked cases and remaining 15 separately. Repeat
on all 0150 cases with two annotated starts, using 250 ms of the
first note alone per side, irrespective of count and annotation
quality. Use 0139 solos on the excluded dates to measure how often
the model calls a switch where the description names one bird.
Check how a sex classifier trained on other identities ranks exactly
the same exchanges. Evaluate unforced assignments and known-pair
ordering separately. Include a same-file shift to nearby noncall audio
as a control, avoid interpreting marks as ground truth.
