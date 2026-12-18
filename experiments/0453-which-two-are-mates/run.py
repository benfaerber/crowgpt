import json

import paired_bonds as b

if __name__ == "__main__":
    series, _ = b.ps.read()
    data = b.run(series)
    (b.HERE / "results.json").write_text(json.dumps(data, indent=1, allow_nan=False) + "\n")
    for k in b.ps.TYPES:
        print(k)
        for z in data[k]["matched"]:
            print({n: v for n, v in z.items() if n not in ("detail", "daily")})
        for m, a in data[k]["choice"].items():
            print(
                m,
                [
                    a[j]
                    for j in (
                        "choices",
                        "eligible",
                        "one_type",
                        "complete_only",
                        "daily",
                        "total",
                        "both_mate",
                        "agree",
                    )
                ],
            )
