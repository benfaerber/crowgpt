"""Turn anonymous probabilities into evidence for each roster edge."""

from candidates import SECOND, archive, dest, np, read_single  # isort: skip

from assignments import assign
from choruses import group_graph
from rooks import by_day, score
from voice import counts


def highest(table):
    event, p = table["event"], table["weight"]
    assert (np.diff(event) >= 0).all()
    peak = np.zeros(len(event))
    # Sorted in increasing proposal order, stable at ties.
    first = np.r_[0, np.flatnonzero(np.diff(event)) + 1]
    ids = np.lexsort((np.arange(len(p)), -p, event))[first]
    peak[ids] = 1
    return peak.astype(bool)


def precision(table, true):
    event, p = table["event"], table["weight"]
    selected = highest(table)
    n = int(selected.sum())
    assert n == len(set(event))
    return {
        "proposals": n,
        "with_true_assignment": int(true.sum()),
        "top_correct": int(true[selected].sum()),
        "precision": float(true[selected].mean()),
        "mass": float(p.sum()),
        "matched_mass": float(p[true].sum()),
        "matched_fraction": float(p[true].sum() / p.sum()),
        "reliable": int((p >= 0.5).sum()),
        "reliable_correct": int(true[p >= 0.5].sum()),
    }


def make(g, days, sets, right, mode):
    """Directions distinguish assignments. Sum weights on unordered edges."""
    out = np.zeros((len(days), 2, g.size, g.size))
    for branch, table in sets.items():
        if (mode == "separate" and branch == "overlap") or (mode == "groups" and branch != "overlap"):
            continue
        i, j = table["first"], table["second"]
        ti = np.array([days.index(s[:8]) for s in table["stem"]])
        mass = table["weight"].copy()
        if mode == "top":
            mass[~highest(table)] = 0
        if branch in ("single", "overlap"):
            np.add.at(out[:, 0], (ti, i, i), mass)
            if branch == "overlap":
                np.add.at(out[:, 0], (ti, j, j), mass)
        if branch != "single":
            if mode in ("correct", "errors"):
                mass[right[branch] != (mode == "correct")] = 0
            assert np.all(i != j)
            np.add.at(out[:, 1], (ti, i, j), mass)
            np.add.at(out[:, 1], (ti, j, i), mass)
    return out


def baseline(batch, g, y, days):
    raw = read_single(batch, y)
    calls = raw["voice"].argmax(1)
    pairs = raw["pairs"][:, raw["switch"] >= 0.5]
    date = np.array([s[:8] for s in raw["stem"]])
    assert (pairs[2] <= SECOND).all()
    return np.stack([counts(g, pairs, calls, date == d)[:2] for d in days])


def labels(g, files, days):
    separate = by_day(g, files)
    group = np.stack(
        [group_graph(g, {s: ev for s, ev in files.items() if s[:8] == day}) for day in days]
    )
    return (separate + group)[:, :2]


def matrices(batch, g, y, files):
    selected = {s: files[s] for s in batch.stems if s.startswith(str(y))}
    days = sorted({s[:8] for s in selected})
    sets = {k: archive(dest(batch) / f"{k}-{y}.npz") for k in ("single", "change", "overlap")}
    right = assign(batch, y, sets, selected, g.names)
    details = {k: precision(t, right[k]) for k, t in sets.items()}
    names = ("combined", "separate", "groups", "top", "correct", "errors")
    out = {k: make(g, days, sets, right, k) for k in names}
    out["baseline"] = baseline(batch, g, y, days)
    out["reference"] = labels(g, selected, days)
    np.testing.assert_allclose(out["combined"], out["separate"] + out["groups"])
    np.testing.assert_allclose(out["combined"][:, 1], out["correct"][:, 1] + out["errors"][:, 1])
    return details, out


def normalize(total):
    activity = total[..., 0, :, :].diagonal(axis1=-2, axis2=-1)
    den = np.sqrt(np.maximum(activity[..., None, :] * activity[..., :, None], 1))
    return total[..., 1, :, :] / den


def concordance(actual, pred):
    ranks = []
    for i in range(len(actual)):
        a, b = np.triu_indices(len(actual), k=1)
        use = (a != i) & (b != i) & (actual[i, a] != actual[i, b])
        if not np.any(use):
            continue
        ref = np.sign((actual[i, a] - actual[i, b])[use])
        candidate = np.sign((pred[i, a] - pred[i, b])[use])
        ranks.append(0.5 + 0.5 * (ref * candidate).mean())
    return float(np.mean(ranks)), len(ranks)


def first(g, x, order=None):
    """One point for each partnered bird with a unique mate in first place."""
    choices = x.copy()
    index = np.arange(g.size)
    choices[..., index, index] = -np.inf
    best = choices.argmax(-1)
    unique = (choices == choices.max(axis=-1, keepdims=True)).sum(-1) == 1
    if order is None:
        return sum(unique[..., i] & np.isin(best[..., i], mates) for i, mates in g.partners.items())
    assert x.ndim == 2
    return sum(
        unique[order[:, i]] & (best[order[:, i], None] == order[:, mates]).any(axis=1)
        for i, mates in g.partners.items()
    )


def summary(g, matrices, reference):
    x = normalize(matrices.sum(0))
    agreement, n = concordance(reference, x)
    return {
        "first": int(first(g, x)),
        "rank": float(score(g, x)),
        "ordering": agreement,
        "birds_with_comparisons": n,
        "link_mass": float(matrices[:, 1].sum() / 2),
    }


def redraw(matrices, n):
    return normalize((n @ matrices.reshape(len(matrices), -1)).reshape(len(n), *matrices.shape[1:]))


def compare(g, matrices, rng):
    full = matrices["combined"]
    previous = matrices["baseline"]
    n = len(full)
    count = rng.multinomial(n, np.full(n, 1 / n), size=20000)
    omit = np.ones((n, n)) - np.eye(n)
    x = normalize(full.sum(0))
    reference = normalize(matrices["reference"].sum(0))
    scores = {k: summary(g, m, reference) for k, m in matrices.items()}
    scores["leave_one_out"] = first(g, redraw(full, omit)).tolist()
    return (
        scores,
        first(g, x, g.relabel(rng, 99999)),
        first(g, redraw(full, count)),
        first(g, redraw(previous, count)),
    )
