"""Development and contributor-held verification of the stereo extraction test."""

import sys
from concurrent.futures import ProcessPoolExecutor

from measure import simulate
from replay import HERE, OUT, F, match, save
from summary206 import evaluate


def main(half):
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = match(half)
    data = []
    with (
        F.Run(f"0206 replay {half}", ["mixtures"]).stage("mixtures") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, z in enumerate(pool.map(simulate, jobs), 1):
            data.append(z)
            stage.update(i, len(jobs))
    save(OUT / f"controls{half}.json", data)
    out = evaluate(data, ["blind", "exemplar"])
    print(out)
    save(HERE / f"part{half}.json", out)


if __name__ == "__main__":
    main(int(sys.argv[1]))
