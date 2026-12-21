"""Apply the 0240 tests to the 0238 annotated contacts."""

from contacts import HERE, analyze

# isort: split
from marked import save
from windows import records

if __name__ == "__main__":
    z = analyze(records())
    save(HERE / "results.json", z)
    for k, v in z.items():
        print(
            k,
            {
                s: r
                if not isinstance(r, dict)
                else [
                    r["wins"],
                    round(r["mean"], 3),
                    round(r["rank"], 3),
                    round(r["p"], 5),
                ]
                for s, r in v.items()
            },
        )
