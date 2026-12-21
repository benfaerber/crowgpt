"""Score one human export or the consensus of two independent human exports."""
import argparse
import json
from collections import Counter
from pathlib import Path

from inventory import OUT, read
from signals import paired

OPTIONS = {"A","B","Both","Neither","Unclear","Invalid"}


def validate(review, version, tags):
    if review.get("version") != version:
        raise ValueError("Wrong deck version")
    answers = review.get("answers", {})
    if set(answers) != set(tags):
        raise ValueError(f"Expected exactly {len(tags)} answers. Check skipped or extra cards.")
    if not set(answers.values()) <= OPTIONS:
        raise ValueError("Unknown response")
    return answers


def summarize(predictions, reviews):
    named = {k:reviews[0][k] for k in predictions if reviews[0][k] in ("A","B")
             and all(a[k] == reviews[0][k] for a in reviews)}
    common = {k:v for k,v in named.items() if predictions[k]["0132"] is not None}

    def counts(method, labels):
        votes = [predictions[k][method] for k in labels]
        return dict(correct=sum(v==a for v,a in zip(votes,labels.values())), abstained=votes.count("tie"))

    methods = {m:counts(m,named) for m in ("combined","gape","throat","size","shifted")}
    previous = {m:counts(m,common) for m in ("0132","combined")}
    correct = methods["combined"]["correct"]
    test = paired([1]*correct + [-1]*(len(named)-correct))
    return dict(cards=len(predictions), responses=[dict(Counter(r.values())) for r in reviews],
                named=len(named), methods=methods, combined_vs_chance=test,
                common_n=len(common), common=previous)


def human_score(key, predictions, exports):
    tags = [f"P{i+1:03}" for i in range(len(key["ids"]))]
    if set(tags)!=set(predictions) or [predictions[t]["id"] for t in tags]!=key["ids"]:
        raise ValueError("Predictions do not match this deck")
    if not 1<=len(exports)<=2:
        raise ValueError("Supply one or two reviews")
    slots = {r.get("slot") for r in exports}
    if not slots <= {"first","second"} or len(slots)!=len(exports):
        raise ValueError("Expected distinct human reviewer slots")
    reviews = [validate(r,key["version"],tags) for r in exports]
    result = summarize(predictions,reviews)
    methods = result["methods"]
    prev = result["common"]
    wins = methods["combined"]["correct"]
    result["passes_if_independent"] = bool(
        len(reviews)==2 and result["named"]>=30 and wins>result["named"]/2
        and result["combined_vs_chance"]["p"]<.05
        and wins>max(methods[m]["correct"] for m in ("size","shifted"))
        and prev["combined"]["correct"]>prev["0132"]["correct"])
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports",type=Path,nargs="+")
    try:
        print(json.dumps(human_score(read(OUT/"key.json"),read(OUT/"predictions.json"),
                                     [read(p) for p in parser.parse_args().exports]),indent=2))
    except ValueError as err:
        parser.error(str(err))
