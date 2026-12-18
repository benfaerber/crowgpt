# 0434 · Are there two voices in the short run that drives colony B?

**Retrospective selection.** On inspection of 0433 a single
recording contributes 27 close mate combinations in B. One
female pair accounts for 23 of those with first starts over
127 seconds. The identities in **three** of its calls at the
beginning differ between the two studies. A short run inside
the episode is annotated as switching back and forth. Were
the two named birds acoustically distinct there? We can use
other nest recordings as references without using any examples
from this recording. We have not scored these voices.

* Use the two females from the same pair in the small colony.
  The target recording is the only shared file from B in 0432.
  Cover all their named non-song calls in 3525–3655 s, and focus
  on the 18 labels at 3592–3607 s, after four chorus labels.
  No other mark intervenes in those 18. They were **selected**
  because of their timing and labels. No claim about how often
  birds alternate can follow. Do not give the recognizer any
  information about the order, counts or neighboring identities.
* Primary. Use the **other four B nest recordings** from 0432.
  Train the 0343 spectrum and embedding classifier with all
  four female identities. Compare the scores of the two candidate
  identities for every single call. Report how often a call
  from one female outranks one from the other (the joint test
  of 0431), single-call and four-way results and predictions
  in time order. Seek ≥80% joint and ≥75% single among the 18.
  Also report all 130 s and the disputed assignments in their
  own right. There are just two individuals. No call-level
  randomization or confidence interval substitutes for this.
* Compare the same classifier trained on January/February calls
  in 0432, only length, level and microphone, or only one
  feature block. For a fixed-length 200 ms cut centered on the
  labeled call use only training and target clips of at least
  that length. Give a spectrum-only check on the first microphone
  regardless of loudness. Show scores from the frozen models
  even if an unsupervised split looks convincing.
* Secondary. Check for two different arrival-delay distributions
  and compare each microphone individually. Use 0364 split-half
  reliability checks. Close sources may share nearly the same
  delays even where callers are distinct. Test the acoustic
  separability of the 18 calls **without** any identity training
  by grouping them into two clusters using the standardized
  0343 representation and spectrum, then checking both possible
  label assignments. A fitted cluster is vulnerable to differences
  in recorder position and acoustic state.
* Remove exactly those 130 seconds, then just the central run
  in a separate check, and show how the first-second relationship
  estimates change. Show how many times the 18 labels alternate
  versus all permutations with the same counts, purely as a
  description conditional on the chosen interval.
