# 0460 · Can the behavior after an alarm reveal a call five seconds earlier?

The original fairy-wren study observed greater vigilance after
a seet call than after a parrot control, and a weaker response
to a subsequent urgent aerial alarm. In the less urgent version
few birds fled. We know the design, published effects and some
totals including 9 and 36 escapes, and have inspected the
identity overlap, orders, fields and missingness. Now ask
what can be recovered in individual listeners across the two
experiments. This is a reanalysis.

## Recover the precursor

* After a two-element seet or control call, a five-second gap,
  then a two-element aerial alarm in study 2 or a one-element
  alarm in study 3. The same 30 focal individuals within each
  study receive both treatments in counterbalanced order.
  The two studies share 21 individuals by case-folded ID.
  Check identities and the coding of outcomes. Use the blind
  consolidated field including any field substitutions from
  the authors. No matching of alarm exemplars unless verified.
* Primary decision uses **seconds spent vigilant as a fraction
  of the scored gap**. Predict the trial with more scanning
  followed the seet. Report both studies, and specifically
  listeners and whole territories unique to study 3. Compare
  to using the *weaker* response after the aerial alarm,
  with order none, glance, scan, flee elsewhere, flee to
  perch, flee to cover. Also test fleeing alone and cover
  alone. Ties count half with signed counts given. Average
  equally within listener then listener within territory.
  Target 70% for vigilance in each study and 65% on new
  listeners from study 3. Use exact sign flips at territory
  level and preserve paired trials. Disclose trial counts,
  order, dependent young and any coding conflicts.
* A harder task is recognizing a single trial's precursor.
  Learn a cutoff for the vigilance fraction in study 2 and
  apply unchanged to study 3. Fit on studies with no test
  territories in common per held-out territory too. Compare
  binary accuracy to the ordinal response and use both in a
  logistic regression (C=1 on standardized measures). Repeat
  with the reverse direction. No use of timing when flying
  to fill in missing observations. Cases where the bird fled
  to cover or went out of range after the first call were
  re-run by the authors.

## Is the listener's response related to the size of the change?

* For the 21 shared individuals, test how well a difference
  in pre-alarm scanning repeats in the second study. Compare
  the change in the final response for two versus one alarm
  elements in those same birds. Use paired changes, binary
  flight and cover, and the ordinal response. The relative
  size of these differences across studies can reflect time,
  order and other contextual changes.
* A possible mechanism is that a bird that has already
  checked its surroundings is less likely to flee. Within
  each treatment compare scanning for individuals who
  subsequently fled against those who stayed. Within each
  listener compare whether the **amount of change** in
  scanning predicts the change in response between treatments.
  Compare listener pairs within study and presentation order.
  Fit a simple probability model holding out the listener's
  entire territory, with and without the actual scanning
  fraction alongside treatment, experiment and order.
  Score the prediction of flight by mean squared error.
  The measurement comes before the second call but after
  the first. No mediation or causal interpretation of a
  correlation or inference from a null is warranted.
