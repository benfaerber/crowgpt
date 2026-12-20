# Two supporting checks

2026-12-19, while the screened generator was training and before drawing
from it. Neither changes [the bars](PLAN.md).

## Where does the token help predict a real recording?

Use the 1,349 real, canonical six-second bouts already decoded for the
independent check. Supply the actual microphone bucket, unit count,
duration and all preceding audio tokens. Change the region alone. Score
the log probability in bits of the **audio** targets in the first five
codebooks at temperature 1, using the training legality mask. This omits
any reward for predicting the region, the rest of the prefix or EOS.

For each bout, compare bits per second saved by the true region against
the average of the other five named settings, and against unknown. Also
compare the two West settings against the three East settings on West
recordings, and the reverse on East recordings. Average within person
and region, weight regions equally within each side and the sides equally.
Resample people for intervals. This cancels any fixed preference for
one label on every recording.

Show full bouts, frames inside redetected isolated calls, and quiet
frames below the floor plus 6 dB outside the same shoulders as the gap
control. Time is approximate because codec frames overlap. A gain in
quiet frames alone would be evidence for predicting the background.
Preceding audio may already give away the region. Even a clear gain
would leave the question of *generation* to the matched draws.

## Six labelled examples

For each of the first two microphone settings take the first matched row
in draw order where Interior West, Northeast and unknown all last at least
one second and each has an isolated call with median American Crow score
at least 0.5. Skip a microphone if no row qualifies. Do not consult
regional predictions. Render the three complete bouts together at 24 kHz
with peak levels matched. This selects recognisable examples, so count
no listening results and use all requests in the study as planned.
