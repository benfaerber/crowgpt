import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0432-winter-to-the-nest"),
    str(HERE.parent / "0364-across-the-array"),
]
import season_score as ss  # isort: skip
import arrival  # isort: skip

nm = ss.nm
sa = ss.sa
ro = nm.ro
Run = nm.Run
OUT = nm.DATA / "experiments" / HERE.name

from itertools import combinations

import numpy as np
import soundfile as sf
from sklearn.cluster import KMeans

FOCUS = (3592, 3607)
FULL = (3525, 3655)
CACHE = OUT / "episode.npz"
METHODS = {
    **{k: v for k, v in ss.METHODS.items() if k != "background"},
    "second": ("m1_ear", "m1_spectrum"),
    "first_spectrum": ("m0_spectrum",),
}
SEC = ro.SECOND


def target():
    files, groups, nests, _match, bad, _ = nm.read()
    (stem,) = sorted(set(files[2022]) & set(nests))
    g = groups[2022]
    (unit,) = [u for u in g.units if all(g.sex[i] == "Female" for i in u)]
    names = sorted(g.names[i] for i in unit)
    events = files[2022][stem]
    samples = []
    for j, m in enumerate(events):
        if not FULL[0] * SEC <= m.start < FULL[1] * SEC or not m.call or m.name not in names:
            continue
        samples.append(sa.Sample(stem, m.start, m.end, m.name, j, "episode", disputed=(stem, j) in bad))
    center = [m.row for m in samples if FOCUS[0] * SEC <= m.start < FOCUS[1] * SEC]
    assert len(center) == 18 and max(center) == min(center) + 17
    assert sum(m.disputed for m in samples) == 3
    return stem, samples, names


def prepare(st):
    stem, samples, _names = target()
    sa.init()
    records = []
    with sf.SoundFile(nm.filename(stem)) as tape:
        assert tape.channels == 2 and tape.samplerate == sa.ex.SR
        for i, m in enumerate(samples):
            z = sa.describe(tape, m)
            w = sa.ex.clip(tape, m.start, m.end)
            z["peaks"] = arrival.split_peaks(w)[:, 0, :]
            records.append(z)
            st.update(i + 1, len(samples))
    sa.write(CACHE, sa.pack(records))


def read():
    d = sa.read_part(CACHE)
    _, samples, _names = target()
    for k in ("row", "start", "stem", "name", "disputed", "end"):
        assert [getattr(m, k) for m in samples] == d[k].tolist()
    return d


def focused(d):
    return (d["start"] >= SEC * FOCUS[0]) & (d["start"] < SEC * FOCUS[1])


def alternation(y):
    n = len(y)
    changes = int((np.diff(y) != 0).sum())
    ix = np.array(list(combinations(range(n), int((y == 1).sum()))))
    order = np.zeros((len(ix), n), int)
    order[np.arange(len(ix))[:, None], ix] = 1
    null = (np.diff(order, axis=1) != 0).sum(1)
    return {
        "changes": changes,
        "orders": len(ix),
        "at_least": int((null >= changes).sum()),
        "expected": float(null.mean()),
    }


def assignment(y, log_odds):
    a = log_odds[y == 1]
    b = log_odds[y == 0]
    single = nm.ri.win(log_odds * (2 * y - 1))
    return {
        "n": len(y),
        "label_one": len(a),
        "hits": float(single.sum()),
        "single": float(single.mean()),
        "joint": float(nm.ri.win(a[:, None] - b[None, :]).mean()) if len(a) * len(b) > 0 else None,
    }


def classify(d, enroll, season, method):
    names = np.unique(d["name"])
    active = (enroll["kind"] == season) & (enroll["year"] == 2022) & ~enroll["shared"]
    ok = d["centered"] if method == "center" else np.ones(len(d["name"]), bool)
    if method == "center":
        active &= enroll["centered"]
    ix = np.flatnonzero(ok)
    birds = np.unique(enroll["name"][active])
    assert len(birds) == 4 and np.isin(names, birds).all()
    assert not set(enroll["date"][active]) & set(d["date"])
    assert not set(enroll["sha"][active]) & set(d["sha"])
    features = METHODS[method]
    full = {k: np.concatenate((enroll[k][active], d[k][ok])) for k in (*features, "date", "name")}
    y = np.searchsorted(birds, full["name"])
    a = np.arange(int(active.sum()))
    b = np.arange(len(a), len(y))
    p = nm.voice.fit_fold(full, y, a, b, features, len(birds))
    assert np.all(p > 0)
    options = np.searchsorted(birds, names)
    odds = np.log(p[:, options[1]] / p[:, options[0]])
    labels = np.searchsorted(names, d["name"][ok])
    assert np.all(y[b] == options[labels])
    result = {"train": np.bincount(y[a]).tolist()}
    intervals = {"all": np.ones(len(ix), bool), "focus": focused(d)[ok], "disputed": d["disputed"][ok]}
    for sub, keep in intervals.items():
        metrics = result[sub] = assignment(labels[keep], odds[keep])
        metrics["all_four_hits"] = int((y[b][keep] == p[keep].argmax(1)).sum())
        if sub != "all":
            metrics["predicted"] = (odds[keep] > 0).astype(int).tolist()
            metrics["labels"] = labels[keep].tolist()
            metrics["log_odds"] = odds[keep].round(4).tolist()
    return result


def clusters(d, use):
    _ids, y = np.unique(d["name"][use], return_inverse=True)
    idx = np.flatnonzero(use)
    results = {}
    for key in ("voice", "length", "level", "first", "second"):
        x = np.column_stack([nm.voice.matrix(d[f], idx, idx)[0] for f in METHODS[key]])
        # Sort by a waveform digest to keep call order out of initialization.
        order = np.argsort(d["sha"][use])
        labels = KMeans(n_clusters=2, n_init=100, random_state=434).fit_predict(x[order])[
            np.argsort(order)
        ]
        if (labels == y).mean() < 0.5:
            labels = 1 - labels
        results[key] = {"hits": int((labels == y).sum()), "n": len(labels), "predicted": labels.tolist()}
    return results


def delays(d, use):
    y = np.unique(d["name"][use], return_inverse=True)[1]
    p = d["peaks"][use]
    lag = p[:, 0, 0]
    keep = (p[:, 0, 1] >= 0.035) & (np.abs(p[:, 1:, 0] - lag[:, None]) <= 24).all(1)
    level_diff = d["level"][use, 0] - d["level"][use, 1]
    return {
        "n": len(keep),
        "stable": int(keep.sum()),
        "delay_samples": [lag[(y == k) & keep].astype(int).tolist() for k in (0, 1)],
        "level_diff_db": [level_diff[y == k].round(2).tolist() for k in (0, 1)],
    }


def networks():
    stem, _samples, _ = target()
    files, groups = ro.load()
    g = groups[2022]
    result = {}
    for k, (start, end) in [("original", (-1, -1)), ("no_focus", FOCUS), ("no_episode", FULL)]:
        fs = {
            s: [m for m in v if s != stem or not start * SEC <= m.start < end * SEC]
            for s, v in files[2022].items()
        }
        counts = ro.by_day(g, fs).sum(0)
        x = ro.features(counts)[0]
        rank = float(ro.score(g, x))
        np.fill_diagonal(x, -np.inf)
        best = [np.flatnonzero(row == row.max()) for row in x]
        hits = int(sum(len(best[i]) == 1 and best[i][0] in mates for i, mates in g.partners.items()))
        result[k] = {
            "calls": int(counts[0].trace()),
            "mate_starts": int(
                sum(counts[1, i, j] for i, mates in g.partners.items() for j in mates if i < j)
            ),
            "rank": rank,
            "first": hits,
        }
    return result


def diagnostics(d):
    use = focused(d)
    y = np.unique(d["name"][use], return_inverse=True)[1]
    all_calls = np.ones(len(use), bool)
    return {
        "alternation": alternation(y),
        "start": (d["start"][use] / SEC).round(6).tolist(),
        "end": (d["end"][use] / SEC).round(6).tolist(),
        "labels": y.tolist(),
        "delays": delays(d, use),
        "full_delays": delays(d, all_calls),
        "clusters": clusters(d, use),
        "all_clusters": clusters(d, all_calls),
        "network": networks(),
    }


def score(d, enroll):
    models = {
        k: {method: classify(d, enroll, k, method) for method in METHODS} for k in ("nest", "winter")
    }
    m = models["nest"]["voice"]["focus"]
    models["passes"] = m["joint"] >= 0.80 and m["single"] >= 0.75
    return models
