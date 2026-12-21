"""Test once on other individuals. Diagnostics are descriptive."""

from direction import HERE, inventory, prepared, save, score, switches, trains


def analyze(population):
    h = trains(population=population, keep_issues=True)
    raw = switches(h)
    g = prepared(raw)
    result = {"audit": inventory(raw), "primary": score(g, primary=True)}
    print(
        population,
        {k: w for k, w in result["primary"].items() if k != "detail"},
        flush=True,
    )
    result["diagnostics"] = {
        "complete_files": score(prepared(switches(h, strict=True))),
        "minimum_two_dates": score(g, min_days=2),
        "minimum_five_dates": score(g, min_days=5),
        "two_birds": score([r for r in g if r["pair_only"]]),
        "no_abutting": score([r for r in g if r["gap"] > 1e-6]),
        "over_100ms": score([r for r in g if r["gap"] > 0.1]),
        "ten_seconds": score([r for r in g if r["gap"] <= 10]),
        "thirty_seconds": score([r for r in g if r["gap"] <= 30]),
        "only_multi": score([r for r in g if min(r["pre"]["n"], r["post"]["n"]) > 1]),
        "matched_length_width": score(g, matched=True),
    } | {
        k: score(g, k)
        for k in [
            "short",
            "second",
            "log_speed",
            "active",
            "decay_3",
            "rates",
            "adjusted",
        ]
    }
    return result


if __name__ == "__main__":
    save(
        HERE / "results.json",
        {"development": analyze("austria"), "test": analyze("spain")},
    )
