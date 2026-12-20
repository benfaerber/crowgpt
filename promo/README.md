# promo/

The public-facing page for the project. A compiled static bundle — no framework,
one API call — built into `fieldserver/src/fieldserver/static/promo/` and served
by the field server at `/promo`, the same arrangement the dashboard uses. A
running fleet stays one process on one port.

The front page calls nothing. Generating lives on its own page, **Talk to
CrowGPT** (`crowgpt.html`, `src/crowgpt-chat.ts`): a chat where each quick-reply
chip posts to the field server's `/api/demo/*` routes and the clip
that comes back arrives as a voice note (`src/voice-note.ts`). The public build
names `https://field.crowgpt.org` (`__FIELD_API__` in `vite.config.ts`); the
`/promo` build and the dev server call their own origin. When the API does not
answer the chat says it is offline and offers nothing to press.
`fieldserver/src/fieldserver/api/demo.py` says how presses are bounded.

**Caw by region** appears when the field server offers `regions` alongside
the five original menu items. Selecting a place does nothing until the visitor
presses **Make a caw**. That sends one menu key with the same single-use
Turnstile check as the other buttons. No visitor location is needed. Interior
West includes Utah and is preselected. The reply shows the region and seed.
Queued regional replies skip the recorded caw that announces other results.
See [the server setup](../fieldserver/README.md) and
[the listening comparison](../experiments/0626-regional-caw-listening/).

```bash
make -C promo dev     # hot reload on :5174, needs nothing else running
make -C promo build   # into the field server's static/
make field            # builds it if missing, then serves it at :5100/promo
```

## Every number on it comes from `stats.json`

The page reads no store and takes no token, so a visitor never touches the
corpus (the generate buttons reach a shelf of synthetic clips, never a
recording). A promo page wired to the live database would silently restate itself as
the corpus changed, which is a worse promise than a number with a date attached.

So the numbers are still baked in at build time — but there is exactly one place
they are written down. `stats.json` holds every figure the page prints, and both
halves of the page read it:

- **the copy** carries `{{key}}` tokens, substituted into the HTML by a plugin in
  `vite.config.ts`. Build time, not runtime: the served HTML has real numbers in
  it, so view-source, a JS-less reader and a link preview all agree with the page.
- **the chart** imports it through `src/stats.ts`, where an AUC is a bar length
  as well as a caption.

A token with no matching figure **fails the build**. The thing that guards
against is a literal `{{labels.count}}` reaching crowgpt.org, which nothing
else here would catch.

```bash
make -C promo stats         # recount from the field server and the corpus
make -C promo stats-check   # report what is stale, write nothing, exit 1 if any
make -C promo build         # the numbers only reach the page through a build
```

### Counted, versus measured

`make stats` rewrites the figures marked `"auto"` — labels, context events and
the chip vocabulary, kept captures, species heads, the Xeno-canto tally, the
crow-tools segment count. Each is a query or a file count, in
`tools/build_stats.py`, one method per key.

Most figures are a number. `context.vocabulary` is a list: every active context
chip with its key, category, English label and how often it has been witnessed.
Its `text` is those labels joined, so `{{context.vocabulary}}` still works in
prose; `tags()` in `src/stats.ts` hands back the structure for anything that
wants to lay them out. The English comes from the `translations` table rather
than the seed constants, so an edited chip reads on the page the way it reads on
the phone.

Those event counts are worth more than most counts in this repo: context is
typed by a person watching, and nothing seeded contributes one. `context.tags_used`
is the exception to read carefully — it counts retired keys too, so it is not a
subset of `context.tags`. The vocabulary changed and old events kept their key.

The vocabulary is on the page as a hover, not a section. Three places mention
context chips and none of them showed one, which left "what a human saw" reading
like free text; `src/chip-tip.ts` turns any element with `.chips` into a term
that opens the list. It shows what the phone **offers**, not what has happened —
eight of the 23 have never come up, so those render faded and the panel says so.
Getting that distinction wrong reads `squirrel` as a sighting.

The rest are **typed by hand**, because they are a measurement somebody ran
rather than a row anything can count: the four AUCs, CrowGPT's call types, the
start date. The script never invents a value for one — it prints them with their
`source` every run, so a stale AUC is something you get told about rather than
something you notice on the live site.

A source that is missing is not a source that says zero. Run it on a machine
without the field database and those figures come back `unchecked` with their
existing values untouched.

### If you add a number to the page

Add the figure to `stats.json` first — `about` for what it means, `source` for
where it was measured — then reference it as `{{key}}`. Writing it straight into
the HTML is the failure this replaced: the old copy restated the label count in
three places, and they disagreed.

`captures.total` is in the file and deliberately **not** on the page. The corpus
is mostly seeded archive clips and test uploads, so a count over all captures is
a fact about the pipeline, not about crows — see the root `CLAUDE.md`. Only
`captures.kept` means anything about real recordings.

## What is deliberately *not* on it

**No BirdNET percentage for CrowGPT**, including the 39% / 81% pair that
`crowgpt/README.md` still carries. 0022 found those circular: BirdNET selected
CrowGPT's training corpus and then scored its output, and the model lands *above
real audio*, which is not plausible as realism. Every BirdNET-detection figure in
the project inherits that bias. The page used to explain this in its own callout;
that came out on 2026-11-06 as more than a visitor needs, and the root `README.md`
still carries the reasoning. Leaving the explanation out does not loosen the rule:
if a listening test ever runs, that is the figure to put here.

**No open call for recordings.** The page offers a closed preview by invite, and
goes no further: captures still carry full-precision GPS, so a shared dataset would
export contributors' home addresses to seven decimal places. An open ask goes in
when the upload path can honestly carry it.

## Framing

The voice follows the root `README.md`: first person, the origin story
(feeding a murder of local crows), and the actual ambition stated as an
ambition — a crow → human → crow translator, with Crow Translate and CrowGPT as
its two halves. It is not a hedged classifier demo, because that is not what the
project is.

`phases/outreach.md` sets the one rule, and it holds under that voice: *"I'm
trying to decode my crows' calls, here's my first real result"*, never *"I
decoded crow language."* So the goal is described as a goal, and **Where it
actually is** is a section rather than a footnote — overclaiming burns
credibility with the exact community the project needs data from, and they are
the readers who notice first. If you rewrite the copy, keep the pairing: every
ambition on the page has a matching line saying how far off it is.

## Who visited

```bash
make -C promo traffic          # last 7 days, humans split from bots by user agent
make -C promo traffic DAYS=3
```

`tools/traffic.py` reads `CLOUDFLARE_API_TOKEN` from
`fieldserver/instance/secrets.env` and queries Cloudflare's GraphQL analytics a
day at a time. Retention is eight days on the free plan, so pull within a week
of any promo push or the numbers are gone. The token needs Analytics Read and
Zone Read on crowgpt.org. If it carries a client-IP filter, Cloudflare refuses it
by location when the IP changes, and the fix is in the dashboard under the token's
settings.

Views and visitors count only the analytics beacon, because scanners send browser
user agents and a user-agent split calls most of them human. AI assistants are
counted when they name themselves, which scanners also fake, and referrers such as
gemini.google.com are not available to this API on the free plan: those are in the
dashboard's Web Analytics, and only when the browser sent one.

## Order

The crows before the machinery. The hero is one paragraph and three buttons, the
stat row sits directly under the photo, and the page then runs as one story: the
Poe family, the goal, what is solved and what is open, the five call types, the
CrowGPT players, the app and how to get it, then CawScout, the CawDex pipeline,
the AUC figure and where it all stands. Reordered 2026-11-06 for a curious general
reader, after an r/crows post met flat "AI, no thanks" replies: the family was
near the bottom of the page and the first thing a visitor scrolled into was a
generative model. The hero's first button still jumps straight to the players, so
nobody has to scroll to hear one. The stats stay up top on purpose.

## Pages

Four documents, each its own entry in `vite.config.ts`: the front page, the
credits roll, **Scan** (`scan.html`) and **Talk to CrowGPT** (`crowgpt.html`).
Scan was the first section to leave the front page; generating followed, while
the "Hear it" comparison players stayed behind. The rule for the next one: a section becomes a page when it
is a tool people come back to or reference material nobody reads in order
(credits, the scanner, the chat; the app's install steps and the full results table are
the likely next two). The story stays on one page.

## Accents

`accents.html` is the first page about the crows instead of the models: western
American Crows call about 1.3 semitones lower than eastern ones, and three more
places sound lower or higher than what surrounds them. They also differ in how
rough the caw is, and the Pacific Northwest coast is the roughest by a wide
margin. The measurements are experiments 0326 (the West–East gap), 0331 (seven
measures at once, and the check against an archive held out of both), 0344
(pitch alone, each place tested in the two archives separately), 0345
(roughness, the same way) and 0346 (the high-pitched Appalachian piece is not
Fish Crows). All five were audited by a separate agent, and the page's figures
follow the audits where they differ. Three of its figures are the audits' own.

The map's third layer and the section under "A model hears more than I
measure" are experiments 0349 (West or East from BirdNET's fingerprint of a
recording's calls, audited) and 0621 (whether a map drawn from that
fingerprint repeats better than the pitch map, not audited, and the page says
so). The three layers that break the model's one dial down, and "The West is
three voices, not one", are experiment 0623 and its audit of 2026-12-19,
which stood on both findings and changed what the page says about the coast
and how far the three layers borrow.

`make accents` runs `tools/build_accents.py`, which writes `src/accents.json`
(coastlines, one row per 105 km hexagon with its pitch, its roughness and the
place it belongs to, each place's pitch range and where its label sits) from
0331's cached measurements, 0344's six-piece map, 0345's roughness map and
0621's chance of West for each recording (`western.py` there) and 0623's
chance of each of six regions (`regionchances.py` there), and
remakes the one clip the page made itself: the hero caw raised by the size of
the gap, so a visitor can hear how small it is. The page's own figures are
hand-typed `accent.*` entries in `stats.json`, and the exporter exits 1 if any
of them no longer matches the experiments' result files.

The map is drawn like the chat window: a strip of sky with a wire, the dotted
ground under it, and the place names as the scan page's pills. Pointing at a
hexagon lights up its place, pressing a name keeps it lit, and the crow on the
wire flies to the pressed name (`src/perching-crow.ts`; it stays on the wire at
phone width, where the names stack under the map, and does not move at all
under reduced motion). Three pills above the map switch it between pitch,
roughness and a model's guesses. The Model pill holds four layers, chosen
between on a second row that only shows under it: West or East, California,
Interior West and Northwest coast (`GROUPS` in `src/accent-layers.ts`; the
map remembers which one was last on). A layer (`src/accent-layers.ts`) is everything that changes with
the switch: the hexagons' colours, the words for a value, the scale's labels,
the heading, and one line under the scale saying what not to take from it.
Every layer uses the same two colours, low, rough and western at one end, so
the West is one colour throughout and nothing else on the page is recoloured.
The three region layers are magnitudes and not polarities, so they run in the
West's one colour up from the neutral middle, and the scale bar follows. A layer can also doubt a place, which draws
its hexagons striped: the pitch layer doubts the Northwest coast.

Pressing a place also plays a crow recorded there (`src/accent-voices.ts`):
three caws from one Xeno-canto recording, credited under the map the way the
home page credits its clips, and listed for all six places in the table
behind the toggle. `tools/accent_examples.py` picks them and `make accents`
cuts them into `src/assets/accents/`. For each place it takes every run of
three caws in that place's Xeno-canto recordings and keeps the one whose
pitch and roughness sit nearest the place's own average. The three must be
plain calls of a grown bird, alike in length, level and pitch, and at least
20 dB above what is between them. The Northwest coast is matched on
roughness alone, since its pitch is not settled. Nothing is done to the
sound but a fade at each end and a common level.

Things the page is careful about, which an edit should keep:

- It says **accent**, and says why not dialect: nothing here shows the crows
  learn it.
- It names **places, not groups, and draws no borders**. 0344 found that
  places differ from their neighbours in both archives and that none has an
  outline that stays put when the recordists are redrawn; a map with no borders
  predicts a new place at least as well as any set of plain groups. The rest of
  the East is the level the others differ from.
- It does **not say the change is gradual, or that there are only two
  voices**. 0331's audit found that neither follows: too few recordists live
  near the West–East line to tell a sharp edge from a slope, and the test that
  counted two groups could not have seen a third.
- **The Northwest coast's pitch was taken back, in so many words.** The page
  was live saying the coast calls 1.35 semitones above the West. 0345 found
  that a second estimate of pitch gives no gap and agrees with the meter on
  half that coast's calls. The card says what the page used to say and why it
  no longer does; the map stripes the coast on the pitch layer. Do not put a
  pitch figure for the coast back without a meter that handles rough voices.
- Each place's figure is measured on **the recordists its label lights up**.
- The places were seen in the data before they were tested, and the page says
  so under "What this does not show".
- The second player is the first one pitch-shifted, and the page says so. It is
  not an eastern crow.
- Roughness on the map and its labels is **against the average recordist**;
  the cards compare places with each other. The map's note says which is
  which.
- The roughness layer is **three regions**: the East, the West and the coast.
  0345's audit found nothing inside the East that repeats from one archive to
  the other, and the line under the scale says so.
- The **far Northeast is mentioned and not claimed** on roughness: it cannot
  be told apart from that place's lower pitch. The West's roughness is given
  with how much is left once pitch is accounted for.
- The coast's roughness is **a step near the Columbia River, not a slope
  north**, and the page calls the Northwestern Crow a lead, looked at after
  the result. Nothing tests it.
- The Model layer is **a guess, not a measurement**, and the line under the
  scale says so. It is the chance of West a model gives the recordings around
  a hexagon, each state scored by a model that heard no recording made there
  and nobody who recorded there.
- The page does **not say what the model hears**. It may be pitch and
  roughness heard better than the meter hears them. It also does not say the
  model hears only the crow: sounds that are no crow give 60%, and a caw
  carries its own echo.
- The West is **two things** to the model, and the page gives California and
  the interior West their own figures instead of leaning on the 84%.
- The "steadier map" figures are for **the fingerprint's first pattern, not
  the layer drawn**. The two agree at 0.87 and the page calls them close. Do
  not caption the patterns inside a side until they have names.
- The three region layers are **chances from a six-region model, by models
  that never heard the recordist**, not the place. The audit redrew them
  with the place unheard and they kept 81 to 88% of their contrast, which is
  the figure the section gives; do not say "never heard the place" of the
  layers as drawn.
- **Each region layer borrows from its own distance**, 150 km for California
  and the Interior West and 75 km for the Northwest coast, read from
  `audit/maps.json` by `Reaches` in the builder. At the pitch map's 300 km
  the coast was painted across the Cascades onto crows that do not sound
  like it. Do not put them back on one reach for tidiness.
- **The Northwest coast is two things**, and the page never prints one
  figure for all of it: strong from the Columbia north, and Oregon's coast
  taken for California as readily as for the coast. The line under that
  layer's scale says so.
- **The Interior West layer is faint** and the three layers share one scale.
  Do not give it a scale of its own.
- There are **no layers for the Midwest, the South or the Northeast**. 0623
  found them nearly one voice by distance; their maps are three shades of one
  East. Do not add them to fill the row.
- "Not a mixture of California and the East" is **a statement about region
  averages in the fingerprint**, not about any crow. Do not turn it into a
  count of dialects: six regions drawn by hand can show five dials at most.
- The Fish Crow figure is the audited one, about half a semitone. The page
  does **not say Fish Crows measure lower**: the meter reads a third of them
  high.
- Nobody has **listened** for the roughness yet, and the page says so. A
  rougher voice and a rough call used more often measure the same.
- The six clips are **one bird each, and say so**. The line under the map
  gives the clip's own pitch beside its place's average, and the note says
  not to expect to hear the map in six clips: two neighbours differ more
  than two places do. Do not swap a clip for one that "sounds more like it".
  The picker's rule is the only thing that keeps them from being chosen to
  fit the story.
- The clips are **Xeno-canto only**, under the licence the home page's clips
  carry. `accent_examples.py` refuses any other source.

The map and its data load from `src/accents-page.ts`, a script only this page
includes, so the other pages do not carry the coastlines.

## Findings

`findings.html` is everything the recordings have shown about crows and other
corvids on one page: 23 findings, sorted by how hard each has been checked,
each with small GitHub links to the experiment folders behind it. **Holds up**
is the accents and the slowing of caws within a run (found by one call finder
in 0141, 0145, 0148, 0162 and 0172, checked on known captive and manually timed
wild crows in 0257 and 0260, and found again by a second call finder in 0347).
**Leads** were measured once with controls, twice with a catch, or on published
corvid studies. **Hints** rest on a handful of recordings or pairs. Under them
is what was looked for and not found, which the page owes its readers as much
as the rest.

The tier is the claim. Moving a finding up a tier needs the second look to
have happened: a separate pass told to break it, the way the accents had.
The slowing has a second call finder and known-bird checks behind it and no
adversarial audit pass yet, and the page says so in "What the slowing does not
show". Take that sentence out when the pass has been done, not before.

Every number is a `finding.*` entry in `stats.json`, typed by hand, with the
result file it came from in its `source`. `make findings` runs
`tools/check_findings.py`, which reads each one back out of that file and
exits 1 if a value has drifted or its printed text no longer matches its
value. Several leads come from experiments 0132 to 0278, a block that is
on this machine and was never committed, so on another machine those figures
come back `unchecked` and nothing fails (and their GitHub links wait on those
folders being committed and pushed). The two alarm figures are from a
README table (0003) and cannot be checked at all.

Three things to know before changing it:

- The rows of the board are **in the HTML**, numbers and all.
  `src/finding-board.ts` only adds the pills that light up one kind of
  finding and the crow that flies to the pressed pill. The window is the
  Accents map's, classes and all (`accent-window`, `accent-sky`,
  `accent-crow`), so a change to those is a change to both pages.
- The figure of a run (`src/run-figure.ts`) draws three runs to one clock from
  `stats.json`: the two call finders' averages, and the Salt Lake City clip
  the site already plays, whose caw times `check_findings.py` measures itself.
  That clip is there to be listened to and the note under it says one
  recording is not evidence. The two averages disagree about how big the
  slowing is, which is why both are drawn.
- Nothing names a corpus source besides Xeno-canto, and results about
  non-corvid animals stay off the page for now. Any finding drawn from another
  study's published corvid records says so plainly in its card.

On the front page **Findings** took the Accents link's place in the hero's
navigation, because that row has no room for one more; Accents is linked from
the teaser under "Where it is today" and from Findings. The other pages carry
both.

## Scan

`scan.html` takes a visitor's photo, recording or video and shows what the
hosted server found: a species for a photo, a call timeline for sound (the
app's and the dashboard's picture, in the same five colours). It posts to the
tokenless `/api/demo/scan` on the field server; `fieldserver/api/scan.py` has
the bounds. The file is shown and played from the visitor's own device, and
the server deletes its copy when the scan finishes, unless the visitor ticked
"Let CrowGPT keep this file" (unticked by default, reset after every file),
in which case it is kept as a contribution: `scan_contributions` and
`instance/scan-contributions/` on the server, never a capture.

Location comes from `worker/geo.js`, the site's one script: `/geo` returns
Cloudflare's city-level estimate of where the visitor is (`request.cf`), with
no outside lookup and nothing stored. The page shows the place beside a
ticked box and sends the coordinates with the upload; a photo's own GPS tags
win over them on the server. The script runs only for paths that are not
files, so every page and asset is still served directly. The copy a field
server serves has no `/geo`; `scan.html?near=40.76,-111.89` stands in there.

The page asks the server which kinds it can read right now and offers only
those, so a server with no photo worker still scans sound. It needs a
Turnstile key from the server, as the generate buttons do; the copy a field
server serves at `/promo` runs without one when that server requires none,
which is how it is tried locally. `tests/scan.spec.ts` covers it against a
mocked API.

## Colours

Two series, blue and orange, from the data-viz reference palette — validated
against both the light and dark chart surfaces (lightness band, chroma floor,
CVD separation, normal-vision floor, contrast). Dark is the default theme and
light is a selected set of steps rather than an inversion. Dark pair
`#3987e5` / `#d95926` on `#16181d`, light pair `#2a78d6` / `#eb6834` on
`#fbfaf8`; re-check contrast and colour-vision separation before changing
either.
