"""Recheck onset and gap changes on the original waveforms, blocking by recordist."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0268-recover-wild-audio"))
from boundaries import HZ, Run, envelope
from link import DATA, by, save

OUT = DATA / "experiments" / HERE.name
VARIANTS = [8, 12, 16]


def edges(level, a, b, margin):
    values = []
    for i, (start, end) in enumerate(zip(a, b, strict=True)):
        peak = start + level[start:end].argmax()
        lo = start - 30 if i == 0 else max(start - 30, (start + b[i - 1]) // 2)
        hi = end + 30 if i == len(a) - 1 else min(end + 30, (end + a[i + 1]) // 2)
        lo = max(0, lo)
        high = np.flatnonzero(level[lo:hi] >= level[peak] - margin) + lo
        # Split at gaps of more than six missing frames.
        blocks = np.split(high, np.flatnonzero(np.diff(high) > 7) + 1)
        v = next(g for g in blocks if peak in g)
        if v[-1] + 1 - v[0] < 20:
            return None
        values.append((v[0], v[-1] + 1))
    return np.array(values).T / HZ


def medians(level, a, b):
    return (
        np.array(
            [
                i
                + np.searchsorted(
                    c := np.cumsum(10 ** ((level[i:j] - level[i:j].max()) / 10)),
                    0.5 * c[-1],
                )
                for i, j in zip(a, b, strict=True)
            ]
        )
        / HZ
    )


def quiet(level, a, b):
    # A 1.2 s neighborhood on either side with the 100 ms guard of 0271.
    if a[0] < 240 or b[-1] + 240 > len(level):
        return None
    reference = np.median(
        [
            np.median(level[round(0.8 * i + 0.2 * j) : round(0.2 * i + 0.8 * j)])
            for i, j in zip(a, b, strict=True)
        ]
    )
    for v in [level[a[0] - 240 : a[0] - 20], level[b[-1] + 20 : b[-1] + 240]]:
        if (
            np.lib.stride_tricks.sliding_window_view(v >= (reference - 10), 20)
            .all(1)
            .any()
        ):
            return False
    return True


def change(t):
    return (t[-1] - t[0]) * 1000


def measure(on, off):
    gap = on[1:] - off[:-1]
    dt = np.diff(on)
    length = off - on
    out = {
        "on": change(dt),
        "gap": change(gap),
        "duration": change(length[:-1]),
        "last_duration": change(length),
        "opening_ms": dt[0] * 1000,
        "closing_ms": dt[-1] * 1000,
        "first_gap": gap[0] * 1000,
        "last_gap": gap[-1] * 1000,
        "initial_length": length[0] * 1000,
        "final_length": length[-1] * 1000,
    }
    assert abs(out["on"] - out["gap"] - out["duration"]) < 1e-4
    return out


def samples(f, db):
    for seq, g in by(f["events"], "seq").items():
        assert len(g) == g[0]["n"]
        if len(g) < 3:
            continue
        on = (np.array([x["ms"] for x in g]) - g[0]["ms"]) / 1000
        off = on + np.array([x["dur"] for x in g])
        gap = on[1:] - off[:-1]
        if max(gap) > 1.00000001 or min(gap) < -0.00500001:
            continue
        a = np.rint([x["full_on"] * HZ for x in g]).astype(int)
        b = np.rint([x["full_off"] * HZ for x in g]).astype(int)
        data = {
            "ref": f["ref"],
            "who": f["who"],
            "seq": seq,
            "strict": f["strict"],
            "source": f["group"],
            "n": len(on),
            "table": measure(on, off),
            "quiet": quiet(db, a, b),
            "center": {"on": change(np.diff(medians(db, a, b)))},
        }
        for k in VARIANTS:
            t = edges(db, a, b, k)
            if t is not None:
                data[str(k)] = measure(*t)
        yield data


def report(rows, key):
    g = [r for r in rows if key in r]
    users = by(g, "who")
    result = {
        "sequences": len(g),
        "recordists": len(users),
        "originals": len(by(g, "ref")),
    }
    if len(users) < 2:
        return result
    fields = list(g[0][key])
    arr = np.array(
        [
            np.mean(
                [
                    np.mean([[r[key][k] for k in fields] for r in v], axis=0)
                    for v in by(h, "ref").values()
                ],
                axis=0,
            )
            for h in users.values()
        ]
    )
    weights = np.random.default_rng(272).multinomial(
        len(arr), np.full(len(arr), 1 / len(arr)), 20000
    )
    m = arr.mean(axis=0)
    lower, upper = np.percentile(weights @ arr / len(arr), [2.5, 97.5], axis=0)
    left = (arr.sum(axis=0) - arr) / (len(arr) - 1)
    for j, name in enumerate(fields):
        result[name] = {
            "mean": m[j],
            "interval": [lower[j], upper[j]],
            "positive": int((arr[:, j] > 1e-6).sum()),
            "negative": int((arr[:, j] < -1e-6).sum()),
            "delete_range": [left[:, j].min(), left[:, j].max()],
        }
    return result


def describe(rows):
    z = {k: report(rows, k) for k in ["table", "center", "8", "12", "16"]}
    z["table_at_12"] = report([r for r in rows if "12" in r], "table")
    z["coverage"] = sum(r["quiet"] is not None for r in rows)
    z["quiet"] = report([r for r in rows if r["quiet"]], "12")
    z["three"] = report([r for r in rows if r["n"] == 3], "12")
    z["longer"] = report([r for r in rows if r["n"] >= 4], "12")
    return z


def run():
    src = json.loads(
        (OUT.with_name("0270-check-clock-alternatives") / "audited.json").read_text()
    )
    groups = by([f for f in src if f["usable"]], "ref")
    rows = []
    with Run("0272 Timing in audio", ["verify"]).stage("verify") as st:
        for i, (ref, g) in enumerate(groups.items(), 1):
            db = uniform_filter1d(envelope(ref)[1], 7, mode="nearest")
            for f in g:
                rows.extend(samples(f, db))
            st.update(i, len(groups))
    z = {
        "strict": describe([r for r in rows if r["strict"]]),
        "all": describe(rows),
        "unlisted": describe([r for r in rows if r["source"] == "unlisted"]),
    }
    save(OUT / "timings.json", rows)
    save(HERE / "results.json", z)
    for name, g in z.items():
        for key in ["table", "center", "12", "quiet"]:
            r = g[key]
            print(
                name,
                key,
                r["sequences"],
                r["recordists"],
                r.get("on"),
                r.get("gap", {}).get("mean"),
            )


if __name__ == "__main__":
    run()
