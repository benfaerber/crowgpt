"""Freeze the acoustic features of rattles before inspecting the test dates."""

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor

from pulse import OUT, F, analyze, labels


def measure(r):
    y = F.load(r)
    sha = hashlib.sha256(y.tobytes()).hexdigest()
    g = analyze(y[: 180 * 16000])
    return (
        {k: r[k] for k in ["id", "date", "site", "device", "sex"]}
        | labels(r)
        | {"duration": len(y) / 16000, "sha": sha, "g": g}
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    observations = []
    data = list(F.corpus())
    seen = set()
    with (
        F.Run("0215 rattle scan", ["pulse trains"]).stage("pulse trains") as stage,
        ProcessPoolExecutor(5) as pool,
    ):
        for i, r in enumerate(pool.map(measure, data, chunksize=4), 1):
            if r["sha"] not in seen:
                observations.append(r)
                seen.add(r["sha"])
            if i % 25 == 0 or i == len(data):
                stage.update(i, len(data))
    (OUT / "index.json").write_text(json.dumps(observations, allow_nan=False))
    print(len(observations), "unique")


if __name__ == "__main__":
    main()
