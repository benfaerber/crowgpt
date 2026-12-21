"""Replicate the 0133 head fit with all 0135 uploader groups excluded."""
import numpy as np
from scipy.ndimage import gaussian_filter
from sklearn.ensemble import ExtraTreesClassifier

from clips136 import OLD, read
from detector import descriptor, HERE as HEADS
from measure import scan


def fit(rows):
    exclude = {e["up"] for e in rows}
    data = OLD.parent/"0133-bill-and-throat"
    events = read(data/"inventory.json")["dev"]
    centers = np.loadtxt(HEADS/"heads.txt").reshape(-1,2,2)*2.24
    samples, targets = [], []
    sources = set()
    for event,points in zip(events,centers,strict=True):
        if event["up"] in exclude:
            continue
        sources.add(event["up"])
        with np.load(data/"clips"/(event["id"]+".npz")) as raw:
            for im,center in zip(raw["pixels"][:,20],points):
                image = gaussian_filter(im.astype(np.float32),1.)
                found = scan(image)
                found = found[found[:,0]>15]
                if len(found):
                    dist = np.linalg.norm(found[:,1:3]-.45*found[:,3:5]-center,axis=1)
                    samples.append(descriptor(image,found))
                    targets.extend(dist<25)
    if sources & exclude or len(sources)!=68:
        raise ValueError("Unexpected head supervision")
    return ExtraTreesClassifier(n_estimators=64,min_samples_leaf=3,class_weight="balanced",
                                random_state=133).fit(np.vstack(samples),targets)
