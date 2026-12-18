"""Calibrate name probabilities on the opposite roster, never on validation dates."""

from candidates import calibrate, dest, proposals  # isort: skip

from assignments import assign
from crowgpt.progress import Run
from held import save
from rooks import load
from twotimes import YEARS, args, select


def main():
    batch = args()
    train = select(False)
    where = dest(batch)
    files, groups = load()
    run = Run("0374 Learn on the other colony " + where.name, ["construct", "calibrate"])
    with run.stage("construct") as stage:
        development = {}
        answers = {}
        tests = {}
        for i, y in enumerate(YEARS):
            development[y] = proposals(train, y)
            answers[y] = assign(train, y, development[y], files[y], groups[y].names)
            tests[y] = development[y] if batch.dev else proposals(batch, y)
            stage.update(i + 1, 2)
    with run.stage("calibrate") as stage:
        for i, (y, other) in enumerate(zip(YEARS, reversed(YEARS), strict=True)):
            assert y != other and not set(groups[y].names) & set(groups[other].names)
            for j, (mode, x) in enumerate(tests[y].items()):
                votes = calibrate(development[other][mode], answers[other][mode], x)
                save(where / f"{mode}-{y}.npz", votes)
                print(y, mode, len(x["event"]), votes["weight"].sum())
                stage.update(3 * i + j + 1, 6)


if __name__ == "__main__":
    main()
