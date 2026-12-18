"""Check the secondary level result, including within similar microphone positions."""

from projection import HERE, masks, pairs, sources  # isort: skip

import json

import numpy as np
from marks import signs, strata


def test_level(t, data):
    db = data["loudness"]
    change = db[t.j] - db[t.i]
    wins = 0.5 - 0.5 * np.sign(change)
    out = t.summarize(wins)
    out["db"] = float(t.weights(t.focal) @ change)
    out["day_db"] = float(t.weights(t.day) @ change)
    for k, items in [("bird", out["by_bird"]), ("date", out["by_date"])]:
        u = np.asarray(items) - 0.5
        out["exact_swaps_" + k] = float((signs(len(u)) @ u >= u.sum() - 1e-12).mean())
    return out


def checks(data, values):
    cells = strata(data, values)
    roster = np.unique([r.name for r in cells])
    table = pairs(cells, roster)
    use = masks(data, table)
    use["near_in_time"] = np.abs(data["start"][table.i] - data["start"][table.j]) <= 60_000_000
    # Keep only the first eligible coded call per bird after a 3 s break.
    starts = np.zeros(len(data["stem"]), bool)
    last = {}
    for i in sorted(values):
        s, bird = data["stem"][i], data["name"][i]
        a = data["start"][i]
        starts[i] = a - last.get((s, bird), -4_000_000) >= 3_000_000
        last[s, bird] = a
    use["first_only"] = starts[table.i] & starts[table.j]
    use["near_and_stable"] = use["near_in_time"] & use["channel_and_delay"]
    report = {"all": test_level(table, data)}
    for k, w in use.items():
        report[k] = test_level(table.restrict(w), data) if w.any() else {"pairs": 0}
    return report


if __name__ == "__main__":
    results = checks(*sources())
    for k, r in results.items():
        print(k, r["pairs"], r.get("birds"), r.get("wins"), r.get("db"), r.get("exact_swaps_bird"))
    (HERE / "levels.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
