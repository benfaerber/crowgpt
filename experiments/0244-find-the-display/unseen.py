"""Keep 0244 uploaders independent of both visual screens. No score used to scan."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0239-voice-and-gesture"))
from windows import LENGTH, SR, B, Run, decode, grid, offset, represent

# isort: split
from displays import OUT as OLD
from silent import Corpus

OUT = OLD.parent / HERE.name
LIMIT = 300
STEP = SR // 2


def sample():
    old = set()
    for p in [OLD, OLD.parent / "0241-independent-displays"]:
        old.update(v["uploader"] for v in json.loads((p / "deck.json").read_text()))
    g = Corpus.load().by_key
    return [
        g[r["key"]]
        for r in json.loads((OLD / "ranking.json").read_text())
        if r["uploader"] not in old
    ]


def scan(clip):
    dest = OUT / f"{clip.key}.npz"
    x = decode(clip.audio)
    sec = len(x) / SR
    x = x[: SR * LIMIT]
    assert np.isfinite(x).all()
    d = offset(clip.audio, "a:0") - offset(clip.video, "v:0")
    if len(x) >= LENGTH and np.ptp(x) >= 1e-8:
        ii, level = grid(x, 0, LIMIT)
        ii, level = ii[::5], level[::5]
        assert len(ii) < 2 or np.all(np.diff(ii) == STEP)
        vec = np.stack([represent(x[j : j + LENGTH]) for j in ii])
    else:
        ii = np.zeros(0, dtype=int)
        level = np.zeros(0)
        vec = np.empty((0, 1024), dtype="f")
    tmp = dest.with_suffix(".new.npz")
    np.savez(tmp, t=ii / SR, level=level, feat=vec, offset=d, sec=sec)
    tmp.replace(dest)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    g = sample()
    todo = [c for c in g if not (OUT / f"{c.key}.npz").is_file()]
    n = len(g) - len(todo)
    print(len(g), n, flush=True)
    with (
        Run("0244 independent sound search", ["encode"]).stage("encode") as stage,
        ProcessPoolExecutor(
            int(os.environ.get("CROW_SCAN_WORKERS", "4")), initializer=B.init
        ) as pool,
    ):
        stage.update(n, len(g))
        todo.sort(key=lambda c: -min(LIMIT, c.duration_s))
        for i, f in enumerate(
            as_completed([pool.submit(scan, c) for c in todo]), n + 1
        ):
            f.result()
            if i % 5 == 0 or i == len(g):
                stage.update(i, len(g))


if __name__ == "__main__":
    main()
