"""Cross-species transfer with age and season restricted and local controls."""

import hashlib
import json
import pickle
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from importlib import util
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from scipy.signal import butter, sosfilt
from scipy.stats import binomtest, rankdata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0139-named-crows"))
from features import DATA, Run, corpus

OUT = DATA / "experiments" / HERE.name
FED = {
    2022,
    2030,
    2040,
    15234,
    15291,
    15292,
    16333,
    16335,
    16337,
    16338,
    16339,
    16340,
    16347,
    16380,
    16519,
    16520,
}
REFUSED = {15306, 16258, 16304}
KEYS = ["raw", "loud", "quiet", "level", "contrast", "duration", "day"]
SR = 48000
SIZE = 3 * SR
SEED = 142


def rows():
    for r in corpus():
        if "juvenile" not in r["stage"] or r["date"][5:7] not in [
            "05",
            "06",
            "07",
            "08",
        ]:
            continue
        i = r["id"]
        s = r["text"]
        beg = bool(re.search(r"\bbeg(?:s|ging)?\b", s, re.IGNORECASE)) and i not in (
            14147,
            15199,
        )
        forage = (
            bool(re.search(r"\bforag(?:e|es|ing)\b", s, re.IGNORECASE))
            and not beg
            and i not in (2187, 15199, 15229, 15258)
        )
        if not (beg or forage or i in FED):
            continue
        yield dict(
            **r,
            beg=beg,
            forage=forage,
            fed=i in FED,
            refused=i in REFUSED,
            qt='"Q.T."' in s and " or " not in s and "?" not in s,
            day=date.fromisoformat(r["date"]).timetuple().tm_yday,
        )


def init():
    global analyzer
    from birdnetlib.analyzer import Analyzer

    analyzer = Analyzer()


def embed(x):
    return analyzer._return_embeddings(x[None, :].astype("f"))[0].copy()


def extract(r):
    path = Path(r["path"])
    if not path.exists():
        path = DATA / str(path).split("/data/")[-1]
    y, sr = sf.read(path, dtype="float32", always_2d=True)
    y = soxr.resample(y.mean(1), sr, SR)
    if len(y) < SR * 1.5:
        return None
    chunks = [
        np.pad(y[i : i + SIZE], (0, max(0, SIZE - len(y) + i)))
        for i in range(0, len(y) - SIZE // 2 + 1, SIZE)
    ]
    raw = np.mean([embed(chunk) for chunk in chunks], axis=0)
    # Fixed 0.45 s windows at 50 ms increments, never overlapping selections.
    # Both controls have three identical tapered copies with equal RMS.
    b = sosfilt(butter(4, [500, 4500], btype="band", fs=SR, output="sos"), y)
    hop = SR // 20
    e = np.mean(b[: len(b) // hop * hop].reshape(-1, hop) ** 2, 1)
    db = 10 * np.log10(np.convolve(e, np.ones(9) / 9, "valid") + 1e-14)

    def patch(i):
        z = y[i * hop : (i + 9) * hop].copy()
        edge = np.linspace(0, 1, 480)
        z[:480] *= edge
        z[-480:] *= edge[::-1]
        z *= 0.03 / (np.mean(z**2) ** 0.5 + 1e-10)
        return embed(np.tile(np.pad(z, (13200, 13200)), 3))

    # Avoid first/last 250 ms where possible.
    idx = np.arange(5, len(db) - 5)
    good = idx[db[idx] > -95]
    if not len(good):
        return None
    loud = good[db[good].argmax()]
    quiet = good[np.argsort(db[good])[len(good) // 5]]
    return dict(
        **r,
        sha=hashlib.sha256(y.tobytes()).hexdigest(),
        duration=len(y) / SR,
        raw=raw,
        loud=patch(loud),
        quiet=patch(quiet),
        level=db[loud],
        contrast=db[loud] - db[quiet],
    )


def features():
    dest = OUT / "rows.pkl"
    OUT.mkdir(exist_ok=True, parents=True)
    if dest.exists():
        return pickle.load(dest.open("rb"))
    jobs = list(rows())
    data = []
    seen = set()
    with (
        Run("0142 juvenile behavior", ["embeddings"]).stage("embeddings") as stage,
        ProcessPoolExecutor(5, initializer=init) as pool,
    ):
        for i, r in enumerate(pool.map(extract, jobs), 1):
            if r and r["sha"] not in seen:
                data.append(r)
                seen.add(r["sha"])
            if i % 10 == 0 or i == len(jobs):
                stage.update(i, len(jobs))
    with dest.open("wb") as f:
        pickle.dump(data, f)
    return data


def head():
    spec = util.spec_from_file_location(
        "contexts110", next(HERE.parent.glob("0110*/run.py"))
    )
    module = util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.ArchiveHeads("emb_clean", "has_clean")


def auc(a, b):
    return float((np.sign(a[:, None] - b) + 1).mean() / 2)


def assess(rows, pos, neg, key):
    d = defaultdict(lambda: [[], []])
    for r in rows:
        if r[pos] or r[neg]:
            d[r["date"]][int(r[pos])].append(r[key])
    a = np.array([np.mean(x) for y, x in d.values() if x and not y])
    b = np.array([np.mean(y) for y, x in d.values() if y and not x])
    pairs = np.array([np.mean(x) - np.mean(y) for y, x in d.values() if y and x])
    result = {
        "positive_dates": len(a),
        "negative_dates": len(b),
        "paired_dates": len(pairs),
        "paired_wins": int(sum(pairs > 0)),
        "paired_ties": int(sum(pairs == 0)),
    }
    if (pairs != 0).sum():
        result["paired_p"] = binomtest(sum(pairs > 0), sum(pairs != 0)).pvalue
    if min(len(a), len(b)) < 5:
        return result
    rng = np.random.default_rng(SEED)
    obs = auc(a, b)
    v = 0.5 + 0.5 * np.sign(a[:, None] - b)
    boot = rng.exponential(size=(5000, len(a)))
    boot /= boot.sum(1, keepdims=True)
    negw = rng.exponential(size=(5000, len(b)))
    negw /= negw.sum(1, keepdims=True)
    lo, hi = np.percentile(((boot @ v) * negw).sum(1), [2.5, 97.5])
    ranks = rankdata(np.r_[a, b])
    perm = rng.permuted(np.tile(ranks, (20000, 1)), axis=1)
    null = (perm[:, : len(a)].sum(1) - len(a) * (len(a) + 1) / 2) / (len(a) * len(b))
    result.update(
        auc=obs,
        lo=lo,
        hi=hi,
        p=(1 + int(sum(abs(null - 0.5) >= abs(obs - 0.5) - 1e-10))) / 20001,
    )
    return result


def main():
    data = features()
    ref = head()
    for key in ("raw", "loud", "quiet"):
        scores = ref.score("begging", np.stack([r[key] for r in data]))
        for r, v in zip(data, scores):
            r[key] = v
    res = {
        "candidates": len(list(rows())),
        "n": len(data),
        "trained": ref.trained_on,
        "groups": {
            k: sum(r[k] for r in data)
            for k in ["beg", "forage", "fed", "refused", "qt"]
        },
    }
    print(res)
    for k, sub, pos, neg in [
        ("request", data, "beg", "forage"),
        ("delivery", data, "fed", "forage"),
        ("refusal", [r for r in data if r["beg"]], "fed", "refused"),
        ("same_youngster", [r for r in data if r["qt"]], "beg", "forage"),
        (
            "juvenile_only",
            [r for r in data if r["stage"] == "juvenile"],
            "beg",
            "forage",
        ),
    ]:
        res[k] = {key: assess(sub, pos, neg, key) for key in KEYS}
        print(k, res[k]["raw"])
    tests = sorted((res[k]["raw"].get("p", 1), k) for k in ("request", "delivery"))
    res["holm"] = {k: min(1, max(2 * tests[0][0], p)) for p, k in tests}
    (HERE / "results.json").write_text(
        json.dumps(res, indent=2, allow_nan=False) + "\n"
    )
