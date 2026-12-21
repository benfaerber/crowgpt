"""Train on the frames of whole recordings, calibrate on withheld recordings."""
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.model_selection import KFold


def postprocess(active):
    """Bridge one missing frame, then delete isolated positives."""
    a = np.array(active, dtype=bool, copy=True)
    a[...,1:-1] |= a[...,:-2] & a[...,2:]
    pairs = a[...,1:] & a[...,:-1]
    keep = np.zeros_like(a)
    keep[...,1:] |= pairs
    keep[...,:-1] |= pairs
    return keep


def fit(x,y):
    model = ExtraTreesClassifier(n_estimators=192,min_samples_leaf=8,max_depth=12,
                                 random_state=136,n_jobs=3)
    return model.fit(x.reshape(-1,x.shape[-1]),y.reshape(-1))


def score(model,x):
    return model.predict_proba(x.reshape(-1,x.shape[-1]))[:,1].reshape(x.shape[:-1])


def select(scores,y):
    cuts = np.arange(1,100)/100
    votes = postprocess(scores[None,:,:]>=cuts[:,None,None])
    n = votes.sum(axis=(1,2))
    hits = (votes & y).sum(axis=(1,2))
    precision = hits/np.maximum(1,n)
    valid = (n>=50)&(precision>=.80)
    eligible = np.flatnonzero(valid if valid.any() else n>=50)
    if not len(eligible):
        raise ValueError("No cutoff has enough predictions")
    def key(i):
        return (hits[i],precision[i]) if valid.any() else (precision[i],hits[i])
    best = max(eligible,key=key)
    return dict(cutoff=float(cuts[best]),fallback=not bool(valid.any()),
                inner_precision=float(precision[best]),inner_recall=float(hits[best]/y.sum()))


def folds(n,splits):
    return KFold(splits,shuffle=True,random_state=136).split(np.arange(n))


def calibrated(x,y):
    predicted = np.full(y.shape,np.nan)
    for train,test in folds(len(y),4):
        predicted[test] = score(fit(x[train],y[train]),x[test])
    if not np.isfinite(predicted).all():
        raise ValueError("Missing calibration scores")
    return fit(x,y),select(predicted,y)
