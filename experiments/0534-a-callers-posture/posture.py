import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run

sys.path.insert(0, str(HERE.parent / "0529-watching-a-quiet-movie"))
import motion_scores as ms  # isort: skip
from itertools import combinations

PTS = ["beak", "head", "tag", "tail_base", "tail_tip"]
PAIRS = list(combinations(range(5), 2))
NAMES = [kind + "_" + PTS[i] + "-" + PTS[j] for kind in ["distance", "above", "cos"] for i, j in PAIRS]


def item(p):
    # frame x bird x pair x coordinate
    i, j = np.array(PAIRS).T
    delta = p[:, :, i] - p[:, :, j]
    distance = np.linalg.norm(delta, axis=3)
    up = delta[..., 2]
    angle = np.divide(up, distance, out=np.zeros_like(up), where=distance > 1.0e-9)
    f = np.concatenate([distance, up, angle], axis=2)
    return np.stack([f.mean(0), f[0], f[len(f) // 2], f[-1], f[-1] - f[0]]), np.median(
        p[:, :, 2], axis=0
    )


def data():
    a, b = co.tables()
    marks = co.index(a, b)
    rows = [r for r in a if co.maximum(r, marks) < -0.01]
    y = np.array([r["vocalizer_idx"] for r in rows])
    pairs = ms.matching(rows, y)[0]
    q = ms.tracks()
    with np.load(ms.OUT / "scores.npz") as z:
        ix = {s: i for i, s in enumerate(z["event"])}
        learned = z["all"][[ix[r["id"]] for r in rows]]
    out = []
    for i, j in pairs:
        a0, a1 = rows[i], rows[j]
        assert a0["video_stem"] == a1["video_stem"] and a0["date"] == a1["date"]
        x, t = item(q[a0["id"]].astype(float))
        u, v = item(q[a1["id"]].astype(float))
        f, g = y[i], y[j]
        assert f != g
        changes = (x[:, f] - u[:, f], u[:, g] - x[:, g])
        moved = np.linalg.norm(t - v, axis=1)
        score = learned[i, f] - learned[i, g] + learned[j, g] - learned[j, f]
        out.append(
            (
                a0["experiment"],
                a0["date"],
                a1["event_onset_sec"] - a0["event_onset_sec"],
                max(moved[f], moved[g]),
                int(f),
                int(g),
                changes,
                score,
            )
        )
    group, day, dt, travel, h, k, c, l = zip(*out, strict=True)
    return [np.array(z) for z in (group, day, dt, travel, h, k, c, l)]


def wins(m):
    return np.where(m > 1.0e-10, 1.0, np.where(m < -1.0e-10, 0.0, 0.5))


def choose(s):
    a = wins(s).mean(0)
    key = int(np.argmax(np.maximum(a, 1 - a)))
    return key, 1 if a[key] >= 0.5 else -1


def describe(x):
    return {
        "n": len(x),
        "accuracy": co.rm.rates(x),
        "hits": float(wins(x).sum()),
        "median": float(np.median(x)) if len(x) else None,
    }


def score(z):
    group, day, dt, travel, h, k, c, l = z
    total = c.sum(1)
    dev = np.unique(group)[0]
    key, sign = choose(total[group == dev, 0])
    val = sign * total[:, :, key]
    margin = val[:, 0]
    out = []
    for gr in np.unique(group):
        active = group == gr
        exact = (dt <= 1) & (travel <= 50)
        stats = {
            "all": describe(margin[active]),
            "within_second": describe(margin[active & (dt <= 1)]),
            "same_spot": describe(margin[active & (travel <= 50)]),
            "strict": describe(margin[active & exact]),
            "learned": describe(l[active]),
            "frames": [describe(q) for q in val[active].T],
            "day": [describe(margin[active & (day == d)]) for d in np.unique(day[active])],
            "signed_all": dict(zip(NAMES, wins(total[active, 0]).mean(0).tolist(), strict=True)),
        }
        bird = []
        for u in sorted(set(h[active]) | set(k[active])):
            first = c[active & (h == u), 0, 0, key]
            second = c[active & (k == u), 1, 0, key]
            bird.append({"channel": int(u), **describe(sign * np.r_[first, second])})
        stats["bird"] = bird
        out.append(stats)
    dates_good = sum(s["accuracy"] > 0.5 for g in out[1:] for s in g["day"])
    return {
        "key": NAMES[key],
        "sign": sign,
        "groups": out,
        "dates_good": dates_good,
        "passes": all(q["all"]["accuracy"] >= 0.6 for q in out[1:]) and dates_good >= 5,
    }


def main():
    with Run("0534 A caller's posture", ["measure"]).stage("measure"):
        payload = score(data())
        (HERE / "results.json").write_text(json.dumps(payload, allow_nan=False, indent=1) + "\n")
    return payload
