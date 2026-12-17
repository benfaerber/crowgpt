"""Narrowband pictures of random calls, with both pitch readings as harmonic ladders."""

import pickle
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from attacks_common import area
from rebuild import CACHE, Recordings, cached

out, seed, low, high = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
rng = np.random.default_rng(seed)
done, cut = cached("measured"), cached("parts")
mine = pickle.loads((CACHE / "audit-pitch.pkl").read_bytes())
rows = [r for r in Recordings().rows if r["id"] in done]
figure, axes = plt.subplots(4, 6, figsize=(22, 15))
for line, sides in enumerate((("California", "Interior West"),) * 2 + (("Midwest", "Northeast", "South"),) * 2):
    pool = [r for r in rows if area(r["lat"], r["lng"]) in sides and low <= np.nanmedian(done[r["id"]]["measures"][:, 5]) < high]
    for axis, k in zip(axes[line], rng.choice(len(pool), 6, replace=False)):
        r = pool[k]
        y, sr = sf.read(CACHE / "clips" / f"{r['id']}.calls.flac")
        at = cut[r["id"]]["peaks"][0] * 160
        a = max(0, at - 4800)
        piece = y[a:a + 10400]
        axis.specgram(piece, NFFT=640, Fs=sr, noverlap=560, pad_to=2048, cmap="magma", vmin=-140 + 20, vmax=-45)
        axis.set_ylim(0, 4500)
        comb = 440 * 2 ** (np.nanmedian(done[r["id"]]["measures"][:, 2]) / 12)
        own = np.nanmedian(mine[r["id"]][:, 0])
        for n in range(1, 12):
            axis.plot([0.0, 0.05], [n * comb] * 2, color="cyan", lw=1.5)
            axis.plot([0.58, 0.63], [n * own] * 2, color="lime", lw=1.5)
        axis.set_title(f"{'WEST' if line < 2 else 'EAST'} {r['id']} comb {comb:.0f} own {own:.0f} hc {np.nanmedian(done[r['id']]['measures'][:, 5]):.1f}", fontsize=9)
plt.tight_layout()
plt.savefig(out, dpi=60)
