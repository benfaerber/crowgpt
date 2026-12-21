"""Score only after reviews are sealed. Additional pairs are not independent."""
import argparse
import json
from collections import Counter
from pathlib import Path

from scipy.stats import binomtest

from prepare import OUT, read

OPTIONS = {"A","B","Both","Neither","Unclear","Invalid"}
METHODS = ("model","size","area","shifted")


def score(key, predictions, reviews):
    tags = [f"C{i+1:03d}" for i in range(len(key["ids"]))]
    primary = tags[:key["primary"]]
    if any(predictions[tag]["id"] != event for tag,event in zip(tags,key["ids"])):
        raise ValueError("Predictions and review deck do not match")
    answers = [r["answers"] for r in reviews]
    for r, a in zip(reviews,answers):
        if r["version"] != key["version"] or set(a)-set(tags) or set(a.values())-OPTIONS:
            raise ValueError("Unknown deck, label or answer ID")
        if set(primary)-set(a):
            raise ValueError("Complete the primary set before scoring")
    if len(reviews) == 2 and (answers[0] == answers[1] or any("reviewer" in r for r in reviews)
                              or {r.get("slot") for r in reviews} != {"first","second"}):
        raise ValueError("Supply two independent exports. Do not reuse pilot answers.")
    agreed = {t:answers[0][t] for t in primary if all(a[t] == answers[0][t] for a in answers)}
    labels = {t:v for t,v in agreed.items() if v in ("A","B")}
    methods = {}
    for name in METHODS:
        right = sum(predictions[t][name] == v for t,v in labels.items())
        ties = sum(predictions[t][name] == "tie" for t in labels)
        # Count abstentions as misses for a conservative forced-choice comparison.
        result = dict(correct=right, ties=ties, n=len(labels))
        if labels:
            test = binomtest(right,len(labels))
            result.update(accuracy=right/len(labels), ci95=list(test.proportion_ci()), p=test.pvalue)
        methods[name] = result
    verdict = "exploratory only"
    if len(reviews) == 2:
        m = methods["model"]
        if len(labels)<30:
            verdict = "underpowered"
        elif (m["accuracy"]>.5 and m["p"]<.05 and
              all(m["correct"]>methods[k]["correct"] for k in ("size","shifted"))):
            verdict = "passes on agreed visible callers"
        else:
            verdict = "did not pass"
    return dict(primary=len(primary), reviewer_counts=[dict(Counter(a[t] for t in primary)) for a in answers],
                agreed=len(agreed) if len(answers)==2 else None,
                single_caller=len(labels), coverage=len(labels)/len(primary), methods=methods, verdict=verdict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("first",type=Path)
    parser.add_argument("second",nargs="?",type=Path)
    args = parser.parse_args()
    reviews = [read(p) for p in (args.first,args.second) if p]
    print(json.dumps(score(read(OUT/"key.json"), read(OUT/"predictions.json"), reviews),indent=2))
