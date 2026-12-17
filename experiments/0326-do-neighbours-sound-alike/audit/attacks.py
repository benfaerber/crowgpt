"""Ways the near-minus-far number could be wrong, one at a time, in both halves."""

import json
import warnings

import numpy as np
from attacks_common import area, rivals
from rebuild import FOLDER, MEASURES, NearFar, Recordings, Sample, cached

warnings.filterwarnings("ignore", category=RuntimeWarning)
HALVES = ("held-out", "development", "both")
OUT = {}


def note(name, half, value):
    OUT.setdefault(name, {})[half] = value
    print(f"{name:46s} {half:12s} {value}", flush=True)


def score(sample, z=None, **options):
    c = NearFar(sample, **options)
    per = c.each(sample.z if z is None else z)
    return c, per


def brief(c, per):
    return {"people": len(c.anchors), "pairs": c.person_pairs, "estimate": c.interval(per)}


def without_means(z, names):
    z = z.copy()
    for n in np.unique(names):
        z[names == n] -= z[names == n].mean(0)
    return z


plain = Recordings()
heard = rivals()
sound = cached("embedded")
clean = {r["id"] for r in plain.rows if not heard.get(r["id"])}
sure = {i for i, e in sound.items() if e["crow"] >= 0.5}
strict = Recordings(strict=True)
print("extra joins under the strict rule", strict.lookalikes, "people", len({r["person"] for r in plain.rows}),
      len({r["person"] for r in strict.rows}))
no_contrast = [k for k, m in enumerate(MEASURES) if m != "harmonic_contrast"]

SEEDS = range(12)


class Tally:
    """Every check over many seeds: which six places a person keeps, and the regression folds."""

    def __init__(self):
        self.found = {}

    def add(self, name, c, per):
        self.found.setdefault(name, []).append((len(c.anchors), c.person_pairs, *c.interval(per, draws=1000)))

    def report(self, half):
        for name, rows in self.found.items():
            rows = np.array(rows, float)
            people, pairs, middle, low, high = rows.mean(0)
            note(name, half, {"people": round(people), "pairs": round(pairs), "estimate": round(middle, 4), "low": round(low, 4),
                              "high": round(high, 4), "sd_over_seeds": round(rows[:, 2].std(), 4)})


def near_weighted(z, s, share, rng):
    """Give every 0.1 degree cell its own made-up accent worth this share of the variance."""
    cell = np.unique(np.column_stack([np.round(s.nlat * 10), np.round(s.nlng * 10)]), axis=0, return_inverse=True)[1].ravel()
    return np.sqrt(1 - share) * z + np.sqrt(share) * rng.normal(size=(cell.max() + 1, z.shape[1]))[cell]


for half in HALVES:
    tally = Tally()
    for seed in SEEDS:
        s = Sample(half, recordings=plain, twins=False, seed=seed)
        names = np.array([area(a, b) for a, b in zip(s.nlat, s.nlng)])
        c, per = score(s)
        if half == "both" and seed == 0:
            pooled, pooled_per = c, per.mean(1)
        tally.add("as planned", c, per.mean(1))
        tally.add("without harmonic contrast", c, per[:, no_contrast].mean(1))
        tally.add("region averages removed", c, c.each(without_means(s.z, names)).mean(1))
        coast = names == "Pacific Northwest"
        for name, keep in {"no Pacific Northwest": ~coast, "east only": np.isin(names, ("Midwest", "Northeast", "South")),
                           "California and interior": np.isin(names, ("California", "Interior West"))}.items():
            d, q = score(s, keep=keep)
            tally.add(name, d, q.mean(1))
        d, q = score(s, far=(25, 200))
        tally.add("under 5 km minus 25-200 km", d, q.mean(1))
        for share in (0.03, 0.05):
            planted = d.each(near_weighted(s.z, s, share, np.random.default_rng(seed)))
            tally.add(f"under 5 km minus 25-200 km, {share:.0%} local accent planted", d, planted.mean(1))
        d, q = score(s, pair_ok=lambda a, b: s.narchive[a] == s.narchive[b])
        tally.add("pairs inside one archive", d, q.mean(1))
        for name, options in {"strict people": {"recordings": strict}, "no other corvid detected": {"recordings": plain, "only": clean},
                              "no other corvid and call itself named crow": {"recordings": plain, "only": clean & sure}}.items():
            t = Sample(half, twins=False, seed=seed, **options)
            c, per = score(t)
            tally.add(name, c, per.mean(1))
    tally.report(half)

rng = np.random.default_rng(8)
cells, code = np.unique(pooled.block, return_inverse=True)
gaps = []
for _ in range(20000):
    first = (rng.random(len(cells)) < 0.35)[code]
    if 250 < first.sum() < 600:
        gaps.append(pooled_per[~first].mean() - pooled_per[first].mean())
gaps = np.array(gaps)
note("random map splits with a gap this large", "both", {"splits": len(gaps), "sd": round(float(gaps.std()), 4),
     "share_at_least_0.077_either_way": round(float((np.abs(gaps) >= 0.077).mean()), 4)})
(FOLDER / "audit" / "attacks.json").write_text(json.dumps(OUT, indent=1) + "\n")
