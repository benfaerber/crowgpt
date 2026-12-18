"""Sensitivity analysis of recorded activity and the first 120 milliseconds."""

import json
import sys

from opener import HERE, RULES, match, predict, report

sys.path.append(str(HERE.parent / "0341-within-five-seconds"))

import numpy as np
import soundfile as sf
from crowgpt.progress import Run
from extract import Ear, clip, levels, spectral
from phase import accept
from rooks import SOURCE, load
from voice import group_data, read

PREFIX = 120000


def shorten(part, ix, stage):
    """Take a fresh channel decision on the prefix alone."""
    ear = Ear()
    for key in ("ear", "spectrum"):
        part[key] = np.zeros_like(part[key])
    files = np.unique(part["stem"][ix])
    for i, f in enumerate(files):
        with sf.SoundFile(SOURCE / "audio" / (f + ".flac")) as tape:
            for j in ix[part["stem"][ix] == f]:
                a = part["start"][j]
                assert a + PREFIX <= part["end"][j]
                y = clip(tape, a, a + PREFIX)
                v = y[:, levels(y).argmax()].copy()
                part["spectrum"][j] = spectral(v)
                part["ear"][j] = ear.embed(v)
        stage.update(i + 1, len(files))


def variants(part, y, g, events, stage):
    out = {}
    where = {
        "ablation": {},
        "without_explicit_joint_notes": {"accept": lambda a: accept(a, "not_social")},
        "no_recent_mate": {"mate_quiet": True},
        "short": {"high": 0.25},
        "long": {"low": 0.500001, "high": 2},
        "reverse": {"reverse": True},
        "first_120ms": {"accept": lambda a: a.end - a.start >= PREFIX},
    }
    rules = {
        **RULES,
        "geometry": ("mic_level", "floor", "duration"),
        "history": ("history",),
        "since_mate": ("since_mate",),
        "sound_only": ("ear", "spectrum"),
    }
    for name, kw in where.items():
        m = match(part, y, g, events, **kw)
        part["since_mate"] = part["history"][:, 5:6]
        if name == "first_120ms":
            shorten(part, m.used, stage)
        r = report(m, predict(part, m, rules=rules))
        out[name] = r
        print(name, r["support"], {k: round(v["mean"], 4) for k, v in r.items() if k.endswith("_rank")})
    return out


def main():
    files, groups = load()
    part, y = group_data(read(), groups[2020], 2020)
    assert (part["quiet"] >= 0).all()
    run = Run("0352 Activity and the start of a call", ["checks"])
    with run.stage("checks") as stage:
        out = variants(part, y, groups[2020], files[2020], stage)
        (HERE / "checks.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
