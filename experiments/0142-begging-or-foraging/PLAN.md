# Can an American Crow begging model distinguish two juvenile activities?

Freeze the 0110 archive head as is. Score only Xeno-canto notes for the
principal Hooded Crow observer from 0139. The test material is a different
species. Use May–August only. Young must be tagged. Contrast two situations
involving food, so a generic "juvenile present" or "near food" detector
has less opportunity. No caller ID inferred.

* Primary: observer reports begging versus juveniles foraging (no mention
  of begging). Exclude ambiguous and mixed descriptions. Form a score per
  recording from the mean of non-overlapping three-second BirdNET embeddings,
  then a mean per date and class. Compare with ROC AUC. No target-species
  fine-tuning or threshold. This tests a human classification that could
  depend on the sound itself.
* Stronger independent criterion: observer reports actual feeding of a young
  bird versus juveniles foraging. Cases where a young bird merely wants food,
  or a parent refuses, do not count as delivered. An association would not
  show a successful request or a causal effect. Also compare actual feeding
  to explicit refusal among requests, if possible.
* Inspect the same dates and the same named youngster separately. Compare
  automatically isolated high-energy notes with equally processed quiet
  audio, loudness, recorder time of year, and duration. These controls are
  descriptive. Report the paired denominators even if very small.
* Whole-date weighted bootstrap and joint date permutation of scores
  for unpaired comparisons using a single date contrast per independent
  day (resolve dates with both labels separately as paired tests).
  Holm over two main contrasts. Require at least five dates per arm.
