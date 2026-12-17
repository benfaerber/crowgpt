"""Is the West-East pitch gap in the crows, or in the tracker, the species, the conditions?"""

import json
import pickle
import warnings
from collections import defaultdict

import numpy as np
from attacks_common import area, rivals
from rebuild import CACHE, FOLDER, Recordings, Sample, block, cached

warnings.filterwarnings("ignore", category=RuntimeWarning)
EAST, WEST = ("Midwest", "Northeast", "South"), ("California", "Interior West")
OUT = {}


class Gap:
    """West minus East over person means, interval from resampling 6 by 7.5 degree blocks."""

    def __init__(self, s):
        self.s = s
        self.area = np.array([area(a, b) for a, b in zip(s.lat, s.lng)])
        self.cell = np.array([f"{int(b.split(':')[0]) // 3}:{int(b.split(':')[1]) // 3}" for b in (block(x, y) for x, y in zip(s.lat, s.lng))])

    def people(self, y, side, keep):
        use = keep & np.isin(self.area, side) & np.isfinite(y)
        names, code = np.unique(self.s.person[use], return_inverse=True)
        first = np.unique(code, return_index=True)[1]
        return np.bincount(code, y[use]) / np.bincount(code), self.cell[use][first]

    def __call__(self, y, keep=None, west=WEST, draws=2000):
        keep = np.ones(len(y), bool) if keep is None else keep
        rng, means, boots = np.random.default_rng(4), [], []
        for side in (west, EAST):
            v, c = self.people(y, side, keep)
            _, code = np.unique(c, return_inverse=True)
            total, size = np.bincount(code, v), np.bincount(code)
            pick = rng.integers(0, len(total), (draws, len(total)))
            boots.append(total[pick].sum(1) / size[pick].sum(1))
            means.append((v.mean(), len(v)))
        low, high = np.percentile(boots[0] - boots[1], [2.5, 97.5])
        return {"gap": round(means[0][0] - means[1][0], 2), "low": round(low, 2), "high": round(high, 2),
                "people": [means[0][1], means[1][1]]}


def note(name, value):
    OUT[name] = value
    print(f"{name:52s} {value}", flush=True)


s = Sample("both", recordings=Recordings(), twins=True)
g = Gap(s)
ids = [r["id"] for r in s.rows]
mine = pickle.loads((CACHE / "audit-pitch.pkl").read_bytes())
first, partials = (np.array([np.nanmedian(12 * np.log2(mine[i][:, k] / 440)) for i in ids]) for k in (0, 1))
comb = s.raw[:, 2]
contrast = s.raw[:, 5]
for name, other in {"first partial": first, "gap between upper partials": partials}.items():
    both = np.isfinite(comb) & np.isfinite(other)
    near = np.abs(comb - other)[both] < 1.5
    note(f"{name}: recordings read, share within 1.5 semitones", [int(both.sum()), round(float(near.mean()), 3)])
    note(f"{name}: west minus east", g(other))
    v = np.full(len(comb), np.nan)
    v[np.flatnonzero(both)[near]] = other[both][near]
    note(f"{name}: where it agrees with the comb", g(v))
note("comb tracker, semitones", g(comb))
for k, part in enumerate(np.array_split(np.argsort(contrast), 3)):
    keep = np.zeros(len(ids), bool)
    keep[part] = True
    note(f"harmonic contrast third {k + 1}", g(comb, keep))

heard = rivals()
alone = np.array([not heard.get(i) for i in ids])
sound = cached("embedded")
crow = np.array([sound[i]["crow"] if i in sound else 0 for i in ids])
note("no other corvid in file", g(comb, alone))
note("call itself named American Crow", g(comb, alone & (crow >= 0.5)))
note("call itself named American Crow at 0.95", g(comb, alone & (crow >= 0.95)))
for a in "AB":
    note(f"archive {a}", g(comb, s.archive == a))
for f in ("mp3", "m4a", "wav"):
    note(f"format {f}", g(comb, s.format == f))
for q, name in enumerate(("Dec-Feb", "Mar-May", "Jun-Aug", "Sep-Nov")):
    note(name, g(comb, s.quarter == q))
snr = np.array([i["snr"] for i in s.items])
edges = np.quantile(snr, [0, 1 / 3, 2 / 3, 1])
for k in range(3):
    note(f"call level third {k + 1} ({edges[k]:.0f}-{edges[k + 1]:.0f} dB)", g(comb, (snr >= edges[k]) & (snr <= edges[k + 1])))
events = np.array([s.cut[i]["events"] / max(5, s.cut[i]["seconds"]) if s.cut[i].get("seconds") else np.nan for i in ids])
half = np.nanmedian(events)
note("few sounds a second", g(comb, events <= half))
note("many sounds a second", g(comb, events > half))
noise = np.array([np.percentile(s.cut[i]["trace"], 20) for i in ids])
for k, part in enumerate(np.array_split(np.argsort(noise), 3)):
    keep = np.zeros(len(ids), bool); keep[part] = True
    note(f"background third {k + 1}", g(comb, keep))
year = np.array([r["day"].year for r in s.rows])
for a, b in ((1950, 2017), (2018, 2021), (2022, 2030)):
    note(f"years {a}-{b}", g(comb, (year >= a) & (year <= b)))
short = np.array([np.nanmedian(i["measures"][:, 0]) for i in s.items])
note("calls 160-400 ms only", g(comb, (short >= 4) & (short <= np.log2(40))))

for k in range(3):
    note(f"placebo: strangers' calls in the same backgrounds {k + 1}", g(s._twin(k)[:, 2]))
rng = np.random.default_rng(0)
swap = {p: q for p, q in zip(np.unique(s.person), rng.permutation(np.unique(s.person)))}
means = {p: np.nanmean(comb[s.person == p]) for p in np.unique(s.person)}
note("placebo: people dealt at random", g(np.array([means[swap[p]] for p in s.person])))

print("\npitch distribution, share of people in bands, and mode")
table = {}
for name in (*WEST, *EAST, "Pacific Northwest"):
    v, _ = g.people(comb, (name,), np.ones(len(ids), bool))
    hz = 440 * 2 ** (v / 12)
    table[name] = {"people": len(v), "mean_hz": round(440 * 2 ** (v.mean() / 12)), "median_hz": round(float(np.median(hz))),
                   "quartiles_hz": [round(float(q)) for q in np.percentile(hz, [10, 25, 75, 90])],
                   "below_450": round(float((hz < 450).mean()), 3), "above_800": round(float((hz > 800).mean()), 3)}
    print(name, table[name])
OUT["distribution"] = table
(FOLDER / "audit" / "gap.json").write_text(json.dumps(OUT, indent=1) + "\n")
