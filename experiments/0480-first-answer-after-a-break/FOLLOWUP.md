# After observing that trial order alone predicted 64/96

The raw first choices scored 57/96 on the two return visits, while
using only the ordering of first occurrences and the known class
sizes scored higher. A choice decoder sees no order input but timing
can affect behavior. Add these **exploratory** checks before scoring.

* Match each target to a distinct foil of the same listener and
  type by chronological rank within class. Take the earliest target
  and earliest foil, second of each, and so on. This minimizes total
  absolute distance among full matchings. Show correct waits,
  incorrect waits and ties separately when separated by up to four
  positions in the stream of first occurrences and for larger gaps.
  Include a check matching only adjacent presentations in disjoint
  pairs within type.
* Constrain the primary paired shuffle of the 48 labels by which
  half of that type's first occurrences each label falls into, for
  both listeners jointly. Repeat with thirds and quarters. Report
  movable labels and coarse resolution. These condition on order
  only approximately and cannot make two listeners a large sample.
