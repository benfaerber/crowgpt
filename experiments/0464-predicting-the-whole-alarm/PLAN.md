# 0464 · Can two edited calls predict a natural one?

Three playback experiments on New Holland honeyeaters each
involved 24 adult listeners, two per playback set. The first
played intact alarms of 1, 3, 8 and 13 elements. The second
played the first element alone from calls of these original
lengths. The third played the fourth element from an eight-
element call 1, 3, 8 and 13 times, with an 80 ms gap. Each
study also had a control from another species.

The authors' analyses find that longer source calls cause
more flights in the first two studies, as do more repetitions
in the third. We know the trial design, listener, playback
and set codes and published results, including a total of 46
alarm flights in study 1. Before scoring individual outcomes,
ask a harder question. **Can we predict the probability of
immediate flight in study 1 using only studies 2 and 3?**

1. For each test listener remove them and the other listener
   assigned their test set from both training studies. Also
   exclude all playbacks whose set shares the first three
   characters with the test set. Check whether this likely
   caller code could also be the listener. The identity of
   the actual sound within a set isn't confirmed across
   studies. Ignore the neutral controls, which produced no
   flights in any experiment.
2. Let A(k) and B(k) be the proportions fleeing in studies 2
   and 3 for length k. Add half a success and half a failure
   per cell. The prediction is A(k) plus a second chance
   among the birds which stayed. Estimate that chance from
   B as max(0, (B(k)−B(1)) / (1−B(1))). This discounts flight
   to a single copy of the repeated element. Neither main
   effect needs to be estimated on the natural calls.
3. Compare mean squared probability error on the 96 natural
   alarm trials with A alone and B alone. Seek improvement
   of at least .01 over **both**, with positive gains over
   each on more than half the 12 sets. Also report combined
   odds using B(1) as reference, unadjusted independent
   chances, mean, max, constant .5 and a benchmark allowed
   to estimate rates from natural calls played to other
   sets. Show actual and predicted counts for each length.
4. Check excluding all study 1 listeners, same codes in
   either role, the effect of leaving out training sets,
   and timing of the differences on study 1's videos.
   Compare different subsets of listeners. No inference
   about actual independent neural processes. The two
   manipulations need not isolate the same contributions
   as on a natural call. The later sound can also maintain
   or cancel an initial decision. Repeated experimenters,
   sites, birds, exposures and sources limit the comparison.
