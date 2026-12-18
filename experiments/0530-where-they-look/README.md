# 0530 · Is the next voice in front of the caller?

**246/514, or 47.9%.** The caller's head-to-beak
direction failed the matched test. Across the same pairs
the previous speaker scored 64.8% and proximity 55.8%.

[Plan](PLAN.md) · [By caller and date](results.json) · [Which marks are shared](../0524-whose-voice-overlaps/README.md)

### What counts as a change

Use all available vocal marks in the three groups.
The first voice must be a main-table event with over
10 ms free of another bird. The next onset in its file
must belong to a different bird and follow the marked
offset by 100–800 ms. Exclude ties on the first mark
and starts within 20 ms of the second. There are
1,151, 426 and 65 changes in groups A, B and C.
This conditions on a switch and can miss unmarked calls.

Compute the cosine of the angle between the initiator's
head-to-beak direction and the line to each other bird's
head. Use its median over all supplied initiator frames.
Comparing the future speaker with each other non-initiator
gave .518, or .518 after removing candidates never marked
calling in the entire group. A closer bird scored .620
and the previous caller scored .641. Ties count half.

### Same three birds on the same day

Pair events from the same initiator with different
successors. Prefer the same recording, then smaller time
difference, taking disjoint pairs. Use both possible
assignments of the two successors and add the scores.
A preference for a particular bird cancels.

| Score | All 514 | Same recording, 276 |
|---|---:|---:|
| Face toward successor | .479 | .460 |
| Successor faces caller | .482 | .518 |
| Sum both ways | .496 | .493 |
| More sideways | .512 | .547 |
| Shorter distance | .558 | .536 |
| Previous caller | .648 | .563 |

Facing scores by cohort were 186/369, 59/140 and 1/5.
Giving each of 14 dates equal weight gave .449, with
13,960/16,384 whole-date sign flips at least as high.
This is a symmetry check within three groups. The
result was .556 on 198 pairs with tied previous-speaker
predictions, .441 on 177 with distance contrast below
100 mm, and .465 on 333 with head displacement contrast
below 10 mm. Contrast means the absolute difference
between the two assignment totals. A beak vector is
only a proxy for visual orientation.

Run `python run.py` with the 0524 data. The source of
the 3D positions and caveats about time windows are
described in 0529.

**What changed.** Drop this simple facing rule. Include
recent speaker identity and spacing in future controls
for apparent addressee information.
