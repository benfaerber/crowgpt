# Who is it among birds of the same sex?

Train on 0139 only, test on the 0180 additional clips. Exclude each
test date and use the most represented site and recorder combination
outside the pair. Require at least two training dates per candidate.
For every pair of same-sex birds with eligible tests for both predict
the binary label using a balanced logistic model of spectrum, plus
the 0139 voice descriptor, background and count separately. Report
accuracy per pair with equal weight for each side. Also use matched
comparisons within call count and across three dates, and a
leave-date-out test within all available clips with a label permutation
control. These are repeated observations of a small number of birds.
