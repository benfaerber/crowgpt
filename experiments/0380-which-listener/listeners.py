import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0375-before-a-bat-leaves"))
from interactions import DATA, WINDOW, Trial, read  # isort: skip

import itertools
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date

import numpy as np

CHANNELS = {16: 5, 17: 1, 18: 5, 19: 1, 20: 1}
PANELS = {16: {208, 211, 216, 221, 231}, 17: {207, 210, 215, 220, 230}}
OUT = DATA / "experiments" / HERE.name


def eligible():
    labels = [tuple(map(int, r)) for r in read("bats/Annotations.csv")]
    n = Counter(v[0] for v in labels)
    use = {
        r[0]: r
        for r in labels
        if n[r[0]] == 1 and r[1] > 0 and r[2] > 0 and r[1] != r[2] and r[3:8] == (12, 2, 2, 3, 3)
    }
    rows = []
    for k, t, name, folder, ch, stamp, *raw in read("bats/FileInfo.csv"):
        k, t, ch = map(int, (k, t, ch))
        if k not in use or CHANNELS.get(t) != ch:
            continue
        _, a, b, *_, lo, hi = use[k]
        if t in PANELS and not {a, b} <= PANELS[t]:
            raise ValueError("Inconsistent group membership")
        lo -= 1
        spans = [
            (max(int(i) - 1, lo), min(int(j), hi)) for i, j in zip(raw[::2], raw[1::2], strict=True)
        ]
        spans = tuple((i, j) for i, j in spans if j > i)
        if not spans or spans[0][0] + WINDOW > hi:
            continue
        assert all(u[1] <= v[0] for u, v in itertools.pairwise(spans))
        rows.append(Trial(k, a, b, t, ch, stamp, folder, name, lo, hi, spans, 3, 3))
    assert len({v.number for v in rows}) == len(rows)
    return rows


def clock(v):
    h, m, s = map(int, v.recorded[11:].split(":"))
    return 3600 * h + 60 * m + s


def day(v):
    return date.fromisoformat(v.recorded[:10]).toordinal()


@dataclass(frozen=True)
class Match:
    x: Trial
    y: Trial

    @property
    def gap(self):
        return abs(clock(self.x) - clock(self.y))

    @property
    def pair(self):
        return self.x.receiver, self.y.receiver

    @property
    def who(self):
        return self.x.caller


def select(data, panel, gap=1800):
    pool = defaultdict(lambda: defaultdict(list))
    for r in data:
        if r.treatment == panel:
            pool[day(r), r.caller][r.receiver].append(r)
    out = []
    for key in sorted(pool):
        v = pool[key]
        for a, b in itertools.combinations(sorted(v), 2):
            best = min(
                (Match(x, y) for x, y in itertools.product(v[a], v[b])),
                key=lambda m: (m.gap, m.x.number, m.y.number),
            )
            if best.gap <= gap:
                out.append(best)
    return out


def unique(matches):
    return sorted({r for m in matches for r in (m.x, m.y)}, key=lambda v: v.number)


def list_files():
    import hashlib

    rows = eligible()
    picks = select(rows, 17)
    files = unique(picks)
    assert len(files) == 960
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = "".join(f"{v.folder},{v.filename}\n" for v in files)
    (OUT / "files.csv").write_text(manifest)
    print(len(picks), len(files), hashlib.sha256(manifest.encode()).hexdigest())


@dataclass(frozen=True)
class Fold:
    pair: tuple
    caller: int
    block: int
    tr: np.ndarray
    te: np.ndarray


def setup(matches):
    files = unique(matches)
    ix = {r.number: i for i, r in enumerate(files)}
    dates = np.array([day(m.x) for m in matches])
    days, idate = np.unique(dates, return_inverse=True)
    # A boundary is the first comparison date of the new block.
    bounds = np.array([b[0] for b in np.array_split(days, 5)[1:]])
    weeks, week = np.unique((dates - days[0]) // 7, return_inverse=True)
    people = sorted({m.pair for m in matches})
    t = {
        "rows": matches,
        "files": files,
        "x": np.array([ix[m.x.number] for m in matches]),
        "y": np.array([ix[m.y.number] for m in matches]),
        "days": days,
        "day": idate,
        "week": week,
        "weeks": weeks,
        "callers": np.array([m.who for m in matches]),
        "pairs": people,
        "pair": np.array([people.index(m.pair) for m in matches]),
        "bounds": bounds,
        "block": np.searchsorted(bounds, dates, side="right"),
        "gap": np.array([m.gap for m in matches]),
    }
    assert all(
        day(m.x) == day(m.y) and m.x.caller == m.y.caller and m.who not in m.pair for m in matches
    )
    return t


def folds(t, keep=None, earlier=False, minimum=5):
    if keep is None:
        keep = np.ones(len(t["pair"]), bool)
    result = []
    who, when, targets = t["callers"], t["block"], t["pair"]
    for j, u, b in sorted(set(zip(targets, who, when))):
        same = keep & (targets == j)
        train = same & (who != u) & ((when < b) if earlier else (when != b))
        test = same & (who == u) & (when == b)
        if not test.any() or train.sum() < minimum:
            continue
        tr, te = np.flatnonzero(train), np.flatnonzero(test)
        assert not set(t["day"][tr]) & set(t["day"][te])
        assert not np.intersect1d(np.r_[t["x"][tr], t["y"][tr]], np.r_[t["x"][te], t["y"][te]]).size
        result.append(Fold(t["pairs"][j], int(u), int(b), tr, te))
    return result


def sign(x):
    return np.sign(np.where(np.abs(x) < 1e-12, 0, x))


def scores(t, pred):
    """Return by-recipient, by-caller and overall results for win, tie or loss values."""
    valid = np.isfinite(pred)
    assert valid.any()

    def record(mask):
        i = mask & valid
        return {
            "n": int(i.sum()),
            "dates": len(set(t["day"][i])),
            "wins": int((pred[i] == 1).sum()),
            "ties": int((pred[i] == 0.5).sum()),
            "mean": float(pred[i].mean()) if i.any() else None,
        }

    out = record(valid)
    out["by_pair"] = {}
    out["by_caller"] = {int(u): record(t["callers"] == u) for u in sorted(set(t["callers"]))}
    for j, (x, y) in enumerate(t["pairs"]):
        mask = t["pair"] == j
        row = record(mask)
        if row["n"] == 0:
            continue
        row["callers"] = {
            int(u): record(mask & (t["callers"] == u)) for u in np.unique(t["callers"][mask & valid])
        }
        row["equal"] = float(np.mean([v["mean"] for v in row["callers"].values()]))
        out["by_pair"][f"{x}-{y}"] = row
    values = [v["mean"] for v in out["by_pair"].values()]
    out["pooled"] = out["mean"]
    out["mean"] = float(np.mean(values))
    out["equal"] = float(np.mean([v["equal"] for v in out["by_pair"].values()]))
    out["positive"] = int(np.sum(np.array(values) > 0.5))
    out["omit"] = {
        int(u): float(
            np.mean([v["mean"] for k, v in out["by_pair"].items() if str(u) not in k.split("-")])
        )
        for u in np.unique(t["pairs"])
        if any(str(u) not in k.split("-") for k in out["by_pair"])
    }
    return out


def reassigned(t, rng, n):
    """Shuffle over distinct recordings, never split a shared recording."""
    pools = defaultdict(list)
    for j, r in enumerate(t["files"]):
        pools[r.caller, day(r)].append(j)
    idx = np.empty((n, len(t["files"])), np.int32)
    for vals in pools.values():
        idx[:, vals] = np.array(vals)[rng.random((n, len(vals))).argsort(1)]
    return idx


def weight_matrix(t, parts):
    """One column per pair, with one vote for each supported comparison."""
    valid = np.zeros(len(t["rows"]), bool)
    for f in parts:
        if valid[f.te].any():
            raise ValueError("Duplicate held-out record")
        valid[f.te] = True
    return np.column_stack([valid & (t["pair"] == i) for i in np.unique(t["pair"][valid])]).astype(float)


def weighted(a, w, matrix):
    """One row per resample, columns may have zero weight in a draw."""
    num = (np.nan_to_num(a) * w) @ matrix
    den = w @ matrix
    z = np.divide(num, den, out=np.full_like(num, np.nan), where=den > 0)
    return np.nanmean(z, axis=1), (den <= 0).any(axis=1)


def duration(t, parts, diff, w=None):
    """One row per draw. Inputs are exact integers in samples or seconds."""
    d = np.atleast_2d(diff)
    if w is None:
        w = np.ones_like(d, dtype=float)
    y = np.full((max(len(w), len(d)), len(t["pair"])), np.nan)
    total = d * w
    for f in parts:
        direction = sign(total[:, f.tr].sum(1))
        y[:, f.te] = 0.5 + 0.5 * direction[:, None] * sign(d[:, f.te])
    return y


def measurements(t, which="duration"):
    def val(r):
        if which == "clock":
            return clock(r)
        if which == "first":
            return r.short[0][1]
        if which != "duration":
            raise ValueError(which)
        return sum(b - a for a, b in r.short)

    return np.array([val(r) for r in t["files"]])


def difference(t, x):
    return x[t["x"]] - x[t["y"]]


def prevalence(t, parts, all_rows, panel):
    selected = [
        (r.caller, r.receiver, int(np.searchsorted(t["bounds"], day(r), side="right")))
        for r in all_rows
        if r.treatment == panel
    ]
    guess = np.full(len(t["pair"]), np.nan)
    for fold in parts:
        a, b = fold.pair
        count = Counter(
            receiver
            for caller, receiver, block in selected
            if block != fold.block and caller not in (fold.caller, a, b)
        )
        guess[fold.te] = np.sign(count[a] - count[b])
    return guess


if __name__ == "__main__":
    list_files()
