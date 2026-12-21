"""Run the frozen timing test, caller baselines and exploratory checks."""
import hashlib
import numpy as np

from inventory import OUT, OLD, HERE, read, dump, prev
from signals import paired, choice, scores, signals, windows
from grade import summarize, validate
from identify import identify


def load(e):
    with np.load(OUT/"measure"/(e["id"]+".npz")) as raw:
        series, db = raw["series"],raw["db"]
    if series.shape!=(len(e["birds"]),41,15) or db.shape!=(41,) or not (
            np.isfinite(series).all() and np.isfinite(db).all()):
        raise ValueError("Incomplete measurements")
    return series,db


def timing(events):
    deltas, correlations = {},{}
    for e in events:
        (track,),db = load(e)
        for name, signal in dict(**signals(track),audio=db).items():
            left,mid,right = windows(signal)
            deltas.setdefault(name,[]).append(mid-(left+right)/2)
            if name=="audio":
                continue
            waves = np.stack([signal[8:33],db[:25],db[8:33],db[16:]])
            if np.all(waves.std(axis=1)>1e-9):
                correlations.setdefault(name,[]).append(np.corrcoef(waves)[0,1:])
    tests = {name:paired(values) for name,values in deltas.items()}
    t = tests["combined"]
    passed = t["wins"]+t["losses"]>=30 and t["wins"]>t["losses"] and t["p"]<.05
    corr = {k:dict(n=len(v),mean=np.mean(v,axis=0).tolist(),
                   median=np.median(v,axis=0).tolist()) for k,v in correlations.items()}
    return dict(n=len(events),passes=bool(passed),sign_tests=tests,pearson_early_real_late=corr)


def previous(e, result):
    if "model" not in result:
        return None
    ids = [b["det"] for b in e["birds"]]
    order = [result["det_a"],result["det_b"]]
    if sorted(ids)!=sorted(order):
        raise ValueError("Different pair returned by 0132")
    vote = result["model"]
    if vote=="tie" or ids==order:
        return vote
    return {"A":"B","B":"A"}[vote]


def predict(e, old):
    series,_ = load(e)
    a,b = map(scores,series)
    def area(bird):
        x,y,u,v=bird["box"]
        return (u-x)*(v-y)
    x,y=e["birds"]
    result = {k:choice(a[k][1]-b[k][1]) for k in a}
    result["shifted"] = choice((a["combined"]-b["combined"])[[0,2]].mean())
    result["size"] = choice(area(x)-area(y))
    result["0132"] = previous(e,old)
    result["id"] = e["id"]
    return result


def main():
    for line in (HERE/"frozen.sha256").read_text().splitlines():
        expected,path=line.split()
        if hashlib.sha256((HERE/path).read_bytes()).hexdigest()!=expected:
            raise ValueError(f"Frozen file changed: {path}")
    data = read(OUT/"inventory.json")
    new = data["pairs"]+data["solo"]
    groups = {e["up"] for e in new}
    if len(groups)!=len(new) or groups & {e["up"] for e in read(OLD/"events.json")}:
        raise ValueError("Uploader overlap")
    results = {"timing":timing(data["solo"])}
    print(results["timing"],flush=True)
    key = read(OLD/"key.json")
    old = read(OLD/"predictions.json")
    if key["ids"][:key["primary"]]!=[e["id"] for e in data["dev"]]:
        raise ValueError("Development order changed")
    dev = {}
    for i,e in enumerate(data["dev"],1):
        tag = f"C{i:03}"
        dev[tag] = predict(e,old[tag])
    answers = read(OLD/"reviews/0132-first.json")
    primary = dict(answers,answers={k:v for k,v in answers["answers"].items() if k in dev})
    results["development"] = summarize(dev,[validate(primary,key["version"],dev)])
    key = read(OUT/"key.json")
    if key["ids"]!=[e["id"] for e in data["pairs"]]:
        raise ValueError("Fresh pair order changed")
    prev.setup()
    preds = {}
    for i,e in enumerate(data["pairs"],1):
        baseline = identify(prev.videos[e["key"]],e["start"],e["end"])
        preds[f"P{i:03}"] = predict(e,baseline)
    dump(OUT/"predictions.json",preds)
    pilot = validate(read(HERE/"visual_pilot.json"),key["version"],preds)
    results["ai_pilot"] = summarize(preds,[pilot])
    results["eligible_0132"] = sum(p["0132"] is not None for p in preds.values())
    from crossposts import sensitivity
    results["post_hoc_crosspost_check"] = sensitivity(data)
    dump(HERE/"results.json",results)
    print(results["development"],results["ai_pilot"],results["eligible_0132"])


if __name__=="__main__":
    main()
