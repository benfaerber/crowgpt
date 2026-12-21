"""Could one unaltered signal sound like it stopped, simply from overlap?"""

import pickle
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0197-interrupted-runs"))
from catalog import OUT as DIR
from catalog import F
from spatial import separate, stereo
from turns import save, sequences

OUT = DIR.parent / HERE.name


def trials():
    src = {r["id"]: r for r in F.solo()}
    solos = pickle.loads((F.OUT / "features.pkl").read_bytes())
    rng = np.random.default_rng(198)
    cases = []
    for r in solos:
        t = [a for a, b in r["spans"]]
        if len(t) < 2 or any(x < 30 or x > 110 for x in np.diff(t)):
            continue
        y = stereo(src[r["id"]])
        if y.shape[1] != 2:
            continue
        cases.append((r, y))
    pairs = []
    for i, (r, y) in enumerate(cases):
        choices = [
            j
            for j, (s, _) in enumerate(cases)
            if r["bird"] != s["bird"] and r["date"] != s["date"]
        ]
        for k in range(2, len(r["spans"]) + 1):
            a = r["spans"][k - 1][0]
            e = round((a - r["spans"][k - 2][0]) / 2)
            if k < len(r["spans"]) and r["spans"][k][0] <= a + e:
                continue
            pairs.append((i, int(rng.choice(choices)), k, e))
    return cases, pairs


def mix(x, y, at):
    z = np.zeros((max(len(x), int(at * 160 + len(y))) + 32000, 2), np.float32)
    s = 16000 + at * 160
    z[16000 : 16000 + len(x)] = x
    z[s : s + len(y)] += y
    return z


def match(z, starts, k, e, placement):
    streams = separate(z)
    if not streams:
        return {"status": "lost"}
    r = {"streams": streams, "det": [(0, 10000, 1)]}
    t = [np.array([a for a, _ in g], int) - 100 for g in sequences(r)]
    prev, latest = starts[k - 2 : k]

    def prefix(u):
        return bool(np.any(abs(u - prev) <= 10) and np.any(abs(u - latest) <= 10))

    idx = [i for i in [0, 1] if prefix(t[i])]
    if len(idx) != 1:
        return {"status": "ambiguous" if idx else "no_prefix"}
    i = idx[0]
    b = t[1 - i]
    found = bool(np.any(abs(b - latest - placement) <= 10))
    follow = t[i][(t[i] > latest + e) & (t[i] <= latest + 120)]
    v = {"status": "ok" if found else "no_b", "continued": int(bool(len(follow)))}
    if k < len(starts):
        v["recovered"] = int(np.any(abs(follow - starts[k]) <= 10))
        if len(follow):
            v["error"] = int(follow[0] - starts[k]) * 10
    return v


def measured(y, span):
    a, b = span
    return np.sqrt(np.mean(y[a * 160 : b * 160] ** 2))


def task(args):
    i, j, k, e, pan, gain = args
    (r, x), (s, y) = CASES[i], CASES[j]
    t = [a for a, b in r["spans"]]
    if pan:
        x = x.mean(axis=1, keepdims=True) * np.array([1, 0.35], dtype="f")
        y = y.mean(axis=1, keepdims=True) * np.array([0.35, 1], dtype="f")
    y = y * (
        measured(x, r["spans"][k - 1]) / measured(y, s["spans"][0]) * 10 ** (gain / 20)
    )
    start = s["spans"][0][0]
    trim = max(0, start - 30)
    y = y[trim * 160 :]
    a = t[k - 1]
    out = {
        "i": i,
        "j": j,
        "k": k,
        "e": e,
        "pan": pan,
        "gain": gain,
        "truth": k < len(t),
    }
    for tag, p in [("early", e), ("later", 160)]:
        out[tag] = match(mix(x, y, a + p - start + trim), t, k, e, p)
    return out


def rates(g, truth):
    out = {"n": len(g)}
    for tag in ("early", "later"):
        out[tag] = {
            "prefix": sum(t[tag]["status"] in ["ok", "no_b"] for t in g),
            "detected": sum(t[tag]["status"] == "ok" for t in g),
            "continued": sum(
                t[tag]["continued"] for t in g if t[tag]["status"] == "ok"
            ),
        }
    for key, ok in [("both", {"ok"}), ("prefixes", {"ok", "no_b"})]:
        rows = [
            t for t in g if t["early"]["status"] in ok and t["later"]["status"] in ok
        ]
        sub = {"n": len(rows), "solo_files": len({r["i"] for r in rows})}
        for name in ["continued", "recovered"] if truth else ["continued"]:
            x = [r["early"][name] for r in rows]
            y = [r["later"][name] for r in rows]
            sub[name] = {
                "early": sum(x),
                "later": sum(y),
                "lost": sum(a < b for a, b in zip(x, y)),
                "gained": sum(a > b for a, b in zip(x, y)),
            }
        both = [
            t for t in rows if all(t[v].get("recovered") for v in ["early", "later"])
        ]
        if both:
            sub["median_shift_ms"] = float(
                np.median([t["early"]["error"] - t["later"]["error"] for t in both])
            )
        out[key] = sub
    return out


def summarize(raw):
    groups = defaultdict(list)
    for t in raw:
        key = ("pan" if t["pan"] else "natural") + ("_go" if t["truth"] else "_end")
        groups[key + "_" + str(t["gain"])].append(t)
        groups[key].append(t)
    out = {}
    for k, rows in sorted(groups.items()):
        v = out[k] = rates(rows, rows[0]["truth"])
        print(
            k,
            v["n"],
            v["early"]["detected"],
            v["later"]["detected"],
            v["both"]["n"],
            v["both"]["continued"],
        )
    save(HERE / "results.json", out)


def main():
    global CASES
    CASES, pairs = trials()
    tasks = [(*t, p, g) for p in [False, True] for g in [-6, 0, 6] for t in pairs]
    print(len(CASES), len(pairs), len(tasks), flush=True)
    out = []
    with (
        F.Run("0198 masking stress test", ["overlays"]).stage("overlays") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, t in enumerate(pool.map(task, tasks, chunksize=4), 1):
            out.append(t)
            if i % 50 == 0 or i == len(tasks):
                stage.update(i, len(tasks))
    OUT.mkdir(exist_ok=True, parents=True)
    save(OUT / "samples.json", out)
    summarize(out)


if __name__ == "__main__":
    main()
