"""Blind acoustic features. 450 ms patches every 100 ms around reviewed periods."""

import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from scipy.signal import sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0238-silent-solicitation"))
sys.path.insert(0, str(HERE.parent / "0237-begging-within-bird"))

# isort: split
from displays import VERSION, marks
from patches import LENGTH, PASS, SR, B, represent
from scores import all_models

# isort: split
from marked import DATA, Run

OUT = DATA / "experiments" / HERE.name
STEP = SR // 10
SPAN = LENGTH / SR
NAMES = ["archive", "new", "quiet", "level"]


def decode(path):
    z = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "1",
            "-i",
            path,
            "-vn",
            "-ar",
            str(SR),
            "-ac",
            "1",
            "-f",
            "f32le",
            "pipe:1",
        ],
        capture_output=True,
        timeout=180,
        check=True,
    )
    return np.frombuffer(z.stdout, dtype="<f4")


def offset(path, stream):
    z = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            stream,
            "-show_entries",
            "stream=start_time",
            "-of",
            "json",
            path,
        ],
        capture_output=True,
        timeout=60,
        check=True,
    )
    value = json.loads(z.stdout)["streams"][0].get("start_time")
    return float(value) if value is not None else np.nan


def grid(x, lo, hi):
    # Accumulate filtered power after reading from the file start.
    energy = np.r_[0.0, np.cumsum(sosfilt(PASS, x) ** 2)]
    start = np.arange(
        max(0, int(np.floor(lo * SR / STEP))) * STEP,
        min(len(x), int(np.ceil(hi * SR))) - LENGTH + 1,
        STEP,
        dtype=int,
    )
    db = 10 * np.log10(
        np.maximum(0, energy[start + LENGTH] - energy[start]) / LENGTH + 1e-14
    )
    return start, db


def compile_one(r, dest_dir=OUT, version=VERSION):
    clip = r["clip"]
    dest = dest_dir / f"{clip.key}.npz"
    if dest.exists():
        with np.load(dest) as v:
            assert v["signature"] == version
        return
    x = decode(clip.audio)
    a, b = offset(clip.audio, "a:0"), offset(clip.video, "v:0")
    spans = r["active"] + r["inactive"]
    start, level = grid(x, min(s[0] for s in spans) - 5, max(s[1] for s in spans) + 5)
    constant = len(x) < LENGTH or np.ptp(x) < 1e-8
    feat = (
        np.stack([represent(x[i : i + LENGTH]) for i in start])
        if not constant and len(start)
        else np.empty((0, 1024))
    )
    assert np.isfinite(x).all()
    tmp = dest.with_suffix(".new.npz")
    np.savez(
        tmp,
        signature=version,
        level=level,
        start=start / SR,
        feat=feat,
        seconds=len(x) / SR,
        constant=constant,
        a0=a,
        v0=b,
    )
    tmp.replace(dest)


def records(given=None, dest_dir=OUT, version=VERSION):
    models = all_models()
    g = []
    for r in marks() if given is None else given:
        if r["kind"] == "X":
            continue
        clip = r["clip"]
        with np.load(dest_dir / f"{clip.key}.npz") as v:
            assert v["signature"] == version
            x = v["feat"]
            v0, a0 = float(v["v0"]), float(v["a0"])
            issue = bool(v["constant"]) or len(x) == 0
            r.update(
                missing=issue,
                duration_error=float(v["seconds"]) - clip.duration_s,
                stream_offset=a0 - v0,
            )
            if not issue:
                scores = np.column_stack(
                    [m.decision_function(x) for m in models] + [v["level"]]
                )
                assert np.isfinite(scores).all() and len(scores) == len(v["start"])
                r.update(t=v["start"], s=scores)
        g.append(r)
    return g


def scan(given, dest_dir=OUT, version=VERSION, title="0239 same scene"):
    dest_dir.mkdir(exist_ok=True, parents=True)
    os.environ.setdefault("MPLCONFIGDIR", str(dest_dir / "mpl"))
    g = [r for r in given if r["kind"] != "X"]
    with (
        Run(title, ["scan"]).stage("scan") as stage,
        ProcessPoolExecutor(6, initializer=B.init) as pool,
    ):
        compile_row = partial(compile_one, dest_dir=dest_dir, version=version)
        for i, _ in enumerate(pool.map(compile_row, g), 1):
            stage.update(i, len(g))
    print("processed", len(g))


if __name__ == "__main__":
    scan(marks())
