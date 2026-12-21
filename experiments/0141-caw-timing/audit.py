"""Sensitivity to level, split points and low-level echoes or missed notes."""

import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
from endings import aggregate, records, summary, trains
from recover import HERE
from scan import Run, events, power, sound


def stats(r):
    y = sound(r["path"])
    p = power(y)
    result = []
    quiet = None
    for cut in (25, 19, 13):
        if cut == 19:
            x = r["x"]
        else:
            x = events(p, cut)[0]
        if cut == 25:
            quiet = x
        for gap in [60, 85, 110] if cut == 19 else [85]:
            ts = list(trains({**r, "x": x}, gap=gap, minimum=2))
            for t in ts:
                a = t.x
                if len(a) < 4:
                    continue
                tags = [f"gate{cut}_gap{gap}"]
                if cut == 19 and gap == 85:
                    tags.append(f"length{min(7, len(a))}")
                    if abs(a[-1, 3] - a[-2, 3]) <= 1:
                        tags.append("levelMatched")
                    if a[-1, 3] >= a[-2, 3]:
                        tags.append("lastLouder")
                    if t.similar and t.regular and t.flank >= 175 and t.quality >= 0.8:
                        tags.append("strict")
                    if min(a[:, 4]) >= 23:
                        tags.append("highSNR")
                    # Look for any energy event in the first second past the train
                    # when the gate is relaxed by another 6 dB.
                    if not np.any(
                        (quiet[:, 0] > a[-1, 1]) & (quiet[:, 0] < a[-1, 1] + 100)
                    ):
                        tags.append("noFaintSuccessor")
                    if (
                        not np.any(
                            (quiet[:, 0] > a[-1, 1]) & (quiet[:, 0] < a[-1, 1] + 100)
                        )
                        and t.similar
                        and t.regular
                        and abs(a[-1, 3] - a[-2, 3]) <= 1
                    ):
                        tags.append("combined")
                # Alternative onset on the rising edge at 50% of each event's
                # own peak RMS, insensitive to a multiplicative change of gain.
                own = []
                for i, j in a[:, :2].astype(int):
                    e = r["env"][i:j]
                    own.append(i + np.argmax(e >= max(e) - 6))
                for tag in tags:
                    result.append(
                        (
                            tag,
                            t.who,
                            *[
                                float(np.diff(seq, n=2)[-1] * 10)
                                for seq in [a[:, 0], own, a[:, 2]]
                            ],
                        )
                    )
    return result


def main():
    todo = [r for r in records(1) if any(trains(r, minimum=2))]
    by = defaultdict(list)
    with (
        Run("0141 boundary checks", ["gates"]).stage("gates") as stage,
        ProcessPoolExecutor(8) as pool,
    ):
        for i, results in enumerate(pool.map(stats, todo, chunksize=4), 1):
            for tag, *rest in results:
                by[tag].append(rest)
            if i % 50 == 0 or i == len(todo):
                stage.update(i, len(todo))
    out = {}
    for k, rows in by.items():
        who, *values = zip(*rows)
        out[k] = {"trains": len(rows)}
        for name, val in zip(["onset", "ownHalf", "peak"], values):
            out[k][name] = summary(aggregate(who, val))
            out[k][name + "_longer"] = summary(
                aggregate(who, 0.5 + 0.5 * np.sign(val)), 0.5
            )
    (HERE / "audit.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
