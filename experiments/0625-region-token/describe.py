"""Measure each recording's quiet frames once. Fit the buckets after splitting."""

import numpy as np

from crowgpt.channel import describe_corpus
from crowgpt.progress import Run

from study import DESCRIPTORS, ROOT, WORK

BOUTS = ROOT / "data" / "crowgpt" / "bouts-6s"


def main():
    WORK.mkdir(exist_ok=True, parents=True)
    with Run("0625 microphone spectra", ["describe"]).stage("describe") as stage:
        rows = describe_corpus(BOUTS, per_recording=4, on_progress=stage.update)
        np.savez(DESCRIPTORS, ids=np.array(list(rows)), quiet=np.stack(
            [np.mean(row, axis=0) for row in rows.values()]))
        stage.say(f"{len(rows)} recordings described")


if __name__ == "__main__":
    main()
