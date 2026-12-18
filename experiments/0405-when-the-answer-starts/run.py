import json

import answer_time as tm
import reply_clock as rc


def run():
    work = tm.st.b.audit.c.Run("0405 When does a finch answer?", ["assemble", "windows", "predict"])
    with work.stage("assemble") as stage:
        train, test, labels = tm.read()
        result = {"simulated": rc.validate()}
        stage.update(1, 1)
    with work.stage("windows") as stage:
        result["ordering"] = {"replay": tm.ranks(test, labels), "passive": tm.ranks(train)}
        stage.update(1, 1)
    with work.stage("predict") as stage:
        answers = result["clocks"] = {"replay": {}, "passive": {}}
        n = 0
        for key, c in rc.WINDOWS.items():
            for group, d, idx in [("replay", test, labels), ("passive", train, None)]:
                if group == "passive" and c.local:
                    continue
                answers[group][key] = rc.check(train, d, idx, c)
                n += 1
                stage.update(n, len(rc.WINDOWS) * 2 - 1)
    return result


if __name__ == "__main__":
    r = run()
    (tm.HERE / "results.json").write_text(json.dumps(r, indent=2, allow_nan=False) + "\n")
    print(r["simulated"])
    for a in ("ordering", "clocks"):
        for group, d in r[a].items():
            for k, z in d.items():
                print(
                    a,
                    group,
                    k,
                    z["n"],
                    z.get("yes"),
                    z.get("passes"),
                    [
                        (
                            name,
                            v["n"],
                            v.get("positive"),
                            round(v.get("mean", 0), 5),
                            round(v.get("p", 1), 5),
                        )
                        for name in ("source", "recipient", "disjoint")
                        if name in z
                        for v in (z[name],)
                    ],
                    [round(x, 4) for x in z.get("profile", [])],
                )
