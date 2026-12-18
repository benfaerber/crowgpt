"""Score two starts from the same listener in the same half hour."""

import json

import which_slot as w


def main():
    l = w.ta.m.l
    work = l.audit.c.Run("0419 Which delay follows sound", ["profiles", "slots", "compare"])
    with work.stage("profiles") as stage:
        ref, _ = l.enroll(l.read())
        stage.update(1, 1)
    with work.stage("slots") as stage:
        data = w.read(stage)
    with work.stage("compare") as stage:
        out = {}
        for n, (key, opts) in enumerate(w.CONFIG.items()):
            out[key] = z = w.evaluate(data, ref, **opts)
            print(
                key,
                z["birds"],
                z["n"],
                [round(100 * z[k], 2) for k in ("own", "pooled", "faster")],
                z["gain"]["positive"],
                round(z["gain"]["p"], 5),
            )
            stage.update(n + 1, len(w.CONFIG))
    z = out["main"]
    out["passes"] = (
        z["birds"] >= 8 and z["own"] >= 0.60 and z["gain"]["mean"] >= 0.02 and z["gain"]["p"] <= 0.05
    )
    print(out["passes"], z["shuffle"])
    (w.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
