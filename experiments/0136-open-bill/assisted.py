"""Post-hoc intervention. Supply the 0135 strip position to the locator."""
from concurrent.futures import ProcessPoolExecutor
import pickle
import numpy as np

from clips136 import OUT, HERE, read, dump, Run, corpus, frames, masks
from classifier import calibrated, folds, score, postprocess
from sheets import profiles
from appearance import features
import measure
from measure import scan
from timing135 import compare


def localized(pixels,point,head):
    # Retain only hinge proposals inside the actual 0135 review strip.
    # Keep the same temporal path search, throat and wedge measurements.
    def inside(im):
        cells = scan(im)
        keep = (abs(cells[:,1:3]-point)<[55,45]).all(axis=1)
        cells[~keep] = 0
        return cells

    # measure.py is frozen in 0133. Override only in this isolated worker.
    original = measure.scan
    try:
        measure.scan = inside
        track = measure.measure(pixels,head)
    finally:
        measure.scan = original
    return features(pixels,track,head)


def extract(tag):
    return localized(frames(tag),locations[tag],head)


def events(mask):
    diff = np.diff(np.r_[0,mask.astype(int),0])
    return [(int(a),int(b-1)) for a,b in zip(np.flatnonzero(diff==1),np.flatnonzero(diff==-1))]


if __name__=="__main__":
    _,ref = corpus()
    locations = {tag:np.array([x,y]) for tag,x,y in profiles()}
    with np.load(OUT/"held_out.npz") as f:
        tags = f["tags"].tolist()
        original = postprocess(f["scores"]>=f["cutoffs"][:,None])
        fold_ids = f["fold"]
    with (OUT/"locator.pkl").open("rb") as f:
        head = pickle.load(f)
    y = np.stack([masks(ref[t]) for t in tags])
    job = Run("0136 assisted check",["describe","evaluate"])
    with job.stage("describe") as stage, ProcessPoolExecutor(6) as pool:
        values = []
        for i,x in enumerate(pool.map(extract,tags),1):
            values.append(x)
            if i%10==0 or i==len(tags):
                stage.update(i,total=len(tags))
    x = np.stack(values)
    result = np.zeros_like(y)
    with job.stage("evaluate") as stage:
        for i,(train,test) in enumerate(folds(len(y),5),1):
            assert np.all(fold_ids[test]==i)
            model,cal = calibrated(x[train],y[train])
            result[test] = postprocess(score(model,x[test])>=cal["cutoff"])
            stage.update(i,total=5)
    report = compare([ref[k] for k in tags],[events(z) for z in result])
    before = (y&original).any(1)
    after = (y&result).any(1)
    report.update(recovered_clips=int((~before&after).sum()),lost_clips=int((before&~after).sum()),
                  no_overlap=int((y.any(1)&~after).sum()))
    print(report)
    dump(HERE/"assisted.json",report)
