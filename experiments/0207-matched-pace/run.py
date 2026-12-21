import sys
from concurrent.futures import ProcessPoolExecutor

from projection import HERE, OUT, F, match, report, save, simulate


def main(half):
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = match(half)
    data = []
    with (
        F.Run(f"0207 measure both {half}", ["recover"]).stage("recover") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, z in enumerate(pool.map(simulate, jobs), 1):
            data.append(z)
            stage.update(i, len(jobs))
    save(OUT / f"recovery{half}.json", data)
    save(HERE / f"part{half}.json", report(data))


if __name__ == "__main__":
    main(int(sys.argv[1]))
