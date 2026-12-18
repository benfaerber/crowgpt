"""Score the two predeclared feeding comparisons."""

import json

from forage import HERE, analyze, read, stimuli


def main():
    timing, counts = read()
    results = {"codes": stimuli(timing), "rank": analyze(timing, counts)}
    prior = 0
    for k, item in zip((2, 1), sorted([r["main"] for r in results.values()], key=lambda m: m["p"])):
        prior = max(prior, min(1.0, item["p"] * k))
        item["holm"] = prior
        item["pass"] = (
            item["houses"] >= 8 and prior <= 0.05 and item["mean"] >= 0.60 and item["interval"][0] > 0.5
        )
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    for k, r in results["codes"].items():
        print(k, r["houses"], r["mean"], r["p"])
    print(results["codes"]["main"])
    print(results["rank"])


if __name__ == "__main__":
    main()
