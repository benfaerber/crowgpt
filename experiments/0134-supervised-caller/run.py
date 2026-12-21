"""Evaluate out of fold, then fit research models for use on new recordings."""
from ast import literal_eval
from collections import Counter

import numpy as np
from sklearn.metrics import roc_auc_score
from scipy.stats import binomtest

from dataset import OUT, HERE, read, dump
from motion import FITS, NAMES, N_VIDEO
from models import contrast, rank_fit, rank_score, visible_fit, visible_score

DRAWS = 9999
METHODS = ("combined","video","shifted","shifted_audio","size")


def area(bird):
    x,y,u,v = bird["box"]
    return (u-x)*(v-y)


def evaluate(rows, arrays, transfer=False):
    fold = np.array([e["fold"] for e in rows])
    deck = np.array([e["deck"] for e in rows])
    labels = np.array([{"A":1,"B":-1}.get(e["label"],0) for e in rows])
    named = labels!=0
    rng = np.random.default_rng(134)
    draws = 0 if transfer else DRAWS
    perm = labels[:,None]*rng.choice([-1,1],size=(len(rows),draws))
    all_y = np.column_stack([labels,perm])
    scores = {k:np.full(len(rows),np.nan) for k in METHODS}
    scores["size"] = np.array([area(e["birds"][0])-area(e["birds"][1]) for e in rows])
    visibility = np.full(len(rows),np.nan)
    held = np.zeros(len(rows),int)
    null = np.zeros(draws,int)
    for f in ([-2] if transfer else range(5)):
        test = deck=="0133" if transfer else fold==f
        train = ~test
        use = train & named
        held[test] += 1
        x = arrays[FITS.index(f)]
        real = x[:,0]
        # Batch all 9,999 supervised refits with identical label-free descriptors.
        scale,coef = rank_fit(real[use],all_y[use])
        scores["combined"][test] = rank_score(real[test],(scale,coef[:,0]))
        null += (rank_score(real[test],(scale,coef[:,1:]))*perm[test]>1e-10).sum(0)
        video = real[:,:,:N_VIDEO]
        scores["video"][test] = rank_score(video[test],rank_fit(video[use],labels[use]))
        for key,start in (("shifted",1),("shifted_audio",3)):
            scores[key][test] = rank_score(x[test,start:start+2],(scale,coef[:,0])).mean(1)
        visibility[test] = visible_score(real[test],visible_fit(real[train],named[train]))
    expected = deck=="0133" if transfer else np.ones(len(rows),bool)
    if not np.array_equal(held,expected) or not all(
            np.isfinite(v[expected]).all() for v in [*scores.values(),visibility]):
        raise ValueError("Each test card must be scored exactly once")
    mask = named & expected

    def tally(which):
        out = dict(n=int(which.sum()))
        for name,v in scores.items():
            out[name] = dict(correct=int((v[which]*labels[which]>1e-10).sum()),
                             ties=int((abs(v[which])<=1e-10).sum()))
        return out

    headline = tally(mask)
    hit = headline["combined"]["correct"]
    result = dict(ranking=headline)
    result["single_choice"] = dict(n=int(expected.sum()), named=int(mask.sum()),
        auc=float(roc_auc_score(named[expected],visibility[expected])),
        correct=int(((visibility[expected]>0)==named[expected]).sum()))
    if not transfer:
        p = float((1+(null>=hit).sum())/(draws+1))
        result["test"] = dict(draws=draws, p=p, passes=bool(p<.05 and
            all(hit>headline[k]["correct"] for k in ("size","video","shifted"))))
        result["by_deck"] = {k:tally(mask & (deck==k)) for k in sorted(set(deck.tolist()))}
        comparisons = {}
        for k in METHODS[1:]:
            a = (scores["combined"][mask]*labels[mask]>1e-10)
            b = (scores[k][mask]*labels[mask]>1e-10)
            wins,losses = int((a&~b).sum()),int((~a&b).sum())
            comparisons[k] = dict(only_combined=wins, only_control=losses)
        result["paired_differences"] = comparisons
    private = {e["tag"]:dict(**{k:float(v[i]) for k,v in scores.items()},
                             single_choice=float(visibility[i]))
               for i,e in enumerate(rows) if expected[i]}
    return result,private


def main():
    rows = read(OUT/"cards.json")
    with np.load(OUT/"motion.npz") as raw:
        if raw["ids"].tolist()!=[e["id"] for e in rows] or raw["names"].tolist()!=NAMES:
            raise ValueError("Descriptor cache mismatch")
        arrays = raw["array"]
    with np.load(OUT/"centers.npz") as raw:
        centers = {literal_eval(k):raw[k] for k in raw}
    err = np.array([np.linalg.norm(centers[(e["fold"],)][i]-e["heads"],axis=-1)
                    for i,e in enumerate(rows) if e["heads"]])
    cv, predictions = evaluate(rows,arrays)
    transfer, checks = evaluate(rows,arrays,True)
    dump(OUT/"predictions.json",dict(cv=predictions,transfer=checks))
    results = dict(cards=read(OUT/"counts.json"),
                   head_location=dict(n=err.size, median_px=float(np.median(err)),
                                      within_32px=int((err<=32).sum())),
                   cross_validation=cv, transfer=transfer)
    dump(HERE/"results.json",results)

    # Export separately. No final-fit predictions are used to report accuracy.
    x = arrays[FITS.index(-1),:,0]
    y = np.array([{"A":1,"B":-1}.get(e["label"],0) for e in rows])
    use = y!=0
    rank = rank_fit(x[use],y[use])
    visible = visible_fit(x,use)
    dump(OUT/"model.json",dict(features=NAMES, rank=[a.tolist() for a in rank],
                               visible=[a.tolist() for a in visible]))
    print((HERE/"results.json").read_text())


if __name__=="__main__":
    main()
