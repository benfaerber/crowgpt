import json

import delay_course as dc

op = dc.op


def main():
    labels = ["load", "paired", "siblings", "parents", "unrelated", *[f"move {s}" for s in dc.SHIFTS]]
    job = op.Run("0428 A delay in other groups", labels)
    with job.stage("load"):
        pairs, solo, audit = op.other()
        parents, siblings = op.family()
        assert len(siblings) == 2 * 83 and len(parents) == 321
        out = {"audit": audit, "milliseconds": dc.HALF_SECONDS.tolist()}
        print(audit)
    for tag, records in (("paired", pairs), ("siblings", siblings), ("parents", parents)):
        with job.stage(tag) as st:
            specs = (
                dc.SPECS
                if tag == "paired"
                else {k: dc.SPECS[k] for k in ("main", "earlier", "history", "tight", "wide")}
            )
            data = dc.collect(records, specs, st, len(records))
            out[tag] = q = {
                k: dc.stats(v, full=k == "main", omit=(tag == "paired" and k == "main"))
                for k, v in data.items()
            }
            for k, y in q.items():
                print(
                    tag,
                    k,
                    y["subjects"],
                    y["included_cases"],
                    y.get("lower"),
                    [round(100 * y[k], 2) for k in ("five", "ten")] if y["subjects"] else [],
                )
    with job.stage("unrelated") as st:
        n = sum(u != v and h != d for u, d, _ in solo for v, h, _ in solo)
        fake = dc.collect(op.make_solo(solo), {"main": {}}, st, n)
        out["unrelated"] = dict(schedules=n, **dc.stats(fake["main"], full=True))
    out["translated"] = {}
    for s in dc.SHIFTS:
        with job.stage(f"move {s}") as st:
            r = dc.collect(
                (op.reassign(t, s) for t in pairs), {"main": {"central": True}}, st, len(pairs)
            )
            out["translated"][str(s)] = dc.stats(r["main"])
    print("solo", out["unrelated"]["five"], out["unrelated"]["ten"])
    print(
        "shift",
        [
            (r["subjects"], round(100 * r["five"], 2), round(100 * r["ten"], 2))
            for r in out["translated"].values()
        ],
    )
    y = out["paired"]["main"]
    out["passes"] = (
        y["subjects"] >= 15
        and y["lower"] > 0.60 * y["subjects"]
        and y["five"] <= -0.03
        and abs(y["ten"]) < abs(y["five"])
    )
    (op.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
