"""Attach answers after constructing candidates and measure complete recoveries."""

from confidence import SECOND, decile, join  # isort: skip

from collections import Counter

import numpy as np
from assess import rate
from match_calls import check, failure
from rooks import by_day
from sklearn.metrics import average_precision_score


def labeled(g, files, part, raw, view):
    """Build separate arrays of human answers and daily reference counts."""
    _, true, when = check(g, files, part)
    a, b, _ = raw["pairs"]
    matched = (true[a] >= 0) & (true[b] >= 0) & (abs(when[a] - when[b]) <= SECOND)
    change = matched & (true[a] != true[b])
    mate = np.zeros((g.size, g.size), bool)
    for bird, names in g.partners.items():
        mate[bird, list(names)] = True
    ref_mate = change & mate[true[a], true[b]]
    ii = view["indices"]
    i, j, _ = view["pairs"].T
    assert np.array_equal(i, a[ii]) and np.array_equal(j, b[ii])
    names = view["names"]
    truth = np.column_stack([true[i], true[j]])
    right = change[ii] & (truth == names).all(1)
    issue = {}
    for k in np.unique(np.r_[i, j]):
        if true[k] < 0:
            issue[k] = failure(part["start"][k], part["end"][k], files[part["stem"][k]])
    errors = np.array(
        [
            " / ".join(sorted(issue[k] for k in (l, r) if k in issue)) or "outside_window"
            for l, r in zip(i, j)
        ]
    )
    keys = {
        "issue": errors,
        "right": right,
        "matched": matched[ii],
        "genuine": change[ii],
        "true_mate": ref_mate[ii],
        "called_mate": mate[names[:, 0], names[:, 1]],
    }
    assert (keys["true_mate"][right] == keys["called_mate"][right]).all()
    daily = {}
    for d, m in zip(sorted({s[:8] for s in files}), by_day(g, files), strict=True):
        these = part["date"][a] == d
        daily[d] = np.array(
            [m[1].sum() // 2, m[1][mate].sum() // 2, change[these].sum(), ref_mate[these].sum()]
        )
        assert np.all(daily[d][:2] >= daily[d][2:])
    return keys, daily


def training(raw_inputs, files, groups, stems=None):
    parts, refs = [], {}
    for year, part, raw, t in raw_inputs:
        pool = stems if stems is not None else np.unique(part["stem"])
        f = {s: files[year][s] for s in pool if int(s[:4]) == year}
        keys, d = labeled(groups[year], f, part, raw, t)
        parts.append({**t, **keys})
        refs.update(d)
    return join(parts), refs


def summarize(view, mask, ref):
    n, m, hits, mate_hits = map(int, ref)
    right = view["right"]
    mates = view["called_mate"]
    accepted = int(mask.sum())
    ok = int((mask & right).sum())
    seek = int((mask & mates).sum())
    ok_m = int((mask & mates & right).sum())
    genuine = int((mask & view["genuine"]).sum())
    return {
        "ref": n,
        "ref_mate": m,
        "detected": hits,
        "detected_mate": mate_hits,
        "accepted": accepted,
        "genuine": genuine,
        "same_bird": int((mask & view["matched"]).sum()) - genuine,
        "off_target": int((mask & ~view["matched"]).sum()),
        "off_target_types": dict(Counter(view["issue"][mask & ~view["matched"]].tolist())),
        "both_right": ok,
        "precision": rate(ok, accepted),
        "recall": rate(ok, n),
        "nominated_mates": seek,
        "both_right_mate": ok_m,
        "precision_mate": rate(ok_m, seek),
        "recall_mate": rate(ok_m, m),
        "dates_with_output": len(set(view["date"][mask])),
        "dates_with_a_hit": len(set(view["date"][mask & right])),
        "files_with_a_hit": len(set(view["stem"][mask & right])),
    }


def ap(view, p):
    return float(average_precision_score(view["right"], p)) if view["right"].any() else None


def uncertainty(rows, days, rng):
    a = np.array(
        [
            [
                v["ref"],
                v["accepted"],
                v["both_right"],
                v["ref_mate"],
                v["nominated_mates"],
                v["both_right_mate"],
            ]
            for v in rows
        ]
    )
    totals = np.zeros((20000, a.shape[1]))
    for year in sorted({d[:4] for d in days}):
        b = a[[d[:4] == year for d in days]]
        totals += rng.multinomial(len(b), np.ones(len(b)) / len(b), size=len(totals)) @ b
    out = {}
    for k, x, y in [
        ("precision", 2, 1),
        ("recall", 2, 0),
        ("precision_mate", 5, 4),
        ("recall_mate", 5, 3),
    ]:
        good = totals[:, y] > 0
        out[k] = {
            "valid": int(good.sum()),
            "ci": np.quantile(totals[good, x] / totals[good, y], [0.025, 0.975]).tolist()
            if good.any()
            else None,
        }
    return out


def metrics(view, refs, rng):
    p = view["quality"]
    q = view["simple"]
    dates = view["date"]
    assert set(dates) <= set(refs)
    masks = {
        "all": np.ones(len(p), bool),
        "switch": view["switch"] >= 0.5,
        "primary": p >= 0.5,
        "strict": p >= 0.8,
        "decile": decile(p, dates),
        "simple_threshold": q >= 0.5,
        "simple_decile": decile(q, dates),
    }
    mask = masks["primary"]
    days = sorted(refs)
    records = [summarize(view, mask & (dates == d), refs[d]) for d in days]
    out = {k: summarize(view, m, sum(refs.values())) for k, m in masks.items()}
    out.update(
        {
            "dates": len(days),
            "ap": ap(view, p),
            "simple_ap": ap(view, q),
            "daily": records,
            "interval": uncertainty(records, days, rng),
        }
    )
    out["lead"] = (out["primary"]["precision"] or 0) > 0.5 and (out["primary"]["recall"] or 0) >= 0.05
    return out


def evaluate(view, refs, seed=357):
    rng = np.random.default_rng(seed)
    result = {}
    for k in ("2020", "2022", "pooled"):
        subset = [d for d in refs if d.startswith(k) or k == "pooled"]
        keep = np.isin(view["date"], subset)
        data = {z: t[keep] for z, t in view.items()}
        row = metrics(data, {d: refs[d] for d in subset}, rng)
        result[k] = row
        print(k, round(row["ap"] or 0, 4), round(row["simple_ap"] or 0, 4), row["primary"])
    return result
