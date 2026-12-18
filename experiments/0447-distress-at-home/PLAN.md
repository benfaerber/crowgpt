# 0447 · Can calls identify which visit followed a disturbance?

In an existing field study a female jackdaw could hear a
disturbance in the nest box while her partner was away.
Separate naturally observed disturbances were also recorded.
The original study documents changes in the male's behavior
afterwards. What could a listener tell from the **female**
alone on the visit when the two birds were together again?
Here compare that visit with the immediately preceding visit.

The published analysis, table headers and the first few rows
are known. We know that the original paper found mixed effects
on female behavior. We do not know whether the pairwise
predictions below will work.

* Use the treatment and return-order filters of the original
  study. Keep pairs where the male did not get back first
  and the calls could be coded. Verify against the visit
  and whole-observation records. Do not silently pool visits
  with different pair identities. Describe any discrepancies.
* At the visit level, compute the fraction of time together
  spent begging, in female chatter, and in contact calls. Learn
  the direction of their changes on experimental visits only.
  Standardize by the training root mean square change in each
  behavior, give each pair equal weight. For a test pair,
  project its two vectors onto the training mean change after
  scaling. Choose the larger projection as the later visit.
  Ties half. Test leave-one-pair-out in the experimental data
  and train on all experimental pairs to predict naturally
  occurring disturbances. Seek ≥70% in the former, ≥5/6 in
  the latter and p ≤.05 in the former over all whole-pair
  swaps with refitting. Use separate tests for the two
  sources. Evaluate each feature univariately, raw duration
  and count, male calls, time together, and the male-first
  pairs as diagnostics.
* Also test a transparent fixed prediction that a smaller
  fraction of time is spent begging after the disturbance.
  Show visits with the same food status. Food and visit
  duration can themselves depend on the situation. Neither
  measure is a randomized control. Check whether the female
  measures could instead distinguish the visits in which
  the male provided food, irrespective of order. There are
  no comparable undisturbed female-call measures over the
  same sequence of visits in the supplied controls. No
  interpretation as a translation or as evidence about which
  cues a particular male actually used.
