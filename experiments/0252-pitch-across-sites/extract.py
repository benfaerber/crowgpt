"""Contributor-held-out projection at 100 ms and 0246 bursts without the sound gate."""

import hashlib
import os
import pickle
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import soundfile as sf
import soxr
from collection import CAP, HERE, OUT, by, data, file_path, raw_records, selection

# isort: split
from notes import RATE, SR, Run, study, trace_audio
from reviewed import LENGTH, B, represent
from scipy.ndimage import maximum_filter1d
from sequence import split
from voice_transfer import unit

HOP = SR // 10
CACHE = OUT / "audio"
KEYS = ("beg", "crow")


def weights():
    h = raw_records()
    g = data()[0]
    folds = {}
    for i in range(5):
        u = [r for r in g if h[r["id"]]["who"] and int(h[r["id"]]["who"], 16) % 5 != i]
        assert not any(int(h[r["id"]]["who"], 16) % 5 == i for r in u)
        models = [unit(u, "x", label)[1] for label in KEYS]
        folds[i] = (
            np.stack([m.coef_[0] for m in models]).T,
            np.array([m.intercept_[0] for m in models]),
        )
        print(i, len(u), len(by(u, "rec")), sum(r["beg"] for r in u), flush=True)
    return folds


def decode(r):
    with sf.SoundFile(file_path(r["path"])) as f:
        a = f.read(f.samplerate * CAP, dtype="float32", always_2d=True)
        y = soxr.resample(a.mean(1), f.samplerate, SR)
        assert np.isfinite(y).all()
        return y


def bursts(x, th=7):
    g = split(np.flatnonzero(x["level"] - x["noise"] > th), 0.06)
    return [v for v in g if 0.095 * RATE <= len(v) < 2 * RATE]


def init(w):
    global MODELS
    MODELS = w
    B.init()


def scores(y, fold):
    t = np.arange(0, len(y) - LENGTH + 1, HOP)
    w, b = MODELS[fold]
    v = np.stack([represent(y[j : j + LENGTH]) for j in t])
    x = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-10)
    return (t + LENGTH // 2) / SR, x @ w + b


def path(r):
    return CACHE / f"{r['id']}.pkl"


def process(r):
    if path(r).exists():
        return round(min(r["seconds"], CAP) * SR)
    y = decode(r)
    z = trace_audio(y)
    g = bursts(z)
    d = study(z, g, y)
    t, s = scores(y, r["fold"])
    assert np.isfinite(s).all()
    ix = np.arange(len(z["level"])) / RATE
    for i, k in enumerate(KEYS):
        a = np.interp(ix, t, maximum_filter1d(s[:, i], 5))
        d["near_" + k] = np.array([a[v].max() for v in g])
    obj = {
        "id": r["id"],
        "sha": hashlib.sha256(y.tobytes()).hexdigest(),
        "fold": r["fold"],
        "seconds": len(y) / SR,
        "d": d,
        "t": t,
        "s": s,
    }
    p = path(r)
    tmp = p.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_bytes(pickle.dumps(obj, protocol=5))
    tmp.replace(p)
    return len(y)


def records():
    seen = set()
    for r in selection():
        z = pickle.loads(path(r).read_bytes())
        assert z["id"] == r["id"] and z["fold"] == r["fold"]
        if z["sha"] in seen:
            continue
        seen.add(z["sha"])
        yield r | z


def main():
    assert (HERE / "LOCK.md").exists()
    CACHE.mkdir(exist_ok=True, parents=True)
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    region = selection()
    todo = [r for r in region if not path(r).is_file()]
    # Mix long and short files to maintain progress updates on slower CPUs.
    todo.sort(key=lambda r: (r["kind"] == "other", r["id"]))
    full = round(sum(min(CAP, r["seconds"]) for r in region) * SR)
    done = full - round(sum(min(CAP, r["seconds"]) for r in todo) * SR)
    print(len(region), len(todo), full / SR, flush=True)
    if not todo:
        return
    w = weights()
    with (
        Run("0252 call sequences across sites", ["measure"]).stage("measure") as stage,
        ProcessPoolExecutor(
            int(os.environ.get("CROW_SITE_WORKERS", "7")),
            initializer=init,
            initargs=(w,),
        ) as pool,
    ):
        stage.update(done, full)
        pending = [pool.submit(process, r) for r in todo]
        for i, f in enumerate(as_completed(pending), 1):
            done += f.result()
            stage.update(min(done, full), full)
            if i % 100 == 0:
                print(i, "files", round(done / SR), "s", flush=True)
        stage.update(full, full)


if __name__ == "__main__":
    main()
