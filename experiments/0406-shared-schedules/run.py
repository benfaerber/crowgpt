import json

import presentation as m


def run():
    work = m.sd.c.Run("0406 Repeated playback schedules", ["separate", "align"])
    with work.stage("separate") as stage:
        birds, runs, n = m.read()
        stage.update(1, 1)
    scores = {}
    with work.stage("align") as stage:
        for i, k in enumerate(sorted(birds), 1):
            d = m.session(k, birds, runs)
            m.save(k, d)
            z = scores[k] = m.summary(d, n[k], len(runs[k]))
            print(
                k,
                n[k],
                z["covered"],
                round(z["predictive_value"], 4),
                round(z["recovery"], 4),
                z["pass"],
                flush=True,
            )
            stage.update(i, len(birds))
    passed = {birds[k] for k, s in scores.items() if s["pass"]}
    keys = ("raw", "covered", "predictions", "true_positive", "all_slots", "covered_slots", "multiple")
    return {
        "sessions": scores,
        "n_subjects": len(set(birds.values())),
        "passed_subjects": len(passed),
        "passes": len(passed) >= 8,
        "totals": {f: sum(s[f] for s in scores.values()) for f in keys},
    }


if __name__ == "__main__":
    result = run()
    print(result["passed_subjects"], result["totals"])
    (m.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
