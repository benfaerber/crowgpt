"""Compare ending probabilities on recordists excluded from training."""

import json

import numpy as np
from measure import Run, measure, save
from models import fit, report, uncertainty
from prefix import HERE, HZ, OUT, PRIOR, by, candidates, clock, read_native


def join():
    base = json.loads((OUT / "prefix.json").read_text())
    folds = {x: i % 6 for i, x in enumerate(sorted(by(base, "who")))}
    aligned = {f["file"]: f for f in json.loads((PRIOR / "aligned.json").read_text())}
    rows = []
    for v in base:
        r = aligned[v["file"]]
        assert r["ref"] == v["ref"] and r["who"] == v["who"]
        events = r["events"]
        assert events[0]["n"] >= 3
        end = events[0]["n"] == 3
        rows.append(
            v
            | {
                "fold": folds[v["who"]],
                "end": end,
                "offset": v["lag"] - r["full"],
                "agree": abs(v["lag"] - r["full"]) <= 0.03001,
                "conservative": r["conservative"],
            }
        )
    return rows


def replacement(rows):
    out = []
    c = {r["file"]: r for r in candidates()}
    groups = by(rows, "ref")
    with Run("0269 Retrospective registration", ["reference"]).stage("reference") as st:
        for j, (ref, g) in enumerate(groups.items(), 1):
            y, sr = read_native(ref)
            for r in g:
                t = clock(c[r["file"]])
                alt = round(HZ * (r["lag"] - r["offset"]))
                x = measure(y, sr, t, alt)
                if abs(r["offset"]) < 1e-6:
                    assert np.array_equal(x, r["x"])
                out.append(r | {"x": x})
            st.update(j, len(groups))
    return out


def run():
    assert (HERE / "LOCK.md").exists()
    rows = join()
    out = fit(rows)
    z = {"main": report(out), "intervals": uncertainty(out)}
    for key in ["agree", "conservative"]:
        z[key] = report([r for r in out if r[key]])
        z[key + "_refit"] = report(fit([r for r in rows if r[key]]))
    z["equal_examples"] = report(fit(rows, uniform=True), uniform=True)
    z["coverage"] = {
        "clock_candidates": len(candidates()),
        "erased_and_checked": len(rows),
        "max_late_ms": 1000 * max(r["offset"] for r in rows),
        "max_early_ms": -1000 * min(r["offset"] for r in rows),
    }
    z["passes"] = bool(
        z["intervals"]["bootstrap"][0] > 0
        and z["intervals"]["jackknife"][0] > 0
        and z["agree"]["gain"] > 0
        and z["main"]["recordists"] >= 40
    )
    print(z["main"], z["intervals"], z["passes"], flush=True)
    save(OUT / "forecasts.json", out)
    z["retrospective"] = report(fit(replacement(rows)))
    save(HERE / "results.json", z)


if __name__ == "__main__":
    run()
