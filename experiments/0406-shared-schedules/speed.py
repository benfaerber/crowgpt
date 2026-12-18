"""Reconstruct 1 s slots using exclusively recordings at twice the speed."""

import json

import presentation as m


def run():
    work = m.sd.c.Run("0406 Schedules at double speed", ["fit"])
    with work.stage("fit") as stage:
        birds, runs, n = m.read()
        keys = [k for k in m.GROUPS[0] if m.period(k) == 1]
        out = {}
        for i, k in enumerate(keys, 1):
            d = m.session(k, birds, runs, other_speed=True)
            z = out[k] = m.summary(d, n[k], len(runs[k]))
            stage.update(i, len(keys))
            print(k, z["covered"], z["true_positive"], z["predictions"])
    return out


if __name__ == "__main__":
    results = run()
    (m.HERE / "speed.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
