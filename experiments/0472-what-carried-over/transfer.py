import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json

import numpy as np

sys.path.insert(0, str(HERE.parent / "0471-yesterdays-rule"))
import overnight as ov  # isort: skip

from dataclasses import dataclass
from datetime import date, datetime
from itertools import combinations, product

FAM = np.array(ll.FAMILY)
CLASSES = np.array(ll.CLASSES)
MULTI = np.isin(FAM, ["contact", "alarm", "conflict", "bond"])


def titles(a):
    q = np.flatnonzero(a["index"] == 0)
    assert np.array_equal(a["session"][q], np.arange(len(q)))
    return tuple(a[k][q] for k in ("bird", "goal", "day", "disputed"))


def last_offered(a):
    """All recorded reward rules, including shaping. Does not require earning food."""
    b, _, d, _ = titles(a)
    last = np.full((len(b), 11), -1, int)
    with ll.archive() as z:
        cal = ll.schedule(z)
        birds = sorted({who for who, dt in cal})
        for name in z.namelist():
            short = name[len(z.namelist()[0]) :]
            if not (
                short.startswith("data/behavior/") and short.count("/") == 4 and short.endswith(".csv")
            ):
                continue
            _, _, who, stamp, _ = short.split("/")
            if who not in birds:
                continue
            dt = datetime.strptime(stamp, "%d%m%y").date()
            day = (dt - date(2016, 1, 1)).days
            mask = (b == birds.index(who)) & (d > day)
            raw = {
                Path(r["stimulus_name"]).stem.split("_")[0].upper()
                for r in ll.table(z, name)
                if r["condition_name"] == "Rewarded"
            }
            for tag in raw:
                if tag.endswith("-DC-OPERANT"):
                    tag = "DC"
                if tag in ll.CLASSES:
                    col = ll.CLASSES.index(tag)
                    last[mask, col] = np.maximum(last[mask, col], day)
                else:
                    assert tag == "NC"
    return last


def training(a):
    b, g, _, _ = titles(a)
    past = last_offered(a) >= 0
    for i in range(1, len(b)):
        if b[i] == b[i - 1]:
            assert past[i, g[i - 1]] and np.all(~past[i - 1] | past[i])
    return past


@dataclass(frozen=True)
class Series:
    listener: np.ndarray
    before: np.ndarray
    last: np.ndarray
    after: np.ndarray
    previous: np.ndarray
    middle: np.ndarray
    following: np.ndarray
    unseen: np.ndarray


def series(a, past):
    b, g, d, u = titles(a)
    sw = ov.calendar(a)
    prev = []
    post = []
    for j in sw.index:
        h = j - 1
        while h and b[h - 1] == b[j] and g[h - 1] == g[j - 1] and d[h] - d[h - 1] == 1 and not u[h - 1]:
            h -= 1
        if h not in sw.index or not MULTI[g[j - 1]]:
            continue
        assert d[h - 1] + (j - h + 1) == d[j] and b[h - 1] == b[j]
        prev.append(h - 1)
        post.append(j)
    prev, post = np.array(prev, int), np.array(post, int)
    return Series(b[post], prev, post - 1, post, g[prev], g[post - 1], g[post], ~past[post])


def day_rates(a, ss, q, matched=False):
    trial = a["session"] * 11 + a["call"]
    shape = (a["session"].max() + 1, 11)

    def count(keep):
        return np.bincount(trial[keep], minlength=shape[0] * 11).reshape(shape)

    if not matched:
        n = count(q)
        w = count(q & (a["peck"] == 0))
        days = np.stack([ss.before, ss.last, ss.after])
        return ov.rate(w[days], n[days]), n[days]
    # Give each basename the same weight on each day.
    v = ll.group(a["stem"])
    sets = [{} for _ in range(shape[0])]
    # Use the first accepted occurrence per day for repeated names.
    for i in np.flatnonzero(q)[::-1]:
        sets[a["session"][i]][v[i]] = (a["call"][i], 1 - a["peck"][i])
    n = np.zeros((3, len(ss.before), 11), int)
    w = np.zeros_like(n)
    for i, (b, m, e) in enumerate(zip(ss.before, ss.last, ss.after, strict=True)):
        for s in sorted(sets[b].keys() & sets[e].keys()):
            for j, day in enumerate((b, m, e)):
                if s in sets[day]:
                    c, y = sets[day][s]
                    n[j, i, c] += 1
                    w[j, i, c] += y
    return ov.rate(w, n), n


def family_masks(ss, n, fam):
    same = fam == fam[ss.middle, None]
    a = fam[ss.previous, None]
    c = fam[ss.following, None]
    eligible = ss.unseen & MULTI & (fam != a) & (fam != c) & (n[0] > 0) & (n[2] > 0)
    selected = (fam[ss.middle, None] != a) & (fam[ss.middle, None] != c)
    valid = eligible & selected
    x = valid & same
    y = valid & ~same
    return x, y, x.any(1) & y.any(1)


def score(ss, r, n, fam, detail=True):
    x, y, keep = family_masks(ss, n, fam)

    def avg(q):
        return ov.rate((r * q).sum(-1), q.sum(-1))

    a, b = avg(x), avg(y)
    delta = (a[2] - a[0]) - (b[2] - b[0])
    group = ss.listener[keep]
    d = ov.means(delta[keep], group)
    if not len(d):
        return {"listeners": 0, "tests": 0, "effect": None}
    out = {"listeners": len(d), "tests": int(keep.sum()), "effect": float(d.mean())}
    if not detail:
        return out

    def stat(v):
        return float(ov.means(v[keep], group).mean())

    flips = np.array(list(product([-1, 1], repeat=len(d)))) @ d
    z = flips >= d.sum() - 1.0e-12
    out.update(
        {
            "positive": int((d > 0).sum()),
            "positive_events": int((delta[keep] > 0).sum()),
            "listener_id": np.unique(group).tolist(),
            "by_listener": d.tolist(),
            "symmetric": len(flips),
            "at_least": int(z.sum()),
            "tail": float(z.mean()),
            "before_after": [[stat(t[i]) for i in (0, 2)] for t in (a, b)],
            "n_by_kind": [n[[0, 2]][:, q & keep[:, None]].sum(1).tolist() for q in (x, y)],
            "families": {},
            "records": [],
        }
    )
    during = keep & ~(((x | y) & (n[1] == 0)).any(1))
    if during.any():
        out["during"] = {
            "tests": int(during.sum()),
            "means": [
                [float(ov.means(v[during], ss.listener[during]).mean()) for v in t] for t in (a, b)
            ],
        }

    def names(q):
        return CLASSES[q].tolist()

    for f in sorted(set(fam[ss.middle[keep]])):
        ix = keep & (fam[ss.middle] == f)
        d0 = ov.means(delta[ix], ss.listener[ix])
        out["families"][str(f)] = {
            "effect": float(d0.mean()),
            "listeners": len(d0),
            "events": len(delta[ix]),
        }
    for i in np.flatnonzero(keep):
        out["records"].append(
            {
                "bird": int(ss.listener[i]),
                "tasks": names([ss.previous[i], ss.middle[i], ss.following[i]]),
                "related": names(x[i]),
                "other": names(y[i]),
                "difference": float(delta[i]),
            }
        )
    return out


def partitions():
    def pairs(remaining):
        if not remaining:
            yield ()
            return
        first, *rest = sorted(remaining)
        for r in rest:
            for tail in pairs(remaining - {first, r}):
                yield ((first, r), *tail)

    pool = set(np.flatnonzero(MULTI).tolist())
    for trio in combinations(sorted(pool), 3):
        for rest in pairs(pool - set(trio)):
            groups = (trio, *rest)
            labels = np.arange(11)
            for cluster in groups:
                labels[list(cluster)] = cluster[0]
            yield groups, labels


def compare(ss, r, n):
    obs = score(ss, r, n, FAM, False)
    results = []
    for groups, labels in partitions():
        t = score(ss, r, n, labels, False)
        if t["effect"] is None:
            continue
        results.append({**t, "groups": [CLASSES[list(c)].tolist() for c in groups]})
    results.sort(key=lambda x: -x["effect"])
    return {
        "maps": len(results),
        "at_least": sum(t["effect"] >= obs["effect"] - 1e-11 for t in results),
        "support_range": [min(t[k] for t in results) for k in ("listeners", "tests")]
        + [max(t[k] for t in results) for k in ("listeners", "tests")],
        "highest": results[:5],
    }


def main():
    a = ll.cached()
    past = training(a)
    ss = series(a, past)
    out = {"candidates": len(ss.middle)}
    for key, mask in (
        ("all", a["keep"]),
        ("first", a["keep"] & a["first"]),
        ("raw", np.ones(len(a["keep"]), bool)),
        ("matched", a["keep"]),
    ):
        r, n = day_rates(a, ss, mask, key == "matched")
        out[key] = score(ss, r, n, FAM)
        if key == "all":
            out["compare"] = compare(ss, r, n)
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
