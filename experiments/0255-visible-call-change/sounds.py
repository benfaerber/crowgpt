"""Transfer the fixed spectral rule to independently marked video intervals."""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0254-between-harmonics"))
sys.path.insert(0, str(HERE.parent / "0241-independent-displays"))
from replicate import AUDIO, sound

# isort: split
from voice_transfer import hand_models, video_rows

# isort: split
from marked import DATA, Run, by, save
from measure import audio_ok
from paired import bootstrap, indices, paired_stats
from spectrum import SR, WINDOW, batch, fixed
from windows import decode

OUT = DATA / "experiments" / HERE.name
__all__ = [
    "HERE",
    "OUT",
    "Run",
    "audio_ok",
    "bootstrap",
    "by",
    "indices",
    "inputs",
    "paired_stats",
    "save",
    "spectra",
]


def inputs(k):
    a = video_rows() if k == 1 else video_rows(sound(), AUDIO)
    return [r | {"deck": k} for r in a if r["kind"] == "D" and r["paired"]]


def process(args):
    key, path, t = args
    x = decode(path)
    z = batch(x, t)
    # Neighboring time positions share transforms except for the negligible
    # resampler boundary at the edge of an isolated, tapered frame.
    i = len(t) // 2
    j = round(t[i] * SR)
    raw = fixed(x[j : j + WINDOW])
    return key, t, z, abs(raw["strong"] - z["strong"][i])


def spectra():
    assert (HERE / "PLAN.md").is_file()
    OUT.mkdir(exist_ok=True, parents=True)
    g, h = inputs(1), inputs(2)
    assert not set(by(g, "uploader")) & set(by(h, "uploader"))
    jobs = [(r["key"], r["clip"].audio, r["t"]) for r in g + h]
    dest = OUT / "dose.pkl"
    if not dest.exists():
        result = {}
        with (
            Run("0255 Bands and displays", ["spectra"]).stage("spectra") as stage,
            ProcessPoolExecutor(4) as pool,
        ):
            for i, (key, t, z, err) in enumerate(pool.map(process, jobs), 1):
                result[key] = (t, z, err)
                stage.update(i, len(jobs))
        dest.write_bytes(pickle.dumps(result, protocol=5))
    v = pickle.loads(dest.read_bytes())
    assert len(v) == len(g + h)
    m = hand_models()
    for r in g + h:
        t, z, err = v[r["key"]]
        assert np.array_equal(t, r["t"])
        r["check"] = err
        r["f"] = z | {
            "reviewed": m["reviewed"].decision_function(r["x"]),
            "generic": m["any_crow"].decision_function(r["x"]),
            "db": r["s"][:, -1],
        }
    return g + h


if __name__ == "__main__":
    z = spectra()
    print(len(z), max(r["check"] for r in z), sum(len(r["t"]) for r in z))
