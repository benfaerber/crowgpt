# 0404 · Which sound went with which answer?

With two calls from one bird and two replies from another, the
learned rule recovered the pairing **46.3%** of the time, below
the 55% target. This gives no reliable way to match answers from
sound alone across recording conditions.

[Plan](PLAN.md) · [Results](results.json) · [Stimulus selection](../0403-which-call-draws-a-reply/)

## A swap with the speakers held fixed

Start from 0403. Require a reply lasting 50–250 ms, no intervening
call and 50 ms clear around the reply. Learn from 9,694 exchanges
at fixed or random playback intervals. For two exchanges 3 s or
more apart within a ten-minute block, compute the difference
between stimulus feature ranks and the difference between reply
feature ranks. Average their outer products within session, then
within each of 14 living subjects, then across subjects. Exclude
the original pair and the new recipient from live training roles
for each test. See 0403 for the limits on voice identity.

On replay of natural sequences, compare this matrix with the one
for the candidate assignment. A positive inner product picks the
actual order. Reversing the assignment just reverses the sign.
Stimuli are measured on the original recording, replies on the
new one. There are 1,144 test exchanges, 949 in the 2,042 comparisons
from 13 replays. Within each comparison the two possible matches
share both speakers, day and ten-minute block.

| Selection or rule | Accuracy by source | Sources above half |
|---|---:|---:|
| Full score | 46.27% | 3/7 |
| Longer reply to longer stimulus | 51.60% | 4/7 |
| Within one minute | 42.31% | 3/7 |
| Response lags within 100 ms | 48.64% | 3/7 |
| Stimulus lengths within 20 ms | 45.09% | 2/7 |
| Substitute each next eligible reply that day | 51.73% | 4/7 |

The primary one-sided sign-flip p is .758 across seven original
sessions, after averaging within replay and then within original.
Weighting nine listeners equally gives 50.29%. Keeping one replay
per source and recipient without repeats gives 50.94%. Pooling
comparisons gives 1,053 wins of 2,042, mostly from the busiest
recordings. Calls recur in many comparisons and some birds are
heard in more than one role.

Run `run.py` after the 0401 clock fits using the 0396 environment.
No timestamps or identities enter the acoustic assignment score.

**What changed.** The observation that some acoustic features
covary across exchanges does not suffice to identify a specific
reply on replay. Preserve the timing and caller assignments for
that job.
