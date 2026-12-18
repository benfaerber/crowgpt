"""Use event identities alone to train and audit nomination scores."""

from candidates import SECOND, archive, np, read_single  # isort: skip

from choruses import participants
from match_calls import check
from rooks import Group


def match_groups(g, files, data):
    """As in 0369, strongest nomination first. Accept only short two-name marks."""
    truth = {}
    for s, marks in files.items():
        times = []
        for m in marks:
            if m.end - m.start <= SECOND and len(names := participants(g, m)) == 2:
                times.append((m.start, m.end, names))
        truth[s] = times
    ranking = data["peak"] * np.prod(np.sort(data["mixed"], axis=1)[:, -2:], axis=1)
    matches = np.full((len(ranking), 2), -1)
    used = set()
    for i in np.argsort(-ranking, kind="stable"):
        s, a, b = (data[k][i] for k in ("stem", "start", "end"))
        choices = []
        for j, (u, v, participants_) in enumerate(truth[s]):
            if (s, j) in used or abs(u - a) > 150000:
                continue
            common = min(v, b) - max(u, a)
            outer = max(v, b) - min(u, a)
            if 2 * common >= outer:
                choices.append((-common / outer, u, j))
        if choices:
            _, _, k = min(choices)
            used.add((s, k))
            matches[i] = truth[s][k][2]
    return matches


def assign(batch, y, sets, files, roster):
    # No need to consult sex or social units to score any clip.
    g = Group(roster, (), ())
    pool = {s: files[s] for s in batch.stems if s.startswith(str(y))}
    part = read_single(batch, y)
    _, ids, when = check(g, pool, part)
    i, j, _ = part["pairs"]
    change = (ids[i] >= 0) & (ids[j] >= 0) & (ids[i] != ids[j]) & (np.abs(when[i] - when[j]) <= SECOND)
    names = np.column_stack([ids[i], ids[j]])
    names[~change] = -1
    two = archive(batch.dest / f"blind-{y}.npz")
    overlapping = match_groups(g, pool, two)
    targets = {
        "single": np.column_stack([ids, np.full(len(ids), -1)]),
        "change": names,
        "overlap": overlapping,
    }
    out = {}
    for mode, candidates in sets.items():
        event = candidates["event"]
        key = targets[mode][event]
        if mode == "overlap":
            stem = two["stem"]
        else:
            stem = part["stem"] if mode == "single" else part["stem"][i]
        np.testing.assert_array_equal(stem[event], candidates["stem"])
        out[mode] = (key[:, 0] == candidates["first"]) & (key[:, 1] == candidates["second"])
        assert np.all(np.bincount(event[out[mode]]) <= 1)
    return out
