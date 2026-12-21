"""Join untouched visual intervals to the frozen soundtracks. Reusable on a second deck."""

from paired import NAMES, contrasts, phase, select, summary
from windows import HERE, OUT, VERSION, records

# isort: split
import numpy as np
from marked import by, save
from scores import rank


def between(g):
    out = {}
    for kind in "DCPH":
        cond = "inactive" if kind == "C" else "active"
        z = [
            r | {"sound": r["s"][ix].mean(0)}
            for r in g
            if r["kind"] == kind
            and not r["missing"]
            and (ix := select(r, cond)).sum() >= 4
        ]
        out[kind] = {
            who: np.mean([r["sound"] for r in group], 0)
            for who, group in by(z, "uploader").items()
        }
    result = {
        k: {
            "uploaders": len(v),
            "means": dict(zip(NAMES, np.mean(list(v.values()), 0), strict=True)),
        }
        for k, v in out.items()
        if v
    }
    if out["D"] and out["C"]:
        d, c = out["D"], out["C"]
        result["rank_D_vs_C"] = {
            name: rank([v[i] for v in d.values()], [v[i] for v in c.values()])
            for i, name in enumerate(NAMES)
        }
        result["common_uploaders"] = len(set(d) & set(c))
    return result


def audio_ok(r):
    # Sensitivity only. No score contributes to the selection.
    return (
        abs(r["duration_error"]) < 0.25
        and abs(r["stream_offset"]) < 0.1
        and (np.percentile(r["s"][:, -1], 90) > -65 and np.ptp(r["s"][:, -1]) >= 6)
    )


def analyze(g, prior=None):
    d = [r for r in g if r["kind"] == "D"]
    ready = [r for r in d if not r["missing"]]
    z = contrasts(d)
    out = {
        "soundtracks": len(g),
        "missing_or_constant": sum(r["missing"] for r in g),
        "D_marked": len(d),
        "D_paired_marks": sum(r["paired"] for r in d),
        "D_audio": len(ready),
        "D_diff_over_250ms": sum(abs(r["duration_error"]) >= 0.25 for r in d),
        "D_offset_over_100ms": sum(abs(r["stream_offset"]) >= 0.10 for r in d),
        "D_unknown_offset": sum(not np.isfinite(r["stream_offset"]) for r in d),
        "D_max_duration_diff_s": max(abs(r["duration_error"]) for r in d),
        "patch_counts": [sum(len(r[k]) for r in z) for k in ("i", "j")],
        "primary": summary(z, True, ["archive", "new"]),
        "level_matched": summary(contrasts(d, matched=True)),
        "both_visible": summary([r for r in z if r["both"] == "1"]),
        "contact_clips": summary([r for r in z if r["contacts"]]),
        "no_contact_clips": summary([r for r in z if not r["contacts"]]),
        "buffer_250ms": summary(contrasts(d, 0.25)),
        "audio_ok": summary([r for r in z if audio_ok(r)]),
        "P": summary(contrasts([r for r in g if r["kind"] == "P"])),
        "H": summary(contrasts([r for r in g if r["kind"] == "H"])),
        "across": between(g),
        "timing": phase(z),
    }
    if prior is not None:
        out["no_earlier_sheets"] = summary([r for r in z if r["key"] not in prior])
    return out


def local(g, path):
    paired = {r["no"]: r for r in contrasts(g)}
    rows = []
    for r in g:
        v = {k: r[k] for k in ["no", "kind", "uploader", "duration_error", "missing"]}
        v["stream_offset"] = (
            r["stream_offset"] if np.isfinite(r["stream_offset"]) else None
        )
        if r["no"] in paired:
            p = paired[r["no"]]
            v.update(
                sizes=[len(p[k]) for k in ["i", "j"]],
                ok=audio_ok(r),
                differences=p["values"][2],
                ranks=p["values"][3],
            )
        rows.append(v)
    save(path, rows)


def main():
    from audit_visual import earlier

    g = records()
    z = {"marks": VERSION} | analyze(g, earlier())
    save(HERE / "results.json", z)
    local(g, OUT / "local.json")
    print(z["primary"])


if __name__ == "__main__":
    main()
