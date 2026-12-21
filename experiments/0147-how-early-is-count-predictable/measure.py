"""Extract waveform-only features for 0147 and event measurements for 0148."""

import hashlib
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.fft import rfft

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / d)
    for d in ("0138-caw-endings", "0139-named-crows", "0141-caw-timing")
]
import features
import recover
import scan
from endings import trains
from scan import DATA, MAIN, Run

OUT = DATA / "experiments" / HERE.name
WIN = np.hanning(400)
SR = 16000


def describe(y):
    """Every measurement, including the peak, is local to the supplied samples."""
    frames = np.lib.stride_tricks.sliding_window_view(y, 400)[::200]
    p = np.abs(rfft(frames * WIN, n=512)[:, scan.BAND]) ** 2 + 1e-16
    p = p[:, :128]
    total = p.sum(axis=1)
    db = 10 * np.log10(total)
    prob = p / total[:, None]
    hz = prob @ scan.FREQ[scan.BAND][:128]
    center = hz.mean()
    profile = np.log10(prob.mean(axis=0).reshape(16, 8).sum(1) + 1e-6)
    half = len(db) // 2
    return np.r_[
        db.max(),
        len(y) / 160,
        np.sum(db >= max(db) - 6) * 1.25,
        (db.argmax() + 0.5) / len(db),
        db.mean() - db.max(),
        db.std(),
        db[-half:].mean() - db[:half].mean(),
        center,
        hz.std(),
        hz[-half:].mean() - hz[:half].mean(),
        -(prob * np.log(prob)).sum(1).mean(),
        profile,
    ]


def prefix(y, spans):
    a = int(spans[0][0]) * 160
    early = describe(y[a : a + 1600])
    full = np.array([describe(y[int(i) * 160 : int(j) * 160]) for i, j in spans[:3]])
    assert a + 1600 <= int(spans[1][0]) * 160
    bg = describe(y[a - 4800 : a - 3200]) if a >= 4800 else None
    return {"early": early, "full": full, "bg": bg}


def measure_file(f):
    with f.open("rb") as stream:
        r = pickle.load(stream)
    if r.get("media") == "video":
        group = "video"
    elif r["species"] != MAIN:
        return []
    elif "media" in r:
        if not r["half"]:
            return []
        group = "recovered"
    else:
        group = "test" if r["half"] else "train"
    ts = list(trains(r, minimum=2))
    if not ts:
        return []
    y = recover.sound(r) if "media" in r else scan.sound(r["path"])
    if hashlib.sha256(y.tobytes()).hexdigest() != r["sha"]:
        raise ValueError(f"Decoded waveform changed for {r['id']}")
    rows = []
    for t in ts:
        x = t.x
        spans = x[:, :2].astype(int)
        first = np.searchsorted(r["x"][:, 0], spans[0, 0])
        last = first + len(x)
        before = spans[0, 0] - r["x"][first - 1, 1] if first else np.nan
        after = r["x"][last, 0] - spans[-1, 1] if last < len(r["x"]) else np.nan
        rows.append(
            dict(
                group=group,
                who=t.who,
                rid=t.rid,
                n=len(x),
                spans=spans,
                levels=x[:, 3],
                w6=x[:, 6],
                before=before,
                after=after,
                clean=bool(
                    t.similar and t.regular and t.quality >= 0.8 and t.flank >= 170
                ),
                **prefix(y, spans),
            )
        )
    return rows


def named_rows():
    with (features.OUT / "features.pkl").open("rb") as f:
        cache = pickle.load(f)
    source = {r["id"]: r for r in features.solo()}
    for r in cache:
        spans = np.array(r["spans"])
        if not 2 <= len(spans) <= 5:
            continue
        y = features.load(source[r["id"]])
        assert hashlib.sha256(y.tobytes()).hexdigest() == r["sha"]
        env, _ = features.detect(features.power(y))
        levels = np.array([max(env[i:j]) for i, j in spans])
        w6 = np.array(
            [np.sum(env[i:j] >= peak - 6) for (i, j), peak in zip(spans, levels)]
        )
        yield dict(
            group="named",
            who=r["bird"],
            rid=(r["bird"], r["date"], r["site"], r["device"]),
            n=len(spans),
            spans=spans,
            levels=levels,
            w6=w6,
            before=np.nan,
            after=np.nan,
            clean=False,
            **prefix(y, spans),
        )


def main():
    from collections import Counter

    OUT.mkdir(exist_ok=True, parents=True)
    files = sorted(scan.OUT.glob("*.pkl")) + sorted(recover.OUT.glob("*.pkl"))
    rows = []
    with (
        Run("0147 sequence prefixes", ["extract"]).stage("extract") as stage,
        ProcessPoolExecutor(10) as pool,
    ):
        for i, found in enumerate(pool.map(measure_file, files, chunksize=10), 1):
            rows.extend(found)
            if i % 300 == 0 or i == len(files):
                stage.update(i, len(files))
        rows.extend(named_rows())
    print(Counter(r["group"] for r in rows))
    with (OUT / "sequences.pkl").open("wb") as f:
        pickle.dump(rows, f, protocol=5)


if __name__ == "__main__":
    main()
