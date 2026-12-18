# 0534 · A caller's posture

Static shape nearly matched the full model in 0529.
Can a single interpretable measurement transfer? The
earlier results include aggregate scores from all groups.
No particular posture has been scored in this analysis.

* Use 0524 main events with >10 ms clear on both sides
  from all other birds' marks. Pair the first available
  call in a file with the next available one by a different
  bird as in 0529, using each event at most once. This
  gives two events and two birds. Match identities to
  calls by comparing the change in the same feature
  in those two birds between the two events. No benefit
  for always favoring one bird.
* A bird has five landmarks. Average the ten
  inter-landmark distances, their ten vertical differences
  and the ten vertical direction cosines separately
  across frames. Choose the one signed scalar with the
  best paired accuracy in group A, in order as listed,
  breaking ties lexically within a type. Apply unchanged
  to B and C. Require ≥60% in each with a positive
  direction in at least five of their six dates. Compare
  the previous full score on these pairs. Report each
  speaker when comparing its own call state to its state
  when another bird calls.
* Check starts within 1 second and the stricter case
  where both birds' median tag positions stay within
  50 mm between the two events. Check the same score
  when assignment is made from the first, middle, last
  frame, or temporal change. Report other measures
  descriptively after the primary test. Head elevation,
  posture, movement, viewing geometry and tracking error
  can all produce differences. This is a conditional test
  on known vocal windows.
