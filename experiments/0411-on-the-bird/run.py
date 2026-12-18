"""Can we recover reciprocal timing with independent on-body measures?"""

import json

import sensors as v


def main():
    data = v.read()
    result = {
        "total_s": sum(v.FRAMES.values()) / v.RATE,
        "pooled": v.score(data),
        "each": {k: v.score({k: x}) for k, x in data.items()},
        "mispair": [
            {
                name: v.score(data, permutation=i, same=same)
                for same, name in ((False, "swapped"), (True, "aligned"))
            }
            for i in (1, 2)
        ],
        "perturb": {m: v.score(data, method=m) for m in ("remove", "join")},
        "shifts": {j: v.score(data, shift_s=j) for j in (-80, -40, -20, -10, -5, 5, 10, 20, 40, 80)},
    }
    (v.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["pooled"])


if __name__ == "__main__":
    main()
