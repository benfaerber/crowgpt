# 0523 · Flagging an overlap

Move from two-clip comparisons in 0522 to scoring one
clip. Take the midpoint of the two mean primary residuals
in the 196 comparisons as a fixed threshold. Apply it to
eight other files with natural and variable rates of
overlap. Give each bird pair the same weight.

* Use the 0516 files. For the primary labels use the
  named individual for clean, consolidated or uncertain
  boundary marks, on either body or room microphones.
  No crosstalk marks. Require finite times inside one
  excerpt. Merge connected overlaps. Score singles and
  two-interval groups containing both birds only, using
  their union. Keep at least 768 samples as in 0522.
  The inventory before the length restriction gives
  62 isolated two-bird events in seven of eight files.
  Also report using only matching body channel marks.
* Use four room channels and the 512-sample 0522
  residual. Target at least 60% mean sensitivity (files
  with both classes) with at most 20% mean false alarms
  (all files). Report the actual fraction of false
  flags, ranking accuracy within each file, performance
  by duration, and a paired comparison of overlaps to
  singles matched on log duration within file. Compare
  to single-channel entropy. Separately show performance
  on **all** eligible marks from 0518 and selected
  clean singles from 0519.
* Closely adjacent intervals, collisions involving more
  than two marks, and noisy unmarked times are outside
  the primary definition. Supplied intervals themselves
  can expose overlap because merging increases length.
  Check a fixed 768-sample center cut on eligible events
  as a sensitivity test. No tuning on these scores.
