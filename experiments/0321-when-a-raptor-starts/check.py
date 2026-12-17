"""How many hand-marked caws does each counter find? Uses the marked recordings indexed by 0270.

The marks follow single birds, so a sound without a mark may still be another crow.
"""

import csv
import json
from collections import defaultdict

import numpy as np
from measure import PEAK, Estimator, Listener
from run import HERE
from scan import DATA_DIR, Scanner

MARKS = DATA_DIR / "experiments" / "0270-check-clock-alternatives" / "calls.tsv"
LONGEST_S = 40.0
LEAST_MARKS = 6


def main():
    files = defaultdict(list)
    for row in csv.DictReader(MARKS.open(), delimiter="\t"):
        if row["strict"] == "True" and row["decoder_ok"] == "True":
            files[(row["who"], row["relative_to_data"])].append((float(row["full_on"]), float(row["full_off"])))
    listener, found = Listener(), {e: defaultdict(list) for e in Estimator.all()}
    used = 0
    for (who, path), marks in files.items():
        marks = sorted(m for m in marks if m[1] <= min(marks)[0] + LONGEST_S)
        if len(marks) < LEAST_MARKS:
            continue
        used += 1
        span = (max(0.0, marks[0][0] - 1), marks[-1][1] + 1)
        middle = sum(span) / 2
        heard = listener.hear(Scanner.decode(str(DATA_DIR / path)), (span[0], middle), (middle, span[1]),
                              listener.newcomers("raptor", 0))
        for estimator in found:
            peaks = heard[estimator.events][estimator.caws(heard, span)][:, PEAK]
            hits = [bool(((peaks >= a - 0.05) & (peaks <= b + 0.05)).any()) for a, b in marks]
            found[estimator][who].append((np.mean(hits), len(peaks) / len(marks)))
    report = {"recordings": used, "people": len(next(iter(found.values())))}
    for estimator, people in found.items():
        table = np.array([np.mean(v, axis=0) for v in people.values()])
        report[estimator.name] = {"marked_found": round(float(table[:, 0].mean()), 3),
                                  "counted_per_marked": round(float(np.median(table[:, 1])), 3)}
    (HERE / "detector_check.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
