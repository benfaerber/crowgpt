# Named Hooded Crows, pre-analysis decisions

Archive notes, read before acoustic analysis, identify one unusually well
documented pair and a second set of named birds in a nearby park. Use only
the unambiguous singular template with one sex and one category.
The observer may have assigned categories directly from sound, including
possibly just counting. We are testing reproducibility of the distinctions,
not inferring what a crow means by them.

1. Train four-way classification (contact, appropriation, attention, reporting)
   on the two most recorded birds. Test other named birds, excluding all dates
   present in the training set. Macro recall, 25% null. Compare count alone,
   rhythm/duration, voice alone, the loudest single vocalization, background,
   metadata. The primary is count + rhythm + voice. Test the reverse direction too.
2. Train to distinguish the prolific pair from one another using voice only
   through 2025 and test 2026. Same site, opposite sexes. This is at best
   pair identification. Test background, category, calendar and equipment
   controls and with a new call category omitted from training in rotation.
3. Harder identity test. In the park, match one recording to two others of
   identical sex, site, recorder model and category on distinct dates, one
   the same named bird, one a different bird. Use spectral similarity without
   training on these identities. Report matched counts and uncertainty and
   avoid claims of population replication from the handful of birds.

Freeze any feature choices using only the prolific pair through 2025. Report
all outcomes, including a possible count shortcut. Cluster by recording date.

After the development tabulation (166 pre-2026 pair clips), counts 2/3/4/5
look almost deterministic. Include the first fixed 112 ms patch and first
duration as diagnostics. Fit standardized balanced logistic regression
C=.05 with no search. Use 5,000 Bayesian date bootstrap weights for macro
recall. For matched retrieval take one file per date per sex and label in
the largest site-device block, compare Euclidean distances standardized on
the pair, average all comparisons per query, then average queries. Shuffle
names within sex and label there, keeping the number of each name fixed.
This permutation is conditional on exchangeability over dates, which may
fail if equipment, territories or attendance change.
