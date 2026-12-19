# 0622 · Is there enough for Germany or the UK?

**Not for a map inside either country. Enough to ask one thing: do German
and British Carrion Crows sound different.** Each country has about as many
recordists as Florida has on the American map. Neither has enough Hooded
Crows to say anything.

[Results](results.json)

Ben asked, after the model layer went on the Accents page, whether the same
could be done for Germany or the UK. This is a count of what the corpus
holds. No audio was opened and nothing was tested, so there was no plan to
write first.

## What the corpus holds

Catalogued recordings that say where they were made, inside each country's
real border. A square is 100 km across.

| Carrion Crow | Recordings | With audio on disk | Recordists | Squares with 3+ recordists | Squares with 8+ |
|---|---:|---:|---:|---:|---:|
| Germany | 899 | 597 | 181 | 28 | 12 |
| United Kingdom | 1,018 | 528 | 219 | 22 | 13 |
| France | 671 | 511 | 187 | 38 | 5 |
| All of Europe | 3,567 | 2,421 | 848 | 130 | 45 |
| *American Crow, as catalogued* | *22,208* | *22,208* | *6,381* | *515* | *287* |

The American map kept 8,759 of those recordings and 3,061 of those
recordists (39% and 48%), after dropping uncertain places, recordings with
no clean call and the rest of 0326's filters. Europe has had none of that
done.

| Hooded Crow | Recordings | Recordists | Share held by the busiest recordist |
|---|---:|---:|---:|
| Germany | 5,928 | 47 | 99% |
| United Kingdom | 36 | 11 | 31% |
| Ireland | 123 | 15 | 69% |
| All of Europe | 8,261 | 478 | 71% |

Germany's Hooded Crows are one person's 5,857 recordings. That is one
place in depth, and not a map.

The other corvids, for the record: Common Raven is the best covered in
Germany (243 recordists, 20 squares with eight or more), Eurasian Jackdaw in
the UK (244 recordists, 13 squares). Rook is thinner than either.

## What that is enough for

**A map inside a country: no.** The split-half test in 0621 wants four
voices in each half of a hexagon, so eight. Germany has 12 such squares and
the UK 13, before any filter. The American map had 287 as catalogued, and
128 hexagons after filtering.

**One country against another: about.** Florida stands on 229 recordists on
the American map, and its 0.65 semitones below the rest of the East was
found in both archives. Germany and the UK have 172 and 207 recordists with
audio. If Carrion Crow recordists differ from each other as much as
American ones do (a spread of 1.8 semitones), the smallest gap in pitch the
two countries could show four times in five is 0.5 semitones with every
recordist kept, and 0.7 if they are kept at the American rate, which would
leave 83 and 99. West against East in America is 1.3.

**Europe as one map: coarsely.** 848 recordists and 45 squares with eight or
more is a seventh of the American catalogue. That is enough for a handful of
large places (Iberia, France, Britain, Germany), and not for hexagons.

**Carrion against Hooded across the line where they meet: no.** That line
runs through Germany and through Scotland, and the corpus has 47 and 11
Hooded Crow recordists there.

## What would change it

- **One archive has no European crows in the corpus at all.** It supplied
  13,256 of the 22,208 American Crow recordings. Nothing else would add as
  many new recordists. Fetching is Ben's call.
- 1,146 catalogued European Carrion Crow recordings have no audio on disk,
  nearly all from Xeno-canto: 302 in Germany and 490 in the UK. They would
  add recordings and few people. 172 of Germany's 181 recordists and 207 of
  the UK's 219 already have audio.

## Read these with care

- Recordists are counted per archive. 0326 joins the same person across
  archives, so these counts are a little high.
- The call finder and the pitch meter were tuned on American Crows. The
  meter misreads low, rough voices (0345), and a Carrion Crow is rougher
  than an American one. A European test should lead with BirdNET's
  fingerprint, which needs no meter, and BirdNET knows the species.
- In America, recordings 5 km apart were no more alike than recordings 25 to
  200 km apart, and what repeats does so over hundreds of kilometres.
  Germany is 850 km long. A country may simply be too small to hold two
  accents.
- The UK's busiest recordist holds 45% of its recordings. They count once.

## What changed

- **No map of Germany or the UK from this corpus.** Decided not to build
  one.
- **The first European experiment, if Ben wants one, is Germany against the
  UK** on Carrion Crows, by fingerprint, with France as a third. It needs
  0326's extraction run on about 1,600 recordings (CPU) and no new data.
- **A real European map needs the missing archive fetched first**, which is
  in `FUTURE.txt` as a question for Ben.

## Running it

`run.py` with `crowgpt/.venv`, a few seconds. It reads the catalogue, the
country outlines and two figures from the American work.
