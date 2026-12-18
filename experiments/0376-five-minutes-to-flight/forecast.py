"""Separate matched contrasts from the thresholds that could issue an alarm."""

from collections import defaultdict
from itertools import product

import numpy as np


def sign_test(values):
    centered = np.asarray(values) - 0.5
    signs = np.asarray(list(product((-1, 1), repeat=len(values))))
    n = len(signs)
    return {
        "assignments": n,
        "minimum": 1 / n,
        "p": float(np.mean(signs @ centered >= centered.sum() - 1e-12)),
    }


def comparison(ticks, lead, delay, key, rng, rain=False, check=False, width=5):
    parts = defaultdict(lambda: defaultdict(list))
    sites = {}
    dates = set()
    margin = []
    for a in ticks:
        if not lead <= a.lead < lead + width:
            continue
        for b in ticks:
            if b.lead < delay or a.clock != b.clock or a.roost != b.roost:
                continue
            assert a.day != b.day
            if rain and a.rain != b.rain:
                continue
            if check and not (a.intact and b.intact):
                continue
            dif = getattr(a, key) - getattr(b, key)
            win = 0.5 + 0.5 * np.sign(dif)
            parts[a.roost][a.day].append(win)
            dates.update([a.day, b.day])
            margin.append((win, dif))
            sites[a.roost] = a.site
    if not margin:
        return {"comparisons": 0}
    series = {
        s: {
            "rate": float(np.mean([np.mean(values) for values in q.values()])),
            "cases": len(q),
            "comparisons": sum(map(len, q.values())),
        }
        for s, q in parts.items()
    }
    together = defaultdict(list)
    for name, row in series.items():
        together[sites[name]].append(row["rate"])
    values = np.array([np.mean(a) for a in together.values()])
    n = np.array([len(a) for a in together.values()])
    # A site can contain two non-comparable series. They move as a unit in all draws.
    w = rng.multinomial(len(values), np.ones(len(values)) / len(values), size=20000) * n
    ci = np.quantile((w @ values) / w.sum(1), [0.025, 0.975]).tolist()
    wins, delta = zip(*margin, strict=True)
    rate = float(np.average(values, weights=n))
    return {
        "comparisons": len(margin),
        "mornings": len(dates),
        "cases": sum(r["cases"] for r in series.values()),
        "wins": sum(int(v == 1) for v in wins),
        "ties": sum(int(v == 0.5) for v in wins),
        "median_raw_difference": float(np.median(delta)),
        "rate": rate,
        "series": series,
        "sites": len(values),
        "ci": ci,
        "omit_site": {
            s: float(np.mean([v["rate"] for k, v in series.items() if sites[k] != s])) for s in together
        }
        if len(values) > 1
        else {},
        "descriptive": bool(rate >= 0.7 and len(n) >= 4 and (values >= 0.5).all()),
        **sign_test(0.5 + n * (values - 0.5)),
    }


def threshold(x, y):
    """Higher is earlier to fly for all three candidates including the solar clock."""
    a, b = x[y], x[~y]
    assert len(a) and len(b)
    cut = np.r_[np.nextafter(x.max(), np.inf), np.unique(x)[::-1]]
    n = (a[:, None] >= cut).sum(0) * len(b) + (b[:, None] < cut).sum(0) * len(a)
    return float(cut[n.argmax()])


def performance(ticks, positive):
    outcome = np.array([t.lead <= 6 for t in ticks])
    tp = int((outcome & positive).sum())
    fp = int((~outcome & positive).sum())
    fn = int((outcome & ~positive).sum())
    tn = int((~outcome & ~positive).sum())
    early = right = miss = silent = 0
    leads = []
    for d in sorted({v.day for v in ticks}):
        all_ticks = [t for t in ticks if t.day == d]
        signals = [t.lead for t, p in zip(ticks, positive, strict=True) if t.day == d and p]
        if not any(t.lead <= 6 for t in all_ticks):
            silent += 1
            continue
        if not signals:
            miss += 1
        else:
            leads.append(max(signals))
            if max(signals) <= 6:
                right += 1
            else:
                early += 1
    return {
        "tp": tp,
        "fn": fn,
        "fp": fp,
        "tn": tn,
        "sensitivity": tp / (tp + fn),
        "specificity": tn / (tn + fp),
        "precision": tp / (tp + fp) if tp + fp else None,
        "balanced": 0.5 * (tp / (tp + fn) + tn / (tn + fp)),
        "first_alert": {
            "on_time": right,
            "too_early": early,
            "no_alarm": miss,
            "no_case_tick": silent,
            "median_minutes": float(np.median(leads)) if leads else None,
        },
    }


def alarms(ticks, key):
    sites = np.array([v.site for v in ticks])
    x = np.array([getattr(t, key) for t in ticks], float)
    y = np.array([t.lead <= 6 for t in ticks])
    positive = np.zeros(len(ticks), bool)
    result = {}
    for s in sorted(set(sites)):
        test = sites == s
        limit = threshold(x[~test], y[~test])
        positive[test] = x[test] >= limit
        result[s] = {
            "threshold": limit,
            **performance([t for t in ticks if t.site == s], positive[test]),
        }
    return {"pooled": performance(ticks, positive), "by_site": result}
