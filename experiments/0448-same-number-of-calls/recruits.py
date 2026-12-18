"""Paired and three-arm randomization references for recruitment to 15 scolds."""

import csv
import hashlib
import io
import os
from collections import Counter
from datetime import datetime
from itertools import combinations, permutations, product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()

SOURCE = DATA / "research" / "outside-jackdaw-caller-number"
TABLES = {
    "PB.recruits.csv": "c68519cfb09e6019755e5acf05360d20c97d54dc3d9ff21e7451ffda9cf1fc39",
    "indiveffect.csv": "64d1baf8486dca8bd313795ea259527187e1661e3f572329de04b9076526434a",
}
from dataclasses import dataclass


def table(name):
    b = (SOURCE / name).read_bytes()
    assert hashlib.sha256(b).hexdigest() == TABLES[name]
    return list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))


@dataclass
class Trial:
    visit: int
    day: int
    size: int
    voices: frozenset
    count: int
    scold: bool
    hour: int


def load():
    rows = table("PB.recruits.csv")
    extra = table("indiveffect.csv")
    ids = [k for k in rows[0] if k.endswith(".ind")]
    assert len(rows) == 48 and len(ids) == 21 and len(extra) == 144
    expected = Counter(
        (r["site"], r["location"], r["treatment"], r["indiv"].upper(), int(r["recruits"])) for r in extra
    )
    blocks = {}
    colonies = sorted({r["colony"] for r in rows})
    assert len(colonies) == 2
    n0 = None
    for r in rows:
        key = r["colony"], r["location"]
        order = int(r["order"])
        day = int(r["num.date"])
        date = datetime.strptime(r["date"], "%d/%m/%Y").date()
        if n0 is None:
            n0 = date.toordinal() - day
        assert date.toordinal() - day == n0
        size = int(r["treatment"].removeprefix("GS"))
        voices = frozenset(k[:-4].upper() for k in ids if r[k] == "yes")
        assert all(r[k] in ("yes", "no") for k in ids)
        assert size in (1, 3, 5) and len(voices) == size
        assert r["scold"] in ("yes", "no") and int(r["recruits"]) >= 0
        q = Trial(order, day, size, voices, int(r["recruits"]), r["scold"] == "yes", int(r["time"]))
        for v in voices:
            expected[key[0], key[1], r["treatment"], v, q.count] -= 1
            assert v.startswith(key[0])
        assert size not in blocks.setdefault(key, {})
        blocks[key][size] = q
    assert not any(expected.values())
    out = []
    for key, v in sorted(blocks.items()):
        group = [v[n] for n in (1, 3, 5)]
        assert sorted(r.visit for r in group) == [1, 2, 3]
        by_visit = sorted(group, key=lambda r: r.visit)
        assert by_visit[0].day < by_visit[1].day < by_visit[2].day
        out.append(group)
    assert len(out) == 16 and all(sum(k[0] == g for k in blocks) == 8 for g in colonies)
    return out


def direction(x):
    return int(np.sign(x))


def contrast(d):
    a = np.asarray(d)
    if not len(a):
        return {"locations": 0}
    u = np.sign(a)
    return {
        "locations": len(a),
        "wins": int(sum(u > 0)),
        "losses": int(sum(u < 0)),
        "ties": int(sum(u == 0)),
        "rank": float(0.5 + 0.5 * u.mean()),
        "difference": float(a.mean()),
        "median": float(np.median(a)),
        "total_difference": int(a.sum()),
    }


def tail(ref, obs):
    v = np.asarray(ref)
    return {
        "observed": int(obs),
        "n": v.size,
        "mean": float(v.mean()),
        "at_least": int((v >= obs).sum()),
        "p": float((v >= obs).mean()),
    }


def paired(counts, order, group):
    d = counts[:, 2] - counts[:, 0]
    early = order[:, 2] < order[:, 0]
    sign = np.array(list(product((1, -1), repeat=len(d))))
    rank = sign @ np.sign(d)
    total = sign @ d
    orig = sign * 0 + early.astype(int)
    new = np.where(sign == 1, orig, 1 - orig)
    mask = np.ones(len(sign), bool)
    fixed_slots = mask.copy()
    for g in np.unique(group):
        ix = group == g
        mask &= new[:, ix].sum(1) == early[ix].sum()
        for slot in (1, 2, 3):
            take = ix & (order[:, 1] == slot)
            fixed_slots &= new[:, take].sum(1) == early[take].sum()
    assert fixed_slots[0] and mask[0] and not np.any(fixed_slots & ~mask)
    return {
        k: {"rank": tail(rank[m], rank[0]), "total": tail(total[m], total[0])}
        for k, m in [
            ("free", np.ones(len(sign), bool)),
            ("same_early_counts", mask),
            ("same_slots", fixed_slots),
        ]
    }


def convolve(left, right):
    out = Counter()
    for a, n in left.items():
        for b, m in right.items():
            out[a + b] += n * m
    return out


def discrete_tail(hist, value):
    total = sum(hist.values())
    ge = sum(v for key, v in hist.items() if key >= value)
    return {
        "observed": int(value),
        "n": total,
        "mean": float(sum(k * v for k, v in hist.items()) / total),
        "at_least": ge,
        "p": ge / total,
    }


def stats(c):
    i, j, k = map(int, c)
    return (direction(k - i), k - i, direction(k - i) + direction(j - i) + direction(k - j))


STATS = ("rank", "total", "trend")


def three_arm(counts):
    hist = [Counter({0: 1}) for _ in STATS]
    for row in counts:
        opt = list(map(stats, permutations(row)))
        for j, h in enumerate(hist):
            hist[j] = convolve(h, Counter(s[j] for s in opt))
    assert all(sum(h.values()) == 6 ** len(counts) for h in hist)
    obs = np.sum(list(map(stats, counts)), axis=0)
    return {k: discrete_tail(h, v) for k, v, h in zip(STATS, obs, hist, strict=True)}


def schedules(counts, order, group):
    """Condition on the multiset of complete treatment schedules in each colony."""
    hist = [Counter({0: 1}) for _ in STATS]
    for g in np.unique(group):
        take = group == g
        ix = np.arange(take.sum())
        calendar = counts[take][ix[:, None], np.argsort(order[take], axis=1)]
        arrangements = sorted(set(permutations(tuple(map(tuple, order[take])))))
        experiment = calendar[ix[None, :, None], np.array(arrangements) - 1]
        d1 = experiment[:, :, 1] - experiment[:, :, 0]
        d2 = experiment[:, :, 2] - experiment[:, :, 1]
        d = d1 + d2
        for j, score in enumerate((np.sign(d), d, np.sign(d) + np.sign(d1) + np.sign(d2))):
            hist[j] = convolve(hist[j], Counter(map(int, score.sum(1))))
    obs = np.sum(list(map(stats, counts)), axis=0)
    return {k: discrete_tail(h, v) for k, v, h in zip(STATS, obs, hist, strict=True)}


def order_adjusted(counts, order, group):
    """Descriptive additive fit with site and colony-specific visit effects."""
    n = len(order)
    mod = np.eye(n).repeat(3, axis=0)
    pos = np.eye(3)[order.ravel() - 1, 1:]
    cols = [pos * (group.repeat(3) == g)[:, None] for g in np.unique(group)]
    size = np.tile(np.eye(3)[:, 1:], (n, 1))
    x = np.column_stack([mod, *cols, size])
    if np.linalg.matrix_rank(x) < x.shape[1]:
        return None
    return np.linalg.lstsq(x, counts.ravel(), rcond=None)[0][-2:].tolist()


def distribution(n):
    return {
        "total": int(n.sum()),
        "zeros": int(sum(n == 0)),
        "mean": float(n.mean()),
        "median": float(np.median(n)),
        "max": int(n.max()),
    }


def describe(data):
    def array(name):
        return np.array([[getattr(r, name) for r in trio] for trio in data])

    n = array("count")
    order = array("visit")
    day = array("day")
    scold = array("scold")
    a = np.arange(len(n))
    g = a // 8
    calendar = n[a[:, None], np.argsort(order, axis=1)]
    diff = n[:, 2] - n[:, 0]
    sc_diff = scold[:, 2].astype(int) - scold[:, 0]
    calls = sorted({c for row in data for r in row for c in r.voices})
    assert len(calls) == 21
    included = np.array([bool(row[0].voices & row[2].voices) for row in data])
    raw = [
        {
            "colony": "AB"[i // 8],
            "row": i + 1,
            "recruits": n[i].tolist(),
            "responded": scold[i].tolist(),
            "order": order[i].tolist(),
            "solo_also_in_five": bool(included[i]),
            "interval_days": int(day[i, 2] - day[i, 0]),
        }
        for i in range(len(data))
    ]
    stats_by_site = {}
    for name, ix in [("A", g == 0), ("B", g == 1), ("pooled", g >= 0)]:
        count = n[ix]
        seq = calendar[ix]
        orders = order[ix]
        trials = scold[ix]
        score = {
            "locations": len(count),
            "treatments": [distribution(v) for v in count.T],
            "scold": trials.sum(0).tolist(),
            "scold_change": contrast(sc_diff[ix]),
            "five_first": int(sum(orders[:, 2] < orders[:, 0])),
            "order_counts": [np.bincount(s, minlength=4)[1:].tolist() for s in orders.T],
            "by_order": [distribution(v) for v in seq.T],
            "order_first_last": contrast(seq[:, 0] - seq[:, 2]),
            "arms": {
                f"{2 * j + 1}_over_{2 * i + 1}": contrast(count[:, j] - count[:, i])
                for i, j in combinations(range(3), 2)
            },
            "five_strict_most": int(sum(count[:, 2] > count[:, :2].max(1))),
            "one_strict_least": int(sum(count[:, 0] < count[:, 1:].min(1))),
            "strict_order": int(sum(np.all(np.diff(count, axis=1) > 0, axis=1))),
            "order_fit": order_adjusted(count, orders, g[ix]),
            "pair": paired(count, orders, g[ix]),
            "all": three_arm(count),
            "fixed_schedule": schedules(count, orders, g[ix]),
        }
        stats_by_site[name] = score
    subgroups = {}
    for label, mask in [
        ("solo_present", included),
        ("solo_absent", ~included),
        ("five_earlier", order[:, 2] < order[:, 0]),
        ("one_earlier", order[:, 0] < order[:, 2]),
        ("neither_scold", ~scold[:, 0] & ~scold[:, 2]),
        ("both_scold", scold[:, 0] & scold[:, 2]),
        ("only_five", scold[:, 2] & ~scold[:, 0]),
        ("only_one", scold[:, 0] & ~scold[:, 2]),
    ]:
        subgroups[label] = contrast(diff[mask])
    callers = []
    for c in calls:
        active = np.array([c in row[0].voices | row[2].voices for row in data])
        callers.append(contrast(diff[~active]))
    pooled = stats_by_site["pooled"]
    passes = bool(
        pooled["arms"]["5_over_1"]["rank"] >= 0.70
        and all(stats_by_site[g]["arms"]["5_over_1"]["rank"] > 0.5 for g in "AB")
        and pooled["pair"]["free"]["rank"]["p"] <= 0.05
    )
    return {
        "passes": passes,
        "groups": stats_by_site,
        "records": raw,
        "subgroups": subgroups,
        "leave_site": [contrast(np.delete(diff, i)) for i in a],
        "leave_caller": callers,
        "all_scold": [
            {"yes": distribution(n[:, i][scold[:, i]]), "no": distribution(n[:, i][~scold[:, i]])}
            for i in range(3)
        ],
        "hours": [int(array("hour").min()), int(array("hour").max())],
    }
