# Validation correction, 2026-12-19 17:08 Denver

Before any draws from a fitted generator, the all-codebook check found
duplicate streams in the underlying token store. Comparing canonical
streams (no prefix, no EOS), 13 of 4,173 screened American Crow validation
bouts matched a training bout exactly, two of them in the fixed 256-bout
selection panel. I stopped the first run at about 16,150 steps. No samples
or judge results from that model enter the experiment.

For the fresh run, remove an entire validation group if any of its codec
streams matches any retained training stream, including augmented variants
and all species. This excludes 21 validation groups and leaves 4,155
American Crow validation bouts. Redraw the fixed 256-bout panel by the
same rule from that set. The training set, seed, recipe, choice of lowest
validation loss, judge, 14,336 requests and bars in [the plan](PLAN.md)
are unchanged.

The original test split also has ten American Crow bouts in six groups
identical to canonical training streams. Keep the prespecified comparison
and report the sensitivity without these groups. The coarse 16-frame
baseline falls from 4.99% to 4.75%. A separate check of the reserved
people found no complete duplicate streams. The seven bouts with any
16-frame exact match all match in near-silence. Every matching window
has a constant first code and peak below 0.08% of the bout peak.
See [the byte checks](split_check.json). They cannot exclude edited or
re-encoded copies.
