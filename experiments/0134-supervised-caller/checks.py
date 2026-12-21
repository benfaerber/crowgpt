"""Post-hoc checks for head localization and sensitivity to the fold assignment."""
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from multiprocessing import get_context

import numpy as np

from dataset import OUT, HERE, Run, read, load, dump
from locate import describe, fit, predict, center_for
from motion import N_VIDEO, NAMES, local
from models import rank_fit, rank_score


def audit(x, y, fold):
    named = y!=0
    counts = dict(combined=0,video=0,shifted=0)
    for f in range(5):
        use = named & (fold!=f)
        test = named & (fold==f)
        for method in counts:
            n = N_VIDEO if method=="video" else len(NAMES)
            v = x[f,:,:,:,:n]
            model = rank_fit(v[use,0],y[use])
            if method=="shifted":
                pred = rank_score(v[test,1:3],model).mean(1)
            else:
                pred = rank_score(v[test,0],model)
            counts[method] += int((pred*y[test]>1e-10).sum())
    return counts


def measures(i, centers):
    scaled,db,duration = samples[i]
    return np.array([[local(b,db,duration,c,s,s) for b,c in zip(scaled,centers)]
                     for s in (0,-8,8)])


def repeat(seed):
    rng = np.random.default_rng(seed)
    cards = [e.copy() for e in rows]
    for source in ("0132","0133"):
        ix = [i for i,e in enumerate(rows) if e["deck"]==source]
        for j,i in enumerate(rng.permutation(ix)):
            cards[i]["fold"] = j%5
    folds = np.array([e["fold"] for e in cards])
    centers = {}
    for exclude in [*((j,) for j in range(5)),*combinations(range(5),2)]:
        use = annotated & ~np.isin(folds,exclude)
        centers[exclude] = predict(fit(descriptors,heads,use),descriptors)
    x = np.empty((5,len(cards),3,2,len(NAMES)))
    for i,e in enumerate(cards):
        for f in range(5):
            x[f,i] = measures(i,center_for(centers,f,e)[i])
    return audit(x,labels,folds)


if __name__ == "__main__":
    rows = read(OUT/"cards.json")
    heads = np.array([e["heads"] or [[np.nan]*2]*2 for e in rows])
    annotated = np.isfinite(heads[:,0,0])
    labels = np.array([{"A":1,"B":-1}.get(e["label"],0) for e in rows])
    samples, descriptors = [], []
    for e in rows:
        images,db = load(e)
        descriptors.append([describe(b[20]) for b in images])
        scaled = images.reshape(2,41,56,4,56,4).mean(axis=(3,5)).reshape(2,41,-1)
        samples.append((scaled,db,e["end"]-e["start"]))
    descriptors = np.array(descriptors)
    subset = np.where(annotated)[0]
    folds = np.array([e["fold"] for e in rows])
    with np.load(OUT/"motion.npz") as raw:
        automatic = raw["array"][:5,annotated,:3]
    marked = np.stack([measures(i,heads[i]) for i in subset])
    report = dict(only_0132=dict(named=int((labels[annotated]!=0).sum()),
        automatic=audit(automatic,labels[annotated],folds[annotated]),
        marked=audit(np.broadcast_to(marked,automatic.shape),labels[annotated],folds[annotated])))
    print(report,flush=True)
    seeds = range(135,145)
    with Run("0134 split sensitivity",["repeat"]).stage("repeat") as stage, \
            ProcessPoolExecutor(5,mp_context=get_context("fork")) as pool:
        results = []
        for i,result in enumerate(pool.map(repeat,seeds)):
            results.append(result)
            stage.update(i+1,total=len(seeds))
    report["additional_splits"] = results
    report["mean_correct"] = {k:float(np.mean([r[k] for r in results])) for k in results[0]}
    dump(HERE/"checks.json",report)
    print(report)
