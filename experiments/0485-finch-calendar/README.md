# 0485 · The calendar in their mistakes

[0477](../0477-the-erased-calendar) found that lingering responses
to previously rewarded call types let us recover **79 of 119**
consecutive transitions in a playback experiment with 12 zebra
finches. The strongest two predictions per bird gave
[23 of 24](../0484-which-links-to-trust). This is a way to
inspect the mistakes too, and to try the rule on another table.

## Offline notebook

Run `python run.py` with the research files for
[0469](../0469-decisions-on-the-last-day) and the scientific
Python environment for [0481](../0481-subtracting-the-calendar).
Open `data/experiments/0485-finch-calendar/index.html` in a
browser. Everything needed for the calculations is inside.
Optional source links come from a local `credits.json` in that
same output folder. Neither inputs nor generated HTML are tracked.

* Choose any bird. The letters are assigned in shuffled order for
  that bird. Read both sequences from left to right. A check
  between two letters means these targets were consecutive in
  that direction, regardless of their absolute positions.
* Try **listener 11**. Eight links were wrong, but the two most
  strongly supported links were right. Select any bar to display
  the best order with that transition forbidden. “Find a miss”
  cycles through wrong predictions. The margin is the difference
  between two scores, with no probability calibration.
* Inspect the error matrix. Select a cell or move with the arrow
  keys to see the original counts and the contribution to the
  score. Change the ordering of the axes. Compare against reverse
  errors. Only the off-diagonal rates go to the primary solver.
* Change the rule. Averaging both directions drops to 20 links.
  Focusing on the immediate predecessor gives 67. A separate
  diagnostic uses the true training calendar and an estimate from
  other boxes to remove a history term, leaving 20. These use
  the same birds. No new biological sample.
* Paste a square CSV or use the selected bird's original rates.
  The solver runs locally and sends nothing. Counts and answer
  keys come into the notebook for explanation and evaluation.
  They are outside the solver interface.

## Standalone solver

The search is also usable without a browser, scientific packages,
or any of the study data. With Node installed, run these commands from this directory.

```sh
printf ',0.1,0.1\n0.9,,0.1\n0.2,0.9,\n' | node decode.cjs
node test_order.cjs
```

Use 2–11 rows, comma-separated rates in [0,1], no headers and
no missing off-diagonal values. Identical task order on both
axes, target down and presented type across. Leave the diagonal
empty. The example returns zero-based order [0,1,2], score 0.575
and margins 0.225 and 0.375. The JSON includes each best
alternative and a flag if the winning order ties. The
[JavaScript module](order.js) also accepts a numeric matrix as
`require("./order.js").solve(matrix)`. See [0477](../0477-the-erased-calendar)
for a Python version with full enumeration.

### How can it run interactively?

For each unplaced task, the score it would get **next** is a
known bonus from the current prefix. Move it back q slots and
this bonus is multiplied by decay to the power q. At most the
largest q values in its row for remaining possible predecessors
could be added, largest one nearest. Maximize over q separately
for each row and add up. At least one row must be next, so
subtract the smallest penalty for committing a row to that slot.
This remains an upper bound because actual rows cannot each
choose their own predecessors and positions independently.

Prune a prefix when this bound cannot improve the answer.
Repeat for alternatives, tracking which winning links still
could be absent and comparing to the weakest incumbent among
them. A branch containing a required-to-be-absent link cannot
help with that particular alternative. Ties within 1e−12 take
the first in lexicographic order. The reduction in work depends
on the table. The worst case is still factorial.

## Checks

* `node test_order.cjs` checks 112 small matrices against direct
  enumeration with ties, zero and unit decay, and every possible
  single-link exclusion. Also checks invalid CSV.
* `python -m pytest -q` checks diagonal omission, safe embedded
  JSON and credit link handling without requiring research files.
* With the notebook built and the repo's browser tests available,
  `node check.cjs` compares the primary solutions and **119**
  best alternatives to exhaustive search, checks the two other
  date-free rules, exercises 476 link selections, four modes,
  arrow keys and custom tables offline, and checks widths from
  320 to 1,440 pixels.

## What changed

The score is fast enough to inspect competitors interactively
and simple to reuse on other error tables. It remains to test
the rule on new, independently scheduled listeners. A trained
response can reflect the experiment’s history even if the calls
also carry information about natural behavior.
