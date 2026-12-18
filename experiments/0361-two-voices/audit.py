"""Post-plan controls for the same-recording two-clip task."""

import json

import numpy as np
from classify import take
from double import HERE, OUT
from paired_voice import shared
from rooks import SECOND, load
from voice import OUT as SINGLE
from voice import group_data, read


def stand_in(g, part, single, y):
    """Nearest individually labelled sound of the shared bird in the same file."""
    idx = np.full((g.size, len(part["start"])), -1, dtype=int)
    for bird in range(g.size):
        for i in np.flatnonzero((part["names"] == bird).any(1)):
            same = (single["stem"] == part["stem"][i]) & (y == bird)
            dt = np.abs(single["start"] - part["start"][i])
            valid = np.flatnonzero(same & (dt <= 60 * SECOND))
            if len(valid):
                idx[bird, i] = valid[dt[valid].argmin()]
    return idx


def evaluate(g, part, pred, single, y, alone):
    top = pred["voice"].argmax(1)
    mic = part["mic"]
    width = part["end"] - part["start"]
    proxies = stand_in(g, part, single, y)

    def loud(a, i, j, b, c):
        return a == top[i] and a == top[j]

    def strict(a, i, j, b, c):
        return (
            mic[i] == mic[j]
            and g.sex[b] == g.sex[c]
            and max(width[i], width[j]) <= 1.25 * min(width[i], width[j])
        )

    def substitute(a, i, j, b, c):
        return proxies[a, i] >= 0 and proxies[a, j] >= 0 and proxies[a, i] != proxies[a, j]

    def distinct(a, i, j, b, c):
        return abs(part["start"][i] - part["start"][j]) >= 60 * SECOND

    cases = {
        "top_shared": loud,
        "sex_mic_length": strict,
        "over_minute": distinct,
        "top_shared_and_strict": lambda *t: loud(*t) and strict(*t),
        "sex_mic_length_apart": lambda *t: distinct(*t) and strict(*t),
    }
    out = {k: shared(g, part, pred, selector=f) for k, f in cases.items()}
    out["substitution"] = shared(
        g, part, {**pred, "single": alone}, selector=substitute, substitute={"single": proxies}
    )
    # Given that the top vote was right, how often is the second name right as well?
    names = part["names"]
    right = (names == top[:, None]).any(1)
    runner = np.argsort(-pred["voice"], axis=1)[:, 1]
    out["one_more"] = {
        "top_correct": int(right.sum()),
        "second_too": int((right & (names == runner[:, None]).any(1)).sum()),
        "n": len(right),
    }
    return out


def main():
    solo = read()
    _, groups = load()
    with np.load(OUT / "features.npz", allow_pickle=False) as z:
        raw = dict(z)
    results = {}
    for year in (2020, 2022):
        with np.load(OUT / f"pred-{year}.npz", allow_pickle=False) as z:
            pred = {k: z[k] for k in z if k != "covered"}
        with np.load(SINGLE / f"scores-{year}.npz", allow_pickle=False) as z:
            alone = z["all"]
        g = groups[year]
        part = take(raw, year)
        source, y = group_data(solo, g, year)
        assert len(alone) == len(y)
        r = evaluate(g, part, pred, source, y, alone)
        for k, v in r.items():
            print(
                year,
                k,
                v
                if "voice" not in v
                else (
                    v["comparisons"],
                    v["focals"],
                    v["clips"],
                    *(round(v[m], 3) for m in ["voice", "duration", "level", "background"]),
                    v.get("single"),
                ),
            )
        results[str(year)] = r
    (HERE / "audit.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
