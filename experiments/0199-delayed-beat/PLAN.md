# Does the first source come back late?

The secondary 0197 results had a longer onset interval relative to
forecast among continuing cases after entries, in all four samples
(+33, +28, +44, +48 ms). These are selected results on earlier data.
Freeze the decomposition before looking at additional timing definitions.

Use 0197 matches with an A continuation on both sides (including
controls), within 1.2 seconds of the latest A onset. Recompute the
forecast error as second difference on the three A times, independently
for onset, center, peak and end, keeping identical three events and
matches. Contrast change in event width. If detection misses the first
part of an overlapping A call, onset should shift more than end.
Also measure actual next interval and previous-interval imbalance,
elapsed fraction, and the proportion more than 100 ms late.
Summarize per file and contributor. Include pooled American Crow,
all other species together, and all data, sharing contributor weights
across species. Show medians and influential-contributor checks.

Predefined checks: tight tempo (80 ms), strong species coverage (.5),
high purity (−2 dB), no opposite stream start until after the control
outcome time limit, and no B at the forecast time (B ended at least
60 ms before that time). Repeat taking only occasions where a matched
control's current interval is within 50 ms of A, compare with reference
from two preceding intervals where possible, and show distributions
rather than relying on the mean. Conditioning on continuing in both
arms can bias this analysis. Use a known unchanged source to check
selection and measurement biases in 0200.
