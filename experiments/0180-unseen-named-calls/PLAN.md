# Is the broad spectral score specific to the hand-picked solo series?

0179's best secondary feature was the average and spread of log energy
in broad spectral bands. Freeze that classifier without hyperparameter
changes. Train on all original 0139 pair recordings except the entire
dates used for evaluation. Select other observer notes without using
the waveforms. Require one unambiguous named adult with male/female
metadata, one call description, no other participants or uncertain
identification. Omit dates if no control training remains. Exclude
the exact notes used in 0139, the 0150 exchange IDs and waveform
duplicates. Use the same detector as 0139 on entire clips and all
detected calls. Test balanced accuracy at the original score threshold
and rank male/female across recordings. Include quiet and older-feature
controls. Do not change this test after examining scores.
