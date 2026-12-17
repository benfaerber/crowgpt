# Can crow sound tell that a raptor was around when nobody said so?

Written 2026-12-16, before fetching the checklists. Only the 213 already
cached by 0116 were opened, to learn the file format.

Every Macaulay recording of an American Crow belongs to an eBird checklist:
how many crows the observer counted and which other species they saw on the
same outing. Earlier labels came from remarks about the sound itself, written
by people who noticed something worth a remark. A checklist is filled in
regardless, so its labels do not depend on how the crows sounded.

13,311 recordings point to 11,398 checklists. 1,415 observers have at least
two, 9,561 checklists between them, so one person's outings can be compared
with each other.

## Labels

* **Crow count**: the number reported. "X" (present, not counted) is missing.
* **Raptor**: any hawk, eagle, falcon, harrier, kite, osprey or owl reported
  on the checklist. Vultures are not raptors here. Complete checklists only
  (`allObsReported`), or an absence means nothing.
* A raptor on the list may have been a mile away and an hour later. This
  weakens the contrast and cannot create one. The **tight** subset is
  checklists of 30 minutes or less covering 1 km or less.

## Tests

Observers are split in half by a hash of their id. The development half fits
and chooses. The held-out half is scored once. The unit is the observer.

1. **Positive control.** The 0109 crowd score, frozen, against the reported
   crow count within observer. Pass: mean within-observer rank correlation
   above 0 with a 95% interval that excludes 0. If this fails, the checklist
   does not describe the recording well enough and test 2 is not read.
2. **Primary.** A logistic model on crow-window embeddings, averaged per
   recording and fitted on development observers, ranks raptor outings above
   the same observer's other outings. Tight subset. Pass: held-out
   within-observer AUC of 0.58 or more, interval above 0.5, and at least 0.03
   above the same model fitted to crow-free background windows.
3. **What carries it.** Repeat test 2 with crow count, outing length,
   distance, number of species, month and hour removed. Species number matters
   most: a longer list holds more raptors.

Windows in which BirdNET hears any raptor at 0.1 or more are dropped, so the
model cannot pass by hearing the hawk.

## What the outcomes would mean

* **Passes**: crows sound different when a raptor is near, measured without
  anyone interpreting the sound. Next is which part of the call carries it.
* **Control passes, primary fails**: with this many outings, a raptor on the
  list leaves no usable trace in the recording. Report the smallest effect
  the test could have seen.
* **Control fails**: checklists are too loose to label recordings. Stop.

## Added before any checklist was joined to a recording

2026-12-16, while the checklists were still downloading:

* Recordings longer than five minutes are scanned for their first five only.
* Files under six seconds give no window and drop out.
* Windows come from 0119's scanner unchanged, and 0119's own files are reused
  for the recordings it already covered.
* eBird began limiting the fetch after about 800 checklists, so the list was
  cut to what the tests can use: outings with at least one crow window
  (American Crow 0.25 or more) and one crow-free window (no corvid at 0.05),
  both without a raptor, from observers with two or more such outings. That is
  4,182 outings from 710 observers. They are fetched in turns, one per observer
  at a time. Checklists fetched under the earlier order that are not on this
  list are not used. Scoring waits for the whole list.
* The scoring code (`run.py`) was rehearsed on invented reports before any real
  report was joined to a sound. With no planted effect the tight test gave 0.480
  (0.415 to 0.544); with a planted one it was found. If about a third of outings
  list a raptor, the tight test has some 128 held-out observers and can see an
  AUC of about 0.595 four times in five, and the test on all complete checklists
  0.567 with 255. A tight result just under the bar is therefore weak evidence
  of nothing, and will be reported as such.
* Control test: held-out observers with three or more counted outings. Sound and
  circumstances are centred on each observer's own mean before any fitting.
