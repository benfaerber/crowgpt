import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run


import soundfile as sf

SR = co.sr
rm = co.rm
OUT = co.ROOT.parent.parent / "experiments" / HERE.name


def compare(a, b, lag):
    i = max(0, lag)
    j = max(0, -lag)
    n = min(len(a) - i, len(b) - j)
    return n >= 10 and np.array_equal(a[i : i + n], b[j : j + n])


def check_samples(a, b, signals):
    rng = np.random.default_rng(526)
    sub = co.sample(a)
    assert len(sub) == 3072
    ids = {r["id"] for r in sub}
    use = [(u, v) for u, v in co.one_per_main(a, b) if u["id"] in ids]
    assert len(use) == 144
    out = {}
    listing = []
    all_main = {r["id"]: sf.read(co.ROOT / r["audio_path"], dtype="float32") for r, t in use}
    for u, v in use:
        x, hz = all_main[u["id"]]
        y = co.unpack(signals[v["id"]]["audio"]).T
        assert hz == SR and x.shape[1] == y.shape[1] == 5
        dt = round(SR * (v["event_onset_sec"] - u["event_onset_sec"]))
        poss = [k for k in range(-2, 3) if compare(x, y, dt + k)]
        assert len(poss) <= 1
        wrong = None
        if poss:
            wrong = compare(x, y, dt + poss[0] + 1)
        alternatives = [r for r, t in use if r["video_stem"] != v["video_stem"]]
        l = len(x)
        choices = sorted(alternatives, key=lambda z: abs(len(all_main[z["id"]][0]) - l))[:10]
        other = choices[rng.integers(len(choices))]
        scrambled = all_main[other["id"]][0]
        listing.append(
            (
                u["experiment"],
                u["video_stem"],
                len(poss),
                poss[0] if poss else None,
                wrong,
                any(compare(scrambled, y, dt + k) for k in range(-2, 3)),
            )
        )

    def describe(q):
        return {
            "n": len(q),
            "files": len({v[1] for v in q}),
            "exact": sum(v[2] for v in q),
            "lag_counts": [sum(v[3] == i for v in q) for i in range(-2, 3)],
            "plus_one": sum(v[4] is True for v in q),
            "random": sum(v[5] for v in q),
        }

    out["all"] = describe(listing)
    out["cohorts"] = [
        describe([v for v in listing if v[0] == g]) for g in sorted({r["experiment"] for r in a})
    ]
    return out


def tag_score(y, room, a, b, who):
    h = round(0.005 * SR)
    assert 0 <= a - h < b + h <= len(y)
    v = y[a:b]
    z = room[a - h : b + h]
    p = np.sqrt(np.mean(v * v, axis=0))
    c = np.max(abs(rm.ag.xcorr(v, z)), axis=2).mean(1)
    rival = [j for j in range(len(p)) if j not in who]
    assert rival and len(set(who)) == 2

    def detail(x):
        s, t = x[who]
        best = max(x[rival])
        return (
            float(min(s, t) - best),
            float(s - best),
            float(t - best),
            float(min(s, t) / max(1.0e-10, best)),
        )

    return np.array([detail(p), detail(c)])


def trial(u, v, data, marks):
    # u is the retained target, v is the focal call in the overlapping release.
    a, b = co.ident(u), co.ident(v)
    lo, hi = max(a[2], b[2]), min(a[3], b[3])
    assert hi - lo >= 0.02 and a[0] == b[0] and a[1] != b[1]
    names = {a[1], b[1]}

    def clear(l, h):
        return all(s[1] in names or s[2] >= h or s[3] <= l for s in marks[a[0]])

    if not clear(lo, hi):
        return None
    d = data[v["id"]]
    y = co.unpack(d["accelerometer"]).T.astype(float)
    room = co.unpack(d["audio"])[:4].T.astype(float)
    assert y.shape[1] in (3, 4) and room.shape[1] == 4 and len(y) == len(room)
    assert np.isfinite(y).all() and np.isfinite(room).all()
    assert abs(len(y) - (b[3] - b[2] + 0.020) * SR) < 4
    who = [u["vocalizer_idx"], v["vocalizer_idx"]]
    y = rm.ag.band(y, sr=SR)
    room = rm.ag.band(room, sr=SR)

    def calc(l, h):
        start = round((l - b[2] + 0.01) * SR)
        stop = round((h - b[2] + 0.01) * SR)
        return tag_score(y, room, start, stop, who)

    active = calc(lo, hi)
    options = [
        (l, h)
        for l, h in [(b[2], lo), (hi, b[3])]
        if h - l >= 0.02
        and clear(l, h)
        and not any(z[1] == a[1] and z[2] < h and z[3] > l for z in marks[a[0]])
    ]
    limited = calc(*max(options, key=lambda q: q[1] - q[0])) if options else None
    return {
        "both": active,
        "alone": limited,
        "duration": hi - lo,
        "group": u["experiment"],
        "file": u["video_stem"],
        "event": u["id"],
        "second": v["vocalizer_idx"],
    }


def metrics(rows):
    if not rows:
        return {"n": 0}
    arr = np.array([r["both"] for r in rows])
    alone = np.array([r["alone"] for r in rows if r["alone"] is not None])
    same = np.array([r["both"] for r in rows if r["alone"] is not None])
    out = {
        "n": len(arr),
        "main_events": len({r["event"] for r in rows}),
        "files": len({r["file"] for r in rows}),
        "single_n": len(alone),
    }

    def summary(x, j):
        def wins(q):
            return float(round(len(q) * rm.rates(q), 3))

        return {
            "both": wins(x[:, j, 0]),
            "main": wins(x[:, j, 1]),
            "other": wins(x[:, j, 2]),
            "ratio": float(np.median(x[:, j, 3])),
        }

    for i, k in enumerate(["rms", "correlation"]):
        out[k] = summary(arr, i)
        if len(alone):
            out[k]["sibling_shared"] = summary(same, i)
            out[k]["sibling_unshared"] = summary(alone, i)
    return out


def make(rows, sample, labels):
    def parts(v):
        return {
            "all": metrics(v),
            "groups": [metrics([r for r in v if r["group"] == g]) for g in labels],
            "short": metrics([r for r in v if r["duration"] < 0.05]),
            "long": metrics([r for r in v if r["duration"] >= 0.05]),
        }

    return {"full": parts(rows), "subset": parts(sample)}


def main(tags_only=False):
    OUT.mkdir(parents=True, exist_ok=True)
    a, b = co.tables()
    marks = co.index(a, b)
    sample = {r["id"] for r in co.sample(a)}
    selected = {(u["id"], v["id"]) for u, v in co.one_per_main(a, b) if u["id"] in sample}
    job = (
        Run("0526 Overlapping tags", ["tags"])
        if tags_only
        else Run("0526 Shared sound", ["tags", "wave"])
    )
    with job.stage("tags") as st:
        signals = {r["id"]: r for r in co.records("extra", ["id", "audio", "accelerometer"])}
        full = []
        check = []
        for j, (u, v) in enumerate(co.links(a, b), 1):
            s = trial(u, v, signals, marks)
            if s is not None:
                full.append(s)
                if (u["id"], v["id"]) in selected:
                    check.append(s)
            if j % 50 == 0 or j == 2576:
                st.update(j, 2576)
        report = make(full, check, sorted({r["experiment"] for r in a}))
        (OUT / "tag_checks.json").write_text(json.dumps(report, allow_nan=False, indent=1) + "\n")
        (OUT / "individual.json").write_text(
            json.dumps(
                [{"id": r["event"], "both": r["both"].tolist(), "second": r["second"]} for r in check],
                allow_nan=False,
            )
            + "\n"
        )
    if tags_only:
        return report
    with job.stage("wave"):
        report["wave"] = check_samples(a, b, signals)
        (HERE / "results.json").write_text(json.dumps(report, allow_nan=False, indent=1) + "\n")
    return report
