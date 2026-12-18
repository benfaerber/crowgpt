import json

import contact_score as score

cv = score.cv


def main():
    data = cv.load()
    tasks = {
        "forward": score.main_transfer,
        "reverse": lambda d: score.main_transfer(d, True),
        "mixed": score.mixed,
        "held": score.held,
        "transfer": score.variants,
        "four": lambda d: score.variants(d, four=True),
        "same_T": lambda d: score.variants(d, same=True),
    }
    job = cv.Run("0430 Contact call transfer", list(tasks))
    result = {}
    for k, f in tasks.items():
        with job.stage(k):
            r = result[k] = f(data)
            if k in ("forward", "reverse"):
                print(k, [(name, round(s["mean"], 3)) for name, s in r.items()])
                print(r["voice"])
            elif k in ("transfer", "four", "same_T"):
                print(k, [(name, round(z["noisy"]["mean"], 3)) for name, z in r.items()])
                print(r["voice"]["noisy"])
            else:
                print(k, r["mean"] if k == "mixed" else [round(v["mean"], 3) for v in r.values()])
    v = result["forward"]["voice"]
    result["passes"] = v["mean"] >= 0.50 and v["reassign"]["p"] <= 0.05
    (cv.HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
