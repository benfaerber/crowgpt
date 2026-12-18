import json

import two_answers as a


def main():
    l = a.m.l
    work = l.audit.c.Run("0417 Assign two answers", ["profiles", "orders"])
    with work.stage("profiles") as stage:
        ref, _ = l.enroll(l.read())
        trials, extra = a.study()
        live = a.summarize(ref, trials)
        playback = a.summarize(ref, extra)
        stability = a.stability(trials, live["main"]["rows"])
        stage.update(1, 1)
    with work.stage("orders") as stage:
        test = a.permute(ref, trials)
        assert len(trials) * test["exact"]["full_profile"]["observed"] == 13
        assert len(trials) * test["exact"]["matched_profile"]["observed"] == 12
        assert abs(test["exact"]["joint"]["observed"] - live["main"]["mean"]) < 1e-10
        stage.update(1, 1)
    v = live["main"]
    out = {
        "live": live,
        "both_playbacks": playback,
        "stability": stability,
        "tests": test,
        "passes": v["mean"] >= 0.55 and v["positive"] >= 8 and test["exact"]["joint"]["p"] <= 0.05,
    }
    (a.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print(out["passes"], test["exact"])
    print(
        [
            (k, z["answers"], round(z["mean"], 4), z["positive"], round(z["median_rule"], 4))
            for k, z in live.items()
        ]
    )
    print(stability["disjoint"], stability["disjoint_score"], playback["main"]["mean"])


if __name__ == "__main__":
    main()
