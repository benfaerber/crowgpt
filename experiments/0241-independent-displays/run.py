"""Run the unchanged 0239 test, then the locked 0242 test on held-out video."""

from replicate import AUDIO, HERE, OUT, VERSION, sound
from voice_transfer import (
    display_model,
    hand_models,
    predict,
    primary_input,
    video_rows,
)

# isort: split
from audit_visual import earlier
from contacts import analyze as contact_tests
from marked import save
from measure import analyze, audio_ok, local
from paired import (
    bootstrap,
    contrasts,
    level_match,
    paired_stats,
    phase,
    summary,
    units,
)


def matched(rows, caliper):
    out = []
    for r in contrasts(rows):
        v = level_match(r["s"][r["i"]], r["s"][r["j"]], caliper)
        if v is not None:
            out.append(r | {"values": v})
    return out


def brief(rows, test=False):
    if not rows:
        return {"clips": 0}
    a = units(rows)
    rank = a[:, 3, 1]
    level = a[:, 3, -1]
    return {
        "clips": len(rows),
        "groups": len(rank),
        **paired_stats(a[:, 2, 1], test),
        "rank": rank.mean(),
        "rank_ci": bootstrap(rank),
        "level_rank": level.mean(),
        "mean_db": a[:, 2, -1].mean(),
        "rank_minus_level": (rank - level).mean(),
        "difference_ci": bootstrap(rank - level),
    }


def locked(g, prior):
    train = video_rows()
    models = hand_models() | {
        "display": display_model(train),
        "equal_display": display_model(train, True),
    }
    pred = predict(video_rows(g, AUDIO), models, loo=False)
    d = [r for r in pred if r["kind"] == "D"]
    primary = primary_input(d, "reviewed")
    z = contrasts(primary, matched=True)
    q = summary(z, True)
    result = {
        "primary": {
            "clips": q["clips"],
            "uploaders": q["uploaders"],
            "reviewed": q["new"],
            "level": q["level"],
        },
        "uploader_means": units(z)[:, 2, 1],
        "uploader_ranks": units(z)[:, 3, 1],
        "sensitivity": {
            "both": brief([r for r in z if r["both"] == "1"]),
            "audio_ok": brief([r for r in z if audio_ok(r)]),
            "buffer": brief(contrasts(primary, 0.25, True)),
            "no_previous": brief([r for r in z if r["key"] not in prior]),
            "contact": brief([r for r in z if r["contacts"]]),
            "no_contact": brief([r for r in z if not r["contacts"]]),
        },
        "secondary": {},
        "contact": contact_tests(primary_input(pred, "reviewed")),
        "timing": phase(contrasts(primary))["scores"]["new"],
    }
    for name in models:
        v = primary_input(d, name)
        z = contrasts(v, matched=True)
        half = matched(v, 0.5)
        result["secondary"][name] = {
            "raw": brief(contrasts(v)),
            "matched": brief(z),
            "half_db": brief(half),
            "quarter_db": brief(matched(v, 0.25)),
            "ambiguous": brief(
                contrasts(primary_input([r for r in pred if r["kind"] == "P"], name))
            ),
            "ambiguous_matched": brief(
                contrasts(
                    primary_input([r for r in pred if r["kind"] == "P"], name),
                    matched=True,
                )
            ),
        }
    # A generic call detector has different score units. Ranks are comparable.
    out = result["secondary"]
    for mode in ["matched", "raw", "half_db"]:
        a = (
            matched(primary, 0.5)
            if mode == "half_db"
            else contrasts(primary, matched=mode == "matched")
        )
        if not a:
            continue
        for name in models:
            if name == "reviewed":
                continue
            v = primary_input(d, name)
            b = (
                matched(v, 0.5)
                if mode == "half_db"
                else contrasts(v, matched=mode == "matched")
            )
            assert [r["key"] for r in a] == [r["key"] for r in b]
            diff = units(a)[:, 3, 1] - units(b)[:, 3, 1]
            out[name][mode]["reviewed_advantage"] = paired_stats(diff, False)
    return result


def main():
    g = sound()
    prior = earlier()
    out = {"marks": VERSION} | analyze(g, prior)
    out["contact_0240"] = contact_tests(g)
    out["locked_0242"] = locked(g, prior)
    for k, v in out["locked_0242"]["secondary"].items():
        print(k, *[round(v[t]["rank"], 3) for t in ["raw", "matched", "half_db"]])
    print(out["primary"])
    print(out["locked_0242"]["primary"])
    save(HERE / "results.json", out)
    local(g, OUT / "local.json")


if __name__ == "__main__":
    main()
