import json

import same_slot as h


def main():
    l = h.ta.m.l
    work = l.audit.c.Run("0418 Listeners on shared schedules", ["enroll", "align", "test"])
    with work.stage("enroll") as stage:
        ref, _ = l.enroll(l.read())
        stage.update(1, 1)
    with work.stage("align") as stage:
        pairs = h.recordings(stage)
    with work.stage("test") as stage:
        out = {
            "coverage": [
                {
                    "keys": t.keys,
                    "matched": t.total,
                    "both_quiet": t.common,
                    "agree": t.agreement,
                    "joint_sound": int((t.joint & t.sound).sum()),
                    "joint_silent": int((t.joint & ~t.sound).sum()),
                }
                for t in pairs
            ]
        }
        settings = [
            ("main", {"full": True}),
            ("one", {"minimum": 1}),
            ("confirmed", {"confirmed": True}),
            ("fine", {"width": 25}),
            ("coarse", {"width": 100}),
            ("fast", {}),
            ("slow", {}),
        ]
        for i, (name, opts) in enumerate(settings):
            group = pairs
            if name in ("fast", "slow"):
                group = [z for z in pairs if h.pm.period(z.keys[0]) == (0.5 if name == "fast" else 1.0)]
            out[name] = h.summary(ref, group, **opts)
            stage.update(i + 1, len(settings))
        v = out["main"]
        out["passes"] = (
            v["comparisons"] >= 8
            and v["birds"] >= 6
            and v["difference"] >= 0.03
            and v["sound"]["mean"] >= 0.55
            and v["tests"]["difference"]["all"]["p"] <= 0.05
        )
    (h.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print("criteria", out["passes"], v.get("tests"))
    for k, _ in settings:
        print(
            k,
            {key: value for key, value in out[k].items() if key not in ["tests", "trials", "omit_bird"]},
        )


if __name__ == "__main__":
    main()
