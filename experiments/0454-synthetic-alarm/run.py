import json

import alarm_scores as sc

at = sc.at


def main():
    run = at.ct.Run("0454 Alarm responses", ["inputs", "elements", "responses"])
    with run.stage("inputs"):
        t, a = at.acoustics()
        z, b = at.design()
        print(a, b)
    with run.stage("elements") as st:
        y = sc.acoustic(t, st)
        y["passes"] = y["core"]["four"]["territory"]["balanced"] >= 0.8
        print(y["core"]["four"])
    with run.stage("responses") as st:
        r = sc.playback(z, st)
        r["controlled"] = sc.controlled(z)
        print(r["matched"])
        print({k: round(v["overall"]["brier"], 4) for k, v in r["unseen"].items()})
        out = {"checks": {"acoustic": a, "playback": b}, "acoustic": y, "playback": r}
        (at.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
