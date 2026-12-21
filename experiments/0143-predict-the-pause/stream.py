"""Past-only pulse proposals on the 0138 10 ms RMS trace."""

import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.ndimage import maximum_filter1d, minimum_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0141-caw-timing"))
from recover import DATA, OLD, Run
from recover import OUT as EXTRA

OUT = DATA / "experiments" / HERE.name
BASE = ["ordinal", "previous", "earlier", "level", "snr", "change", "drift", "rise"]
ALL = BASE + ["latest", "slowdown", "relative", "brake"]
LABELS = ["pause", "long", "adaptive", "loose"]


def candidates(env, threshold=12):
    # env[t] uses raw frames through t + 52 ms (5-frame centered smoothing).
    # Latest sample consumed for candidate i is env[i+9], through i+142 ms.
    e = np.asarray(env, dtype=float)
    if len(e) < 165:
        return np.empty(0, int), np.empty(0), np.empty(0)
    # All filters below are trailing, indexed by the last frame.
    low = minimum_filter1d(e, 9, origin=4)
    bottom = minimum_filter1d(e, 151, origin=75)
    past_peak = maximum_filter1d(e, 9, origin=4)
    i = np.arange(151, len(e) - 9)
    floor = np.maximum(bottom[i - 1], -85)
    strong = (low[i + 9] > floor + threshold) & (
        low[i + 9] > low[i - 1] + threshold * 0.65
    )
    strong &= (e[i] >= low[i - 1] + threshold * 0.42) & (low[i + 9] > -60)
    ix = []
    for j in i[strong]:
        if not ix or j - ix[-1] >= 26:
            ix.append(j)
    a = np.array(ix, dtype=int)
    return a, past_peak[a + 9], np.maximum(bottom[a - 1], -85)


def proposals(env):
    t, level, floor = candidates(env)
    start = 0
    for i in range(1, len(t)):
        if not 30 <= t[i] - t[i - 1] <= 110:
            start = i
        if i - start < 2 or np.ptp(level[i - 2 : i + 1]) > 10:
            continue
        u, v = np.diff(t[i - 2 : i + 1])
        delta = v - u
        x = [
            min(10, i - start + 1),
            u,
            np.median(np.diff(t[start:i])),
            level[i],
            level[i] - floor[i],
            level[i] - level[i - 1],
            level[i] - level[i - 2],
            env[t[i] + 9] - env[t[i]],
            v,
            delta,
            delta / u,
            max(0, delta),
        ]
        yield i, t, x


def extract(r):
    e = r["env"]
    loose = candidates(e, 9)[0]
    out = []
    for i, t, x in proposals(e):
        a = t[i]
        # 2.10 seconds of remaining audio, even for the longest adaptive window.
        if a + 210 >= len(e):
            continue
        gap = t[i + 1] - a if i + 1 < len(t) else np.inf
        more = loose[loose >= a + 26]
        y = [gap > 130, gap > 175, gap > 1.8 * x[8], not len(more) or more[0] - a > 130]
        out.append((r["who"], r["id"], int(a), x, y))
    return out


def verify_prefix(env):
    # Recompute with all later envelope values removed. No proposal, ordinal
    # or feature at the evaluation time is allowed to change.
    for i, t, x in list(proposals(env))[:2]:
        p = list(proposals(env[: t[i] + 10]))
        assert p and p[-1][1][p[-1][0]] == t[i] and np.allclose(p[-1][2], x)
        return 1
    return 0


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    files = sorted(OLD.glob("*.pkl")) + sorted(EXTRA.glob("*.pkl"))
    groups = defaultdict(list)
    checked = 0
    with Run("0143 streaming pause prediction", ["propose"]).stage("propose") as stage:
        for i, f in enumerate(files, 1):
            with f.open("rb") as stream:
                r = pickle.load(stream)
            sp = r["species"]
            if r.get("media") == "video":
                group = "video"
            elif not r["half"]:
                group = "train" if sp == "american-crow" and "media" not in r else None
            elif sp == "american-crow":
                group = "recovered" if "media" in r else "test"
            elif sp in ["common-raven", "hooded-crow", "carrion-crow"]:
                group = sp
            else:
                group = None
            if group:
                groups[group].extend(extract(r))
                if i % 10 == 0:
                    checked += verify_prefix(r["env"])
            if i % 400 == 0 or i == len(files):
                stage.update(i, len(files))
    print(checked, {k: len(v) for k, v in groups.items()})
    with (OUT / "candidates.pkl").open("wb") as f:
        pickle.dump((checked, dict(groups)), f)


if __name__ == "__main__":
    main()
