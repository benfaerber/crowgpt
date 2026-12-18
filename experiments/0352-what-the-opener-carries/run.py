"""Does the sound of the opener predict which kind of bird follows?"""

import json

from opener import HERE, match, predict, report, totals
from rooks import load
from voice import group_data, read


def main():
    data = read()
    files, groups = load()
    results = {}
    for year in [2022, 2020]:
        group = groups[year]
        part, y = group_data(data, group, year)
        m = match(part, y, group, files[year])
        if year == 2022:
            results["smaller"] = totals(m)
            continue
        results["primary"] = report(m, predict(part, m))
        results["unseen_unit"] = report(m, predict(part, m, hold="unit"))
    print(json.dumps(results["primary"], indent=1))
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
