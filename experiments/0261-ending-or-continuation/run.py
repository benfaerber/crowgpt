"""Transfer ending forecasts between independent sets of manual annotations."""

import numpy as np
from forecast import (
    HERE,
    Run,
    by,
    cases,
    cohort,
    compare,
    inputs,
    matches,
    save,
    sequences,
    trains,
)


def main():
    train = trains()
    test = cohort(sequences())
    a, b = cases(train), cases(test)
    # The score must be identical if the current and all later calls are censored.
    for r, v in zip([r for r in train if r["n"] >= 3], a, strict=True):
        data = inputs(r["on"][:3], r["off"][:2])
        assert abs(data["change"] - data["gap_change"] - data["width_change"]) < 1e-7
        assert all(np.isclose(v[k], x) for k, x in data.items())
    with Run("0261 Predicting a last call", ["fit"]).stage("fit") as s:
        z = {"primary": compare(a, b, True, True)}
        print(
            "primary",
            z["primary"]["change"]["over_time"],
            z["primary"]["passes"],
            flush=True,
        )
        s.update(1, 7)
        z["opposite"] = compare(b, a, True)
        s.update(2, 7)
        u, v = [cases(g) for _, g in sorted(by(train, "population").items())]
        z["population"] = [compare(u, v), compare(v, u)]
        s.update(3, 7)
        z["fourth"] = compare(cases(train, 4), cases(test, 4))
        z["fifth"] = compare(cases(train, 5), cases(test, 5))
        z["guaranteed"] = compare(cases(train, ahead=1), cases(test, ahead=1))
        s.update(4, 7)
        z["reverse_time"] = compare(
            cases(train, reverse=True), cases(test, reverse=True)
        )
        z["tight"] = compare(
            [r for r in a if r["longest"] <= 750], [r for r in b if r["longest"] <= 750]
        )
        z["all"] = compare(a, cases(sequences()))
        s.update(5, 7)
        z["matching"] = {
            k: matches(a, key=k) for k in ["gap_change", "width_change", "width"]
        }
        z["longer_matches"] = {k: matches(cases(train, int(k))) for k in ["4", "5"]}
        s.update(6, 7)
        z["collections"] = [
            compare(a, cases(g)) for _, g in sorted(by(test, "group").items())
        ]
        s.update(7, 7)
    save(HERE / "results.json", z)


if __name__ == "__main__":
    main()
