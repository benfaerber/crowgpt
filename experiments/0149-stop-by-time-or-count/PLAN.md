# Can an unplanned stopping model give the same clue?

Exploratory benchmark motivated by 0147 results. Consider sequences
with at least three caws. Use only the first interval T to forecast
whether a fourth caw occurs. Conditional on reaching three, suppose
there is a constant probability per unit time of stopping. Approximate
time to a fourth caw by the first interval. Then P(4+) = exp(-rate*T).
Fit rate using 0147 training sequences. Compare log loss with a constant
chance of continuing at three (count only) and with freely fitted
logistic pace and acoustic models. Repeat for four vs five or more given
at least four caws. For this comparison too use only the first interval.
The prediction rule consumes no future information beyond the target's
minimum count condition. These are different risk sets.

Also model 2,3,4,5,6+ from the first interval. Use separate baseline
hazards per position for both count and time models. Time uses a fixed
coefficient of one on log T in a complementary log-log model of stopping.
Compare learned slope per position and a free first-interval multinomial.
If a simple stop process captures the benefit, the early pace association
by itself does not require count planning. If the clock fails, other
unplanned mechanisms remain possible. The estimated waiting time is a
proxy. No physical stopping times or respiratory quantities are observed.
