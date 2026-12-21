"""Compute visual traces only. No access to target positions or timing keys."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from cohort import OUT, Run
from sheets import profiles
from measure import measure,scan
from detector import train
from signals import signals


def trace(tag):
    frames = np.load(OUT/"silent"/(tag+".npy"))
    return signals(measure(frames,model))["gape"]


if __name__=="__main__":
    tags=[tag for tag,_,_ in profiles()]
    model=train(scan)
    with Run("0135 profiles",["trace"]).stage("trace") as stage, ProcessPoolExecutor(6) as pool:
        data={}
        for i,(tag,gape) in enumerate(zip(tags,pool.map(trace,tags)),1):
            data[tag]=gape
            if i%10==0 or i==len(tags):
                stage.update(i,total=len(tags))
    np.savez(OUT/"traces.npz",**data)
