from extra import HERE
from identity import pair, save
from validation import display, evaluate, series

if __name__ == "__main__":
    first, extra, feat = series()
    test = pair(extra)
    dates = {r["date"] for r in test}
    train = [r for r in pair(first) if r["date"] not in dates]
    assert not {r["sha"] for r in train} & {r["sha"] for r in test}
    result, _ = evaluate(train, test, feat)
    display("new", result)
    save(HERE / "results.json", result)
