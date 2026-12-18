import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0385-voices-in-time")]
from scenes import STEP, np  # isort: skip


from candidates import SECOND, archive, dest, read_single
from moments import peaks, read_track

WINDOWS = (
    (100000, SECOND),
    (2 * SECOND, 12 * SECOND),
    (12 * SECOND, 60 * SECOND),
    (60 * SECOND, 300 * SECOND),
)
TIMES = ("sound", "short", "seconds", "minute", "minutes")
ORIGINS = ("marked", "heard", "peaks")
COUNT = 10000


def forecast(t, lag, weights):
    """Sum joint weights on unordered pairs for the half-open lag range (lo, hi]."""
    a, b = lag
    left = np.searchsorted(t, t + a, side="right")
    right = np.searchsorted(t, t + b, side="right")
    cumulative = np.vstack((np.zeros(weights.shape[1]), weights.cumsum(0)))
    matrix = weights.T @ (cumulative[right] - cumulative[left])
    return matrix + matrix.T


def chance(lag, length):
    a, b = lag
    if not 0 <= a < b or length <= 0:
        raise ValueError("invalid lag or length")
    return max(0, 1 - a / length) ** 2 - max(0, 1 - b / length) ** 2


def clocks(t, x, length):
    order = np.argsort(t, kind="stable")
    t = t[order].astype(np.int64)
    x = x[order].astype(float)
    assert (t >= 0).all() and (t <= length + STEP).all()
    n = x.sum(0)
    shared = x.T @ x
    distinct = np.outer(n, n) - shared
    raw = np.stack([forecast(t, w, x) for w in WINDOWS])
    centred = np.stack([r - distinct * chance(w, length) for r, w in zip(raw, WINDOWS, strict=True)])
    return np.stack([np.diag(n), shared, *raw, *centred])


def marked(g, marks):
    s = [(m.start, g.names.index(m.name)) for m in marks if m.call and m.name in g.names]
    return np.array([a for a, _ in s], np.int64), np.eye(g.size)[[i for _, i in s]]


def heard(batch, y, g):
    solo = read_single(batch, y)
    table = archive(dest(batch) / f"single-{y}.npz")
    x = np.zeros((len(solo["start"]), g.size))
    event = table["event"]
    assert (table["stem"] == solo["stem"][event]).all()
    x[event, table["first"]] = table["weight"]
    np.testing.assert_allclose(x.sum(), table["weight"].sum(), rtol=1e-5)
    for s in np.unique(solo["stem"]):
        mask = solo["stem"] == s
        yield str(s), (solo["start"][mask], x[mask])


def concurrent(track):
    x = peaks(track)
    hot = x.max(axis=1)
    busy = np.zeros(len(hot), bool)
    keep = np.zeros_like(busy)
    cut = 100000 // STEP
    for i in np.argsort(-hot, kind="stable"):
        if not hot[i]:
            break
        if busy[i]:
            continue
        keep[i] = True
        busy[max(i - cut, 0) : i + cut + 1] = True
    return np.flatnonzero(keep) * STEP + STEP // 2, x[keep]


def strongest(x):
    keep = x.argmax(1)
    return x * (keep[:, None] == np.arange(x.shape[1]))


def matrices(batch, y, g, files, length, callback):
    selected = sorted(s for s in batch.stems if s.startswith(str(y)))
    days = sorted({s[:8] for s in selected})
    out = {o: np.zeros((len(days), 10, g.size, g.size)) for o in (*ORIGINS, "heard_best", "peaks_best")}
    counts = {k: 0 for k in ORIGINS}
    single = dict(heard(batch, y, g))
    for j, s in enumerate(selected):
        inputs = {
            "marked": marked(g, files[s]),
            "heard": single.get(s, (np.zeros(0, int), np.zeros((0, g.size)))),
            "peaks": concurrent(read_track(batch, "random", s)),
        }
        for key, (t, x) in inputs.items():
            counts[key] += len(t)
            i = days.index(s[:8])
            out[key][i] += clocks(t, x, length[s])
            if key != "marked":
                out[key + "_best"][i] += clocks(t, strongest(x), length[s])
        callback(j + 1, len(selected) + 1)
    assert not out["marked"][:, 1].sum() - out["marked"][:, 0].sum()
    return out, counts


def normalize(matrices):
    n = np.diagonal(matrices[..., 0, :, :], axis1=-2, axis2=-1)
    geom = np.sqrt(n[..., None, :] * n[..., :, None])
    geom = np.where(geom > 0, geom, 1)
    return matrices[..., 1:, :, :] / geom[..., None, :, :]
