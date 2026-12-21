"""Nested evaluation and export. Audio is accessed only for a separate check."""
import hashlib
import pickle
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score

from clips136 import HERE, OLD, OUT, corpus, masks, intervals, read, dump, Run
from timing135 import compare, timing
from classifier import calibrated, folds, score, postprocess


def spans(binary):
    edges = np.diff(np.r_[0,binary.astype(int),0])
    return [(int(a),int(b-1)) for a,b in zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1))]


def accuracy(ref,guessed,continuous):
    result = compare(ref,[spans(x) for x in guessed])
    truth = np.stack([masks(s) for s in ref])
    result["average_precision"] = float(average_precision_score(truth.ravel(),continuous.ravel()))
    return result


def paired(y,first,second):
    counts = np.column_stack([y.sum(1),(first&y).sum(1),(second&y).sum(1),
                              first.sum(1),second.sum(1)])
    rng = np.random.default_rng(136)
    totals = counts[rng.integers(0,len(y),(10000,len(y)))].sum(axis=1).T
    actual,a,b,na,nb = totals
    def interval(v):
        return np.quantile(v,[.025,.975]).tolist()
    return dict(recall_delta=float(((first&y).sum()-(second&y).sum())/y.sum()),
                recall_delta_ci95=interval((a-b)/np.maximum(1,actual)),
                precision_delta_ci95=interval(a/np.maximum(1,na)-b/np.maximum(1,nb)),
                added_open=int((y&first&~second).sum()),
                lost_open=int((y&~first&second).sum()))


def benchmark(truth,outputs,indices):
    return {name:accuracy([truth[i] for i in indices],binary[indices],raw[indices])
            for name,(binary,raw) in outputs.items()}


def main():
    for line in (HERE/"frozen.sha256").read_text().splitlines():
        sha,name=line.split()
        if hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=sha:
            raise ValueError("Changed analysis file: "+name)
    rows,ref = corpus()
    tags = [e["tag"] for e in rows if ref[e["tag"]] is not None]
    truth = [ref[t] for t in tags]
    y = np.stack([masks(s) for s in truth])
    old = np.array([bool(e.get("reused")) for e in rows if ref[e["tag"]] is not None])
    if y.shape!=(58,51) or y.sum()!=802 or old.sum()!=47:
        raise ValueError("Unexpected labels")
    with np.load(OUT/"features.npz") as f:
        bank = {k:f[k] for k in f}
    x = np.stack([bank[t] for t in tags])
    if not np.isfinite(x).all():
        raise ValueError("Bad descriptor")
    with np.load(OLD/"traces.npz") as f:
        original = np.stack([f[t] for t in tags])
    baseline = x[:,:,0]
    predictions = np.full(y.shape,np.nan)
    cutoffs = np.full(len(y),np.nan)
    split = np.zeros(len(y),int)
    details = []
    with Run("0136 classifier",["fit"]).stage("fit") as stage:
        for i,(train,test) in enumerate(folds(len(tags),5),1):
            model,cal = calibrated(x[train],y[train])
            predictions[test] = score(model,x[test])
            cutoffs[test] = cal["cutoff"]
            split[test] = i
            details.append(dict(**cal,test_clips=len(test)))
            stage.update(i,total=7)
        transfer_model,cal = calibrated(x[old],y[old])
        transfer = score(transfer_model,x[~old])
        stage.update(6,total=7)
        final,settings = calibrated(x,y)
        stage.update(7,total=7)
    if not np.isfinite(predictions).all() or not np.isfinite(cutoffs).all():
        raise ValueError("Incomplete outer fold predictions")
    base = postprocess(baseline>=.15)
    legacy = postprocess(original>=.15)
    votes = postprocess(predictions>=cutoffs[:,None])
    outputs = dict(classifier=(votes,predictions),control=(base,baseline),published=(legacy,original))
    report = dict(clips=len(tags),frames=y.size,open_frames=int(y.sum()),folds=details,
                  held_out=benchmark(truth,outputs,np.arange(len(y))),
                  paired_control=paired(y,votes,base),paired_published=paired(y,votes,legacy))
    held = np.flatnonzero(~old)
    report["transfer"] = benchmark(truth,dict(control=outputs["control"],published=outputs["published"]),held)
    report["transfer"].update(calibration=cal,classifier=accuracy([truth[i] for i in held],
                                postprocess(transfer>=cal["cutoff"]),transfer))
    report["passes"] = bool(report["held_out"]["classifier"]["frames"]["precision"]>=.80
                            and report["paired_control"]["recall_delta_ci95"][0]>0)
    report["final_calibration"] = settings
    with (OUT/"classifier.pkl").open("wb") as f:
        pickle.dump((final,settings["cutoff"]),f)
    np.savez(OUT/"held_out.npz",tags=tags,fold=split,scores=predictions,cutoffs=cutoffs,
             control=baseline,published=original,transfer=transfer,transfer_tags=np.array(tags)[held])
    # Only this diagnostic uses audio times. Unreadable clips have no
    # supervision and are scored by the final all-readable fit.
    estimated = {t:spans(v) for t,v in zip(tags,votes)}
    for t in ref:
        if t not in estimated:
            estimated[t] = spans(postprocess(score(final,bank[t])>=settings["cutoff"]))
    dump(OUT/"predictions.json",estimated)
    all_tags = [e["tag"] for e in rows]
    report["audio_check"] = dict(classifier=timing(rows,[estimated[t] for t in all_tags]),
        control=timing(rows,[intervals(bank[t][:,0]) for t in all_tags]),
        published=timing(rows,[read(OLD/"predictions.json")[t] for t in all_tags]))
    dump(HERE/"results.json",report)
    print(report)


if __name__=="__main__":
    main()
