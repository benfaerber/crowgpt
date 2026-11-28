# 0124 — Where is the Salt Lake communal roost?

**2026-11-27** · eBird API v2, no audio, no model · **answer: not found, but narrowed. Nobody on eBird stood at a roost in the last 45 days. The big counts are all on the Davis County shore of the Great Salt Lake, 17–37 km north of downtown, and one observer watched about 1,000 crows leave a roost south of Layton. Inside Salt Lake City there is no evening signal at all, because almost nobody submits a downtown checklist at dusk — that is an absence of observers, not of crows.**

## The question

Ben tried following crows to the winter roost from downtown Salt Lake City and lost them: they are faster than a person on the ground. Has someone else already been standing where they end up?

## Method

`run.py` reads the eBird checklist feed for Salt Lake (`US-UT-035`) and Davis (`US-UT-011`) counties for the 45 days to 2026-11-27, keeps every checklist that started within 180 minutes before sunset or by 30 minutes after sunrise, fetches each one, and takes its American Crow count. Each sighting is stamped by what part of the day the checklist overlapped:

- **dusk** — still running 20 minutes before sunset or later
- **pre-roost** — ended 20 to 120 minutes before sunset
- **dawn** — started by 30 minutes after sunrise
- **day** — anything else that passed the start-time filter

Sightings are pooled into 0.01° cells (about 1 km). A group's shared checklist arrives once per observer and is counted once. Places eBird does not flag as hotspots are saved in `results.json` as coordinates only, since some are people's homes. Sunrise and sunset come from NOAA's short solar formulas (17:03 on the run date, which matches the almanac).

## Results

1,655 checklists read, 160 distinct sightings with American Crow: 73 dawn, 43 pre-roost, 29 dusk, 15 day. No feed hit eBird's 200-checklist cap and no fetch failed.

**18 flocks of 50 or more, and 15 of them are in Davis County.**

| Date | Time | Phase | Count | Place | From downtown |
|---|---|---|---:|---|---:|
| 10-28 | 07:50–10:40 | dawn | 1,000 | GSL Shorelands Preserve, Section C (Layton) | 37 km |
| 11-13 | 07:17–09:26 | dawn | 500 | Buffalo Ranch Pond (Farmington) | 25 km |
| 11-18 | 16:02–16:58 | dusk | 200 | Antelope Island Causeway | 45 km |
| 11-03 | about 2 h from 15:06 | day | 200 | Antelope Island Causeway | 45 km |
| 10-22 | 07:58–10:00 | dawn | 150 | Antelope Island | 34 km |
| 11-14 | 14:28–15:21 | pre-roost | 141 | Antelope Island Causeway | 45 km |
| 11-07 | 07:11–08:38 | dawn | 140 | Lee Kay Ponds (west Salt Lake City) | 13 km |
| 11-19 | 07:33–09:53 | dawn | 100 | Antelope Island Causeway | 45 km |
| 11-19 | 07:31–09:22 | dawn | 74 | Bountiful Pond | 17 km |
| 11-13 | 15:13–16:06 | pre-roost | 50 | Bountiful Pond | 17 km |

The other eight are 50–90 birds: three more at the Causeway, one at the Antelope Island visitor centre, two from a personal location in Kaysville, and one each on the Jordan River at 1000–1700 North (5 km) and at 12600 South (28 km).

**The one direct statement about a roost.** The Layton checklist's remark is "huge flocks flying north from roost". The roost those birds left is therefore south of 41.06° N. The same week a Kaysville observer (41.03° N) logged 50 "flying westward" and 15 "flying over northward" in the first hour of the morning. Together with 500 at Buffalo Ranch Pond at dawn, that puts a Davis County roost somewhere around Farmington Bay and Farmington–Centerville, roughly 40.90–41.00° N. That is a region, not a location.

**Salt Lake City at dusk: nothing.** The largest dusk count in Salt Lake County is 25 (Crestwood Park, 17 km south). Within 6 km of downtown, the dusk and pre-roost checklists found 1 to 6 crows. The two city flocks were both in the morning: 140 at Lee Kay Ponds, which sits beside the landfill and reads as a feeding site, and 50 on the Jordan River at 1000–1700 North.

## What this does not show

- No checklist was at a roost after dark. Every big count is birds arriving, leaving or feeding.
- eBird effort follows birders, and birders go to the lake shore, not to downtown blocks at 17:00. A city roost of thousands would be invisible in this data.
- The 1,000 is one observer's estimate on one morning.
- Whether the crows Ben follows downtown join the Davis birds is untested. Farmington Bay is 22 km from downtown, inside the range crows are reported to commute; Layton and the Causeway are probably not.

## What it changed

Where to stand, not where the roost is. Two checks, in this order:

1. **The bearing of the downtown evening stream.** North-northwest along the I-15 and Legacy corridor means the Davis shore; anything else means a valley roost eBird cannot see.
2. **If it is north:** an evening at Bountiful Pond or the Legacy Parkway trail from 15:30, to see whether the stream passes overhead and keeps going toward Farmington Bay.

No threshold, purchase or code path changed. The cache is under `data/experiments/0124-roost/`, so a rerun in January costs only the new days; eBird allows 500 requests an hour, which made the first run about three hours.
