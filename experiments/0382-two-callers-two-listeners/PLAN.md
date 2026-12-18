# 0382 · Do two callers distinguish the same two elephants?

The published work on individual address, the alternative
explanations based on caller identity and time, the size of the
observational data and the rarity of balanced comparisons are known.
Here we want to ask a narrower question than whether any receiver
can be predicted. When A and B each address X and Y, do the acoustic
differences point in the same direction? This is a test of a shared
sound pattern. Different callers might address the same receiver
using entirely different cues. This test cannot detect those.

## Count design support first

Use the 437 rumbles with certain caller and receiver labels from
469 supplied records. Enumerate all quartets of distinct individuals
with all four directed edges. Each side is a pair of calls by one
caller to one each of X and Y. Use the coarse behavior categories
greeting, care and contact.

Primary eligibility requires both calls on a side to have the same
context. The contexts on different sides may differ. No day of A
can also serve B in that comparison. We counted only **five** such
quartets and six raw combinations before inspecting feature values.
Report the maximum count using no animal more than once, the
number of distinct recordings, contexts, dates and directed links.
Enumerate tighter restrictions of a single context for all four
calls, or within-day matches on each side. Also report the design
numbers dropping context, dropping caller certainty, or requiring
certain context as sensitivities. Do not use the relaxed subsets
to increase the primary sample.

## Feature test

- Use the twelve supplied means of cepstral components. Divide each
  component by its standard deviation over all 437 eligible calls,
  a label-blind transformation. Compute the cosine of the two
  within-caller differences, X minus Y both times. A positive cosine
  means the correct mapping costs less total squared distance than
  a swapped mapping. Split zero equally. Average decisions and
  cosine within a quartet then average across quartets.
- Compare to the supplied 74 spectral components with the same
  rule, and to log call duration alone. Report all five results
  individually with anonymized identifiers. No feature searches.
  The component basis was computed by the data authors on the full
  corpus. No out-of-sample trained classifier is being evaluated.
- Check if context matching also leaves repeated encounters with
  the same two recipients by one caller on four separate dates.
  Average features per date within caller, context and recipient,
  then compare disjoint date pairs of X and Y, averaging first
  within caller, context and recipient pair.
- The unit is sparse and partly shared, so report design limits
  and descriptive scores. No population significance test on a
  handful of dependent contrasts. This uses the observational
  measurements only. A positive result could reflect age,
  affiliation or environment, and no result here tests whether the
  recipients recognize these calls or resolves the playback study.
