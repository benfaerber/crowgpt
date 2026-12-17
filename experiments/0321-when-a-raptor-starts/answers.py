"""Turn panel numbers judged by eye into review.json, keyed by recording id.

    ... answers.py       reads answers/<batch>.json, written by hand from the sheets
"""

import json

from run import HERE
from scan import OUT


def main():
    review = {"raptor": {}, "placebo": {}}
    for path in sorted((HERE / "answers").glob("*.json")):
        if path.stem == "earlier":
            continue
        order = json.loads((OUT / "review" / path.name).read_text())
        judged = {n: answer for answer, numbers in json.loads(path.read_text()).items() for n in numbers}
        for number, event in enumerate(order):
            review[event["kind"]][str(event["id"])] = judged.get(number, "yes" if event["kind"] == "placebo" else None)
    early = json.loads((OUT / "review" / "earlier.json").read_text())
    for number in json.loads((HERE / "answers" / "earlier.json").read_text())["raptor already there"]:
        review["raptor"][str(early[number]["id"])] = "no"
    missing = [k for k, v in review["raptor"].items() if v is None]
    if missing:
        raise SystemExit(f"raptor panels without an answer: {missing}")
    (HERE / "review.json").write_text(json.dumps(review, indent=1))
    for kind, answers in review.items():
        print(kind, {a: list(answers.values()).count(a) for a in ("yes", "no", "unsure")})


if __name__ == "__main__":
    main()
