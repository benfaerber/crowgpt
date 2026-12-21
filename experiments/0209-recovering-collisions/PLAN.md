# What did the learned detector fix?

On exactly those 0206 cases with at least two independent reference
events per source, compare the blind detector, original spatial
masks with isolated examples, 0207 loose masks, and 0208 activity
with both choices of examples. Keep primary thresholds frozen.
Compute precision and recall at ±100 ms, and recall at ±50 ms.
Break recall and mean signed errors down by whether an opposite
source began within 100 ms of the same onset, versus all other
starts. Check precision, residual phase bias and complete sequences
for each contributor and split. Count opposite trains on single
tracks. Use file means then contributor means for differences and
95% exponential-weight intervals. No biological interpretation of
a replay test.
