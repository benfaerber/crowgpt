"""Cache label-free tracks for the new classifier and its control."""
import pickle
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from clips136 import OUT, corpus, frames, Run
from locator import fit
from measure import measure


def track(tag):
    return measure(frames(tag),locator)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    rows,_ = corpus()
    locator = fit(rows)
    with (OUT/"locator.pkl").open("wb") as f:
        pickle.dump(locator,f)
    tags = [e["tag"] for e in rows]
    with Run("0136 head tracks",["scan"]).stage("scan") as stage, ProcessPoolExecutor(6) as pool:
        data = {}
        for i,(tag,tr) in enumerate(zip(tags,pool.map(track,tags)),1):
            data[tag] = tr
            if i%10==0 or i==len(tags):
                stage.update(i,total=len(tags))
    np.savez(OUT/"tracks.npz",**data)
