"""Second decoder for 0138 exclusions and local video audio; no network."""

import hashlib
import json
import pickle
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0138-caw-endings"))
from scan import DATA, Run, catalogue, events, power
from scan import OUT as OLD

OUT = DATA / "experiments" / HERE.name
VIDEO = DATA / "experiments" / "0126-video-summon-call"


def jobs():
    for r in catalogue():
        if Path(r["path"]).suffix in (".m4a", ".3gp"):
            yield dict(**r, media="m4a")
    meta = {r["key"]: r for r in json.loads((VIDEO / "manifest.json").read_text())}
    for r in json.loads((VIDEO / "audio_records.json").read_text()):
        det = [(w["start_s"], w["end_s"], w["corvus_conf"]) for w in r["windows"]]
        if not det or max(z for x, y, z in det) < 0.5:
            continue
        yield {
            "id": r["key"],
            "who": r["uploader"],
            "species": r["top_species"].lower().replace(" ", "-"),
            "media": "video",
            "path": meta[r["key"]]["audio"],
            "half": 1,
            "det": det,
        }


def sound(r):
    limit = 120 if r["media"] == "video" else 301
    p = Path(r["path"])
    if not p.exists():
        p = DATA / str(p).split("/data/")[-1]
    buf = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "1",
            "-i",
            str(p),
            "-t",
            str(limit),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "-",
        ],
        stderr=subprocess.DEVNULL,
    )
    return np.frombuffer(buf, dtype="<f4")


def extract(r):
    try:
        y = sound(r)
        if not 7 <= len(y) / 16000 <= 300:
            return "duration"
        x, env = events(power(y))
        return dict(**r, sha=hashlib.sha256(y.tobytes()).hexdigest(), x=x, env=env)
    except (subprocess.CalledProcessError, OSError, ValueError) as exc:
        return f"failed-{type(exc).__name__}"


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    todo = list(jobs())
    counts = Counter()
    seen = set()
    for f in OLD.glob("*.pkl"):
        with f.open("rb") as stream:
            seen.add(pickle.load(stream)["sha"])
    with (
        Run("0141 recover audio", ["measure"]).stage("measure") as stage,
        ProcessPoolExecutor(10) as pool,
    ):
        stage.update(0, len(todo))
        for i, r in enumerate(pool.map(extract, todo, chunksize=3), 1):
            if isinstance(r, str):
                counts[r] += 1
            elif r["sha"] in seen:
                counts["duplicate"] += 1
            else:
                seen.add(r["sha"])
                counts[r["media"]] += 1
                with (OUT / f"{r['media']}-{r['id']}.pkl").open("wb") as stream:
                    pickle.dump(r, stream, protocol=5)
            if i % 50 == 0 or i == len(todo):
                stage.update(i, len(todo))
    print(counts)
    (OUT / "counts.json").write_text(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
