import json

import contact_voice as cv
import numpy as np


def main():
    job = cv.Run("0430 Contact call checks", ["verify", "compare", "embed"])
    with job.stage("verify"):
        info, signals = cv.sounds()
        audit = cv.metadata(info)
        cv.OUT.mkdir(exist_ok=True, parents=True)
    with job.stage("compare") as st:
        audit["copy"] = cv.near_copies(signals, st)
        print(audit["copy"])
        assert audit["copy"]["pairs"] == len(signals) * (len(signals) - 1) // 2
    with job.stage("embed") as st:
        cv.features(info, signals, st)
        np.savez_compressed(cv.CACHE, **info)
        for k, v in cv.load().items():
            np.testing.assert_equal(info[k], v)
    (cv.HERE / "audit.json").write_text(json.dumps(audit, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
