"""Randomize by date or within session with all overlapping training folds refitted."""

import numpy as np
from matched import differences, estimate, ridge_matrix, rows


def pvalue(x, observed):
    return float((1 + (x >= observed - 1e-12).sum()) / (len(x) + 1))


def ci(a):
    return np.quantile(a, [0.025, 0.975]).tolist()


def fixed_days(days, values, draws):
    keep = np.isfinite(values)
    n = draws[:, days[keep]]
    ok = n.sum(1) > 0
    return (n[ok] @ values[keep]) / n[ok].sum(1)


def signs_map(d, x, delta, folds):
    """Flipping departures and stays negates each group difference with unchanged Gram."""
    response = np.zeros((len(x), 1 + d["day"].max()))
    for f in folds:
        v = delta[f.train]
        day = np.eye(response.shape[1])[d["day"][f.train]]
        weights = np.linalg.solve(ridge_matrix(v), v.T @ day)
        response[f.examples] = x[f.examples] @ weights
    return response


def shuffled(rng, index, y, n):
    """Independently reassign the original numbers of stays and departures in each group."""
    z = np.empty((n, len(y)), bool)
    for ids in index:
        z[:, ids] = y[ids][rng.random((n, len(ids))).argsort(1)]
    return z


class Evaluation:
    """Vectorized within-group concordance for any orientation of the labels."""

    def __init__(self, d, x, folds):
        self.x = x
        self.d = d
        self.folds = folds
        self.index = rows(d)
        self.y = d["leave"][None, :]
        diff, ok = differences(x, self.index, self.y)
        assert np.all(ok) and np.isfinite(x).all()
        assert np.array_equal(np.sort(np.concatenate([f.examples for f in folds])), np.arange(len(x)))
        self.delta = diff[0]
        self.signmap = signs_map(d, x, self.delta, folds)
        a, b = [], []
        for ids in self.index:
            u, v = np.triu_indices(len(ids), k=1)
            a.extend(ids[u])
            b.extend(ids[v])
        self.a, self.b = np.asarray(a), np.asarray(b)
        self.g = d["group"][self.a]
        valid = d["leave"][self.a] != d["leave"][self.b]
        self.scales = 1 / np.bincount(self.g[valid])[self.g]
        self.date = d["day"]
        self.days = int(self.date.max()) + 1

    def statistic(self, p, y=None, weights=None):
        if y is None:
            y = self.y
        diff = np.sign(p[:, self.a] - p[:, self.b])
        direction = y[:, self.a].astype(np.int8) - y[:, self.b].astype(np.int8)
        scores = diff * direction * self.scales
        if weights is None:
            return 0.5 + 0.5 * scores.sum(1) / len(self.index)
        return 0.5 + 0.5 * (scores * weights[:, self.g]).sum(1) / weights.sum(1)

    def sign_change(self, sign):
        p = sign @ self.signmap.T
        new_orientation = sign[:, self.date[self.d["group"]]]
        return self.statistic(p * new_orientation)

    def within(self, y):
        change, good = differences(self.x, self.index, y)
        assert good.all()
        p = np.empty((len(y), len(self.x)))
        for f in self.folds:
            beta = estimate(change[:, f.train])
            p[:, f.examples] = beta @ self.x[f.examples].T
        return self.statistic(p, y)

    def resample(self, draws):
        weight = draws[:, self.date]
        p = np.empty((len(draws), len(self.x)))
        for f in self.folds:
            beta = estimate(self.delta[f.train], weight[:, f.train])
            p[:, f.examples] = beta @ self.x[f.examples].T
        return self.statistic(p, weights=weight)


def simulate(ev, label, n, rng, progress):
    values = []
    for i in range(0, n, 64):
        b = min(n - i, 64)
        if label == "sign":
            z = rng.choice([-1.0, 1.0], size=(b, ev.days))
            values.append(ev.sign_change(z))
        elif label == "shuffle":
            z = shuffled(rng, ev.index, ev.y[0], b)
            values.append(ev.within(z))
        elif label == "refit":
            z = rng.multinomial(ev.days, np.full(ev.days, 1 / ev.days), b)
            values.append(ev.resample(z))
        else:
            raise ValueError(label)
        progress(i + b, n)
    return np.concatenate(values)
