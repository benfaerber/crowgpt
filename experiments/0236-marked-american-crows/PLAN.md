# Can we count calls by identified American Crows?

The metadata audit found a 2006 series of 604 recordings, with individual
codes and counts inside the vocalization table. This is a reanalysis of
existing recordings. The study design and metadata have been seen. No
waveform measurement has yet been joined to these counts here.

Take a single annotated row per file with one unambiguous, complete
individual code, known sex and stage, consistent with the year suffix.
Exclude alternatives, overlapping birds, unbanded codes and exact audio
duplicates. Report corrections to codes explicitly. Do not infer identity
from a filename. A field attribution is evidence, not a guarantee of a
single audible bird. Treat repeated four-letter territory codes as groups
for blocking, without assuming genetic kinship. Keep other files indexed
for diagnostics, never silently turn missing values into zeros.

Check the unchanged 0139 detector on complete recordings annotated
as adult call, juvenile call or juvenile beg. Give exact agreement and
absolute count errors with equal weight per territory as well as raw
counts. Show a duration-only baseline fit outside each territory and
a second detector with settings chosen only on training territories.
Because editing can affect duration, also show a constant baseline.
Use date exclusions,
high-quality records, and alternate units as sensitivity checks.
Counts are a test of enumeration, not a validation of onset times.
