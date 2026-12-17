"""Begging by region from the stored detections, apart from the experiment's own scores."""

import json
import sqlite3
import sys
from collections import Counter, defaultdict

import numpy as np
from attacks_common import area
from rebuild import CACHE, DATA, FOLDER, Recordings, block, cached

rows = Recordings().rows
db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
typed = defaultdict(Counter)
for rid, kind in db.execute("""select recording_id, d.call_type from detections d join recordings r on r.id=d.recording_id
        where r.slug='american-crow' and d.species='American Crow' and confidence>=0.5"""):
    typed[rid][kind] += 1


def coast_minus_east(shares, draws=4000):
    """Interval from resampling 6 by 7.5 degree blocks, each person counted once."""
    rng, ends = np.random.default_rng(6), []
    for sides in (("Pacific Northwest",), ("Midwest", "Northeast", "South")):
        cells = defaultdict(list)
        for name in sides:
            for cell, value in shares[name]:
                cells[cell].append(value)
        total, size = (np.array([f(v) for v in cells.values()]) for f in (sum, len))
        pick = rng.integers(0, len(total), (draws, len(total)))
        ends.append((total.sum() / size.sum(), total[pick].sum(1) / size[pick].sum(1)))
    low, high = np.percentile(ends[0][1] - ends[1][1], [2.5, 97.5])
    return [round(float(v), 3) for v in (ends[0][0] - ends[1][0], low, high)]


out = {}
for season, months in {"Nov-Feb": (11, 12, 1, 2), "Mar-Oct": range(3, 11)}.items():
    out[season], shares = {}, {}
    for name in ("Pacific Northwest", "California", "Interior West", "Midwest", "Northeast", "South"):
        use = [r for r in rows if r["day"].month in months and area(r["lat"], r["lng"]) == name and typed[r["id"]]]
        head, home = defaultdict(list), {}
        for r in use:
            head[r["person"]].append(typed[r["id"]]["begging"] / sum(typed[r["id"]].values()))
            row, column = map(int, block(r["lat"], r["lng"]).split(":"))
            home.setdefault(r["person"], (row // 3, column // 3))
        shares[name] = [(home[p], np.mean(v)) for p, v in head.items()]
        out[season][name] = {"people": len(head), "recordings": len(use), "head_says_begging": round(float(np.mean([v for _, v in shares[name]])), 3)}
        print(season, name, out[season][name])
    out[season]["coast_minus_east"] = coast_minus_east(shares)
    print(season, "coast minus east", out[season]["coast_minus_east"])
(FOLDER / "audit" / "begging.json").write_text(json.dumps(out, indent=1) + "\n")

if len(sys.argv) > 1:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import soundfile as sf
    cut, done = cached("parts"), cached("measured")
    pool = [r for r in rows if r["day"].month in (11, 12, 1, 2) and area(r["lat"], r["lng"]) == "Pacific Northwest"
            and r["id"] in done and typed[r["id"]]["begging"] > 0.5 * sum(typed[r["id"]].values())]
    print("winter coast recordings typed mostly begging", len(pool), "people", len({r["person"] for r in pool}))
    rng = np.random.default_rng(3)
    figure, axes = plt.subplots(2, 4, figsize=(22, 8))
    for axis, k in zip(axes.ravel(), rng.permutation(len(pool))):
        r = pool[k]
        y, sr = sf.read(CACHE / "clips" / f"{r['id']}.calls.flac")
        a = max(0, cut[r["id"]]["peaks"][0] * 160 - 8000)
        axis.specgram(y[a:a + 3 * sr] + 1e-9, NFFT=512, Fs=sr, noverlap=384, cmap="magma", vmin=-120, vmax=-45)
        axis.set_ylim(0, 5000)
        axis.set_title(f"{r['id']} {r['day'].month}", fontsize=9)
    plt.tight_layout()
    plt.savefig(sys.argv[1], dpi=60)
