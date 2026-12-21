"""Frozen scores. Compute identically at real and displaced times."""
import numpy as np
from scipy.stats import binomtest


def signals(track):
    quality, x, y, dx, dy, half, light, movement = track[:,:8].T
    strength, a, b, u, v, spread, span = track[:,8:].T
    trust = np.clip((quality-20)/40,0,1)
    # Support the initial split if an independent search at finer angular
    # resolution finds contrast between two prongs near the same hinge.
    aligned = (np.hypot(x-a,y-b)<12) & (dx*u+dy*v > .84*np.hypot(dx,dy)*np.hypot(u,v))
    fine = spread * aligned * np.clip((strength-12)/28,0,1)
    gape = trust * (half + .5*fine) / .4
    throat = trust * np.clip(movement/15,0,1)
    return {"combined":gape+throat, "gape":gape, "throat":throat, "profile":trust}


def windows(signal):
    return np.array([signal[t-3:t+4].mean() for t in (12,20,28)])


def scores(track):
    return {name:windows(signal) for name,signal in signals(track).items()}


def paired(deltas):
    values=np.asarray(deltas)
    wins=int((values>1e-9).sum())
    losses=int((values< -1e-9).sum())
    n=wins+losses
    result=dict(wins=wins,losses=losses,tied=len(values)-n)
    if n:
        test=binomtest(wins,n)
        result.update(rate=wins/n,ci95=list(test.proportion_ci()),p=test.pvalue)
    return result


def choice(delta):
    return "A" if delta>1e-9 else "B" if delta< -1e-9 else "tie"
