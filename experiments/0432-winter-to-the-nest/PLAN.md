# 0432 · Can winter calls identify the female at the nest?

One study supplies named general vocalizations. A second analysis
identified examples of a specific loud nest call. **Seven recordings
are shared between these collections.** Of 356 nest marks in those
files, 350 agreed on the caller using a temporal crosswalk. That
overlap can connect identities but cannot be used for independent
testing. The nest study established individuality *within* this
one call. Here we ask about recognition between seasons using the
two sets of labels and no enrollment on the nest recordings.

## Set before extracting scores

1. Audit the 3,417 nest rows, including the 710 assigned to ten
   females in the two captive colonies. Use the single-letter
   spelling correction between tables in B. Verify temporal
   agreement on the shared material and keep the six discordant
   identities visible. Use the nest labels for the primary analysis.
   Retain all 14 captive recordings. Do not equate unlabeled
   examples in the other collection with confirmed non-nest calls.
2. Train on [0343](../0343-voice-check/README.md) clips from
   January and February alone, A in the first year, B in the last.
   Use all eligible references (50 ms separation) by the six A
   and four B females in the nest study, no males. Exclude
   observer notes containing 'beg', 'nest' or 'bouin'. Use 0343
   features from the strongest microphone in the call for train
   and test. No identity-dependent microphone or channel choices.
   Check exact waveform digests, date and recording separation.
3. Train separately by colony. Unchanged 0343 spectrum plus
   embedding, training-only scaling and classifier. Main outcome
   is how often a single nest call ranks its own identity ahead
   of another winter female from that colony. Count ties half,
   average within the true caller and give each bird equal weight.
   Compare with all 6! × 4! correspondence assignments keeping
   each test identity together and in its colony. Seek ≥70%,
   one-sided p ≤.05 and above half in both colonies. Also show
   first choices, pooled and per bird, and 0431's two-call task.
4. Compare duration, levels and channel, unmarked 160 ms audio
   and each sound block alone. For files with only nest labels,
   gaps could contain other calls. For files shared by the studies
   use the union of labels to find gaps. Check a fixed first
   microphone, clips with 1 s clearance in training, the extra
   winter female with no nest labels, all shared vs new recordings,
   omission of discordant labels and omission of the next-year
   female. Show blind one-to-one bundle matching with its added
   assumptions. Check onset alignment acoustically.
5. There are few identities, one extra year for a single bird,
   season and date effects, tight connections between identity
   and position, and potential observer circularity. Winter is
   an observable enrollment condition. Without a call inventory
   it is not proof of an entirely different call type or that
   the colony itself would solve this task.
