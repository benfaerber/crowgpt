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
from collections import defaultdict


def profile(x):
    def distance(y):
        return np.linalg.norm(y, axis=-1)

    t = x.astype(float)
    length = distance(t[:, :, 0] - t[:, :, 3])
    links = distance(np.diff(t[:, :, :4], axis=2))
    folded = length / np.maximum(1.0e-9, np.sum(links, axis=2))
    features = np.stack(
        (
            length.mean(0),
            length[0],
            length[-1],
            links[:, :, 1].mean(0),
            links[:, :, 2].mean(0),
            folded.mean(0),
        ),
        axis=1,
    )
    pos = np.median(t[:, :, 2, :], axis=0)
    speed = np.median(distance(np.diff(t[:, :, 2, :], axis=0)), axis=0) * 24414.0625 / 512
    return features, pos, speed


def nearest(data, lo, hi):
    x = np.array([r["event_onset_sec"] for r in data])
    y = np.array([r["vocalizer_idx"] for r in data])
    gaps = x[None, :] - x[:, None]
    i, j = np.where((gaps > lo) & (gaps <= hi) & (y[:, None] != y[None, :]))
    taken = set()
    pairs = []
    for k in np.argsort(gaps[i, j], kind="stable"):
        a, b = i[k], j[k]
        if a in taken or b in taken:
            continue
        pairs.append((a, b))
        taken.update([a, b])
    return pairs


def trial(a, b, q, r, marks):
    (u, x, p), (v, y, s) = q, r
    i, j = a["vocalizer_idx"], b["vocalizer_idx"]
    d = u[i] - v[i] + v[j] - u[j]
    who = [i, j]
    travel = float(np.max(np.linalg.norm(x[who] - y[who], axis=1)))
    speed = float(max(p[who].max(), s[who].max()))
    k, l = co.ident(a), co.ident(b)
    others = [v for v in marks[k[0]] if v not in (k, l)]
    direct = not any(k[2] <= v[2] <= l[2] for v in others)
    quiet = direct and not any(
        v[1] in (k[1], l[1]) and v[2] < l[3] + 1 and v[3] > k[2] - 1 for v in others
    )
    return a["experiment"], a["date"], travel, speed, d, direct, quiet


def stats(z, full=False):
    if not z:
        return {"n": 0}
    _g, day, dist, speed, delta, direct, quiet = map(np.array, zip(*z, strict=True))

    def select(ok):
        x = delta[ok]
        if not len(x):
            return {"n": 0}
        return {
            "n": int(ok.sum()),
            "accuracy": co.rm.rates(x[:, 0]),
            "median": float(np.median(x[:, 0])),
            "variants": [co.rm.rates(t) for t in x.T[1:]],
        }

    out = {
        "all": select(dist >= 0),
        "near": select(dist <= 50),
        "days": [
            {"all": select(day == d), "near": select((day == d) & (dist <= 50))} for d in np.unique(day)
        ],
    }
    if full:
        out.update(
            twenty=select(dist <= 20),
            still=select((dist <= 50) & (speed <= 50)),
            adjacent=select((dist <= 50) & direct),
            alone=select((dist <= 50) & quiet),
        )
    return out


BINS = {
    "short": (0, 0.30),
    "medium": (0.30, 1),
    "seconds": (1, 3),
    "long": (3, np.nextafter(10.0, 0.0)),
    "distant": (np.nextafter(10.0, 0.0), np.inf),
    "first": (0, 1),
}


def main():
    job = Run("0535 Between turns", ["read", "compare"])
    with job.stage("read"):
        a, b = co.tables()
        marks = co.index(a, b)
        by_file = defaultdict(list)
        for r in a:
            if co.maximum(r, marks) < -0.010:
                by_file[r["video_stem"]].append(r)
        view = ms.tracks()
    with job.stage("compare") as st:
        rows = defaultdict(list)
        for i, file in enumerate(sorted(by_file), 1):
            group = sorted(by_file[file], key=lambda r: r["event_onset_sec"])
            pts = [profile(view[q["id"]]) for q in group]
            for tag, (lo, hi) in BINS.items():
                for j, k in nearest(group, lo, hi):
                    rows[tag].append(trial(group[j], group[k], pts[j], pts[k], marks))
            if i % 25 == 0 or i == len(by_file):
                st.update(i, len(by_file))
        labels = sorted({r["experiment"] for r in a})
        payload = {
            tag: [stats([v for v in z if v[0] == g], tag == "first") for g in labels]
            for tag, z in rows.items()
        }
        payload["passes"] = all(t["near"]["accuracy"] >= 0.55 for t in payload["first"][:2])
        (HERE / "results.json").write_text(json.dumps(payload, allow_nan=False, indent=1) + "\n")
    return payload
