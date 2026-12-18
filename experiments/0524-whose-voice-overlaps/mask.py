"""Generate a local per-event exclusion manifest. Never mutate annotations."""

import csv

import collisions as co


def entry(r, marks):
    event = co.ident(r)
    durations = [co.intersection(event, x) for x in marks[event[0]] if x[1] != event[1]]
    nearest = max(durations, default=None)
    return {
        "id": r["id"],
        "max_intersection_or_negative_gap_ms": "" if nearest is None else f"{1000 * nearest:.6f}",
        "shares_20ms": int(nearest is not None and nearest >= 0.02),
        "positive_intersection": int(nearest is not None and nearest > 0),
        "clear_10ms": int(nearest is None or nearest < -0.01),
    }


def write():
    out = co.ROOT.parent.parent / "experiments" / co.HERE.name
    out.mkdir(parents=True, exist_ok=True)
    with co.Run("0524 Interval exclusion list", ["export"]).stage("export") as st:
        a, b = co.tables()
        marks = co.index(a, b)
        with (out / "main.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(entry(a[0], marks)))
            w.writeheader()
            for i, r in enumerate(a, 1):
                w.writerow(entry(r, marks))
                if i % 2000 == 0 or i == len(a):
                    st.update(i, len(a))
    return out / "main.csv"


if __name__ == "__main__":
    print(write())
