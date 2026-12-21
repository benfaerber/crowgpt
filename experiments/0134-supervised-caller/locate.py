"""Cross-fit a small head locator on midpoint frames, without caller labels."""
from itertools import combinations
import pickle
import numpy as np
from scipy.ndimage import gaussian_filter
from sklearn.ensemble import ExtraTreesClassifier

from dataset import OUT, read, load, Run

Y, X = np.mgrid[24:153:16,24:201:16]
GRID = np.column_stack((X.ravel(), Y.ravel()))


def describe(image):
    # Reflect around candidates left of center so a bird looking out of
    # the crop has the same orientation on either side.
    image = gaussian_filter(image.astype(np.float32), 4)
    x,y = GRID.T
    features = [np.column_stack((abs(x-112), y))]
    for stride in (8,16):
        dy,dx = np.mgrid[-4:6,-5:5]
        yy = y[:,None] + dy.ravel()*stride
        xx = x[:,None] + dx.ravel()*stride*np.where(x<112,-1,1)[:,None]
        patch = image[yy.clip(0,223),xx.clip(0,223)]
        z = (patch-patch.mean(1,keepdims=True))/(10+patch.std(1,keepdims=True))
        features.extend([z, patch[:,::4]])
    return np.column_stack(features).astype(np.float32)


def fit(features, heads, use):
    distance = np.linalg.norm(GRID-heads[use,...,None,:], axis=-1)
    keep = (distance<21) | (distance>36)
    model = ExtraTreesClassifier(n_estimators=64, min_samples_leaf=3, max_features="sqrt",
                                 class_weight="balanced", random_state=134)
    return model.fit(features[use][keep], distance[keep]<21)


def predict(model, features):
    weights = model.predict_proba(features.reshape(-1,features.shape[-1]))[:,1]
    weights = weights.reshape(features.shape[:-1])
    peak = GRID[weights.argmax(axis=-1)]
    # Average immediate neighbors of the peak, never distant competing heads.
    near = np.linalg.norm(GRID-peak[...,None,:],axis=-1)<26
    votes = (weights+.00001)**2 * near
    return (votes @ GRID) / votes.sum(-1,keepdims=True)


def omitted(test, own):
    # -1 is the final fit. -2 denotes a transfer to the second deck.
    if test == -2:
        return (own,) if own>=0 else ()
    return tuple(sorted({k for k in (test,own) if k>=0}))


def center_for(centers, test, row):
    own = row["fold"] if test != -2 or row["deck"] == "0132" else -1
    return centers[omitted(test,own)]


def main():
    rows = read(OUT/"cards.json")
    features = np.stack([[describe(b[20]) for b in load(e)[0]] for e in rows])
    heads = np.array([e["heads"] or [[np.nan]*2]*2 for e in rows])
    folds = np.array([e["fold"] for e in rows])
    masks = [(),*((j,) for j in range(5)),*combinations(range(5),2)]
    centers = {}
    with Run("0134 head location",["fit"]).stage("fit") as stage:
        for i,exclude in enumerate(masks):
            use = np.isfinite(heads[:,0,0]) & ~np.isin(folds,exclude)
            model = fit(features,heads,use)
            centers[exclude] = predict(model,features)
            if not exclude:
                with (OUT/"locator.pkl").open("wb") as f:
                    pickle.dump(model,f)
            stage.update(i+1,total=len(masks))
    np.savez(OUT/"centers.npz", **{str(k):v for k,v in centers.items()})
    errors = [np.linalg.norm(centers[(e["fold"],)][i]-heads[i],axis=-1)
              for i,e in enumerate(rows) if e["heads"]]
    print("Held-out locator: median px, fraction within 32 px",
          np.median(errors), np.mean(np.array(errors)<=32))


if __name__ == "__main__":
    main()
