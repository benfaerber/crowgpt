"""Descriptive forecasts and stress tests, after seeing the quick switches."""

from replay import (
    HERE,
    by,
    codes,
    eligible,
    forecasts,
    prepared,
    replace,
    report,
    save,
    score,
    switches,
    trains,
)
from shuffling import null, verify

# isort: split
from subjects import Run


def stress(g):
    d = by(g, "date")
    a = by(g, "pair")

    def drop(field, values):
        z = []
        for k in values:
            s = score(
                [
                    r
                    for r in g
                    if (r[field] != k if field != "bird" else k not in r["pair"])
                ]
            )
            if "statistic" in s:
                z.append(s["statistic"])
        return [min(z), max(z)] if z else None

    return {
        "date": drop("date", d),
        "bird": drop("bird", {x for p in a for x in p}),
        "pair": drop("pair", a),
    }


def summarize(g, extended=False):
    v = eligible(g)
    return {
        "statistic": score(g, primary=True),
        "held_out": report(forecasts(v), extended),
        "earlier": report(forecasts(v, forward=True), extended),
        "two_earlier": report(forecasts(v, forward=True, min_train=2)),
        "month_apart": report(forecasts(v, window=30)) if extended else None,
    }


def main():
    h = trains(population="spain", keep_issues=True)
    m = codes()
    g = prepared(switches(h))
    o = {"verification": verify()}
    with Run("0262 Check direction forecasts", ["sensitivity"]).stage(
        "sensitivity"
    ) as stage:
        o["original"] = summarize(g, True)
        o["stress"] = stress(g)
        stage.update(1, 6)
        o["shuffle"] = null(eligible(g))
        stage.update(2, 6)
        for i, k in enumerate(["clean", "embedded", "month"]):
            w = replace(g, m, "day" if k == "month" else k, month=k == "month")
            o[k] = summarize(w)
            stage.update(3 + i, 6)
        o["strict"] = summarize(prepared(switches(h, strict=True)))
        o["minimum_gap"] = summarize([r for r in g if r["gap"] > 0.1])
        o["only_multi"] = summarize(
            [r for r in g if min(r["pre"]["n"], r["post"]["n"]) >= 2]
        )
        o["no_warnings"] = summarize(
            [
                r
                for r in g
                if not any("warning" in s["issues"] for s in by(h, "file")[r["file"]])
            ]
        )
        o["small_population"] = summarize(
            prepared(switches(trains(population="austria", keep_issues=True)))
        )
        o["direction_estimate"] = report(forecasts(eligible(g), False), True)["quick"]
        stage.update(6, 6)
    print(o["verification"], o["shuffle"], o["stress"], o["direction_estimate"])
    save(HERE / "results.json", o)


if __name__ == "__main__":
    main()
