# Can an American Crow detector find Hooded Crow rattles?

A Xeno-canto observer describes many Hooded Crow rattles, sometimes
followed by a coo or a click. Before analyzing components, test whether
there is a transferable acoustic signal. Train only on the local
hand-labeled American Crow segments in 0109. Pool duplicate 3 s
windows with a positive label if any overlapping labeled start in
that window is a rattle. Standardize the BirdNET features and apply
balanced logistic regression at C=.05 as in 0109.

Score the 3,179 files of 0139's observer, at most 180 s per file,
without fitting to their labels. Use maximum score over 3 s windows
at a stride of 1.5 s with a final window reaching the end. Pad short
files. Maintain a single audio hash per file. Include files over
180 s only as a check. A positive mentions rattling in the first
paragraph except two explicit descriptions of lookalike sounds
(woodpigeon noise, comparing a beak clatter). Do not use these
ambiguous files as negatives either. Use other crow descriptions
without that word as unlabeled comparisons.

Primary ranking is within date, location and device with duration
within a factor of two. Compare all possible date-matched controls,
then average per positive and per date. Include sign flips and
date-weighted uncertainty, a narrower duration tolerance and single-
versus multiple-sex matching. Also compare same named bird mentions,
particularly L.C. and Mave. Report raw-ranking results and contrasts
against score in the lowest-energy window. A win is a higher score
in the described recording. AUC does not establish function or a
bird's identity.

For subsequent acoustic discovery split every date by a fixed hash
before viewing spectra. Results of the transfer test are allowed on
both halves, since the predictor has no training here. Do not use
the test dates' new sound readings for development of the suffix search.
