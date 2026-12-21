"""Evaluate held-out landmarks on annotated stills and all readable strips."""
import hashlib
import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score

from points import NAMES, dataset, OLD, OUT, HERE, corpus
from sample import dump, masks
from classifier import postprocess
from timing135 import compare


def length(v):
    return np.linalg.norm(v,axis=-1)


def geometry(xy):
    upper,lower,corner = xy[...,1,:],xy[...,2,:],xy[...,3,:]
    a,b = upper-corner,lower-corner
    product = length(a)*length(b)
    cosine = (a*b).sum(axis=-1)/np.maximum(product,1e-10)
    angle = np.degrees(np.arccos(np.clip(cosine,-1,1)))
    return length(upper-lower),np.where(product>1e-6,angle,np.nan)


def point_stats(true,est):
    distances = length(true-est)
    result = {}
    for i,name in enumerate(NAMES):
        valid = distances[np.isfinite(distances[:,i]),i]
        result[name] = dict(n=len(valid),median_px=float(np.median(valid)),
                            within_10=int((valid<=10).sum()),rate=float((valid<=10).mean()))
    valid = np.isfinite(distances[:,1:3]).all(1)
    success = (distances[:,1:3]<=10).all(1)
    gap,_ = geometry(true)
    for name,subset in (("both_tips",valid),("separated",valid&(gap>0)),("shared",valid&(gap==0))):
        result[name] = dict(n=int(subset.sum()),within_10=int(success[subset].sum()),
                            rate=float(success[subset].mean()))
    return result


def events(row):
    changes = np.diff(np.r_[0,row.astype(int),0])
    return [(int(a),int(b-1)) for a,b in zip(np.where(changes==1)[0],np.where(changes==-1)[0])]


def assess_strips(bank,ref):
    with np.load(OLD.parent/"0136-open-bill"/"held_out.npz") as raw:
        tags = raw["tags"].tolist()
        prior = raw["scores"]
        previous = postprocess(prior>=raw["cutoffs"][:,None])
    gap,_ = geometry(np.stack([bank[t][:,:,:2] for t in tags]))
    truth = np.stack([masks(ref[t]) for t in tags])
    votes = postprocess(gap>=5)
    old_hit = (previous&truth).any(1)
    new_hit = (votes&truth).any(1)
    summary = dict(new_overlap=int((new_hit&~old_hit).sum()),
                   lost_overlap=int((old_hit&~new_hit).sum()),
                   neither_overlaps=int((~new_hit&~old_hit&truth.any(1)).sum()))
    for method,vals,binary in [("landmarks",gap,votes),("0136",prior,previous)]:
        result = compare([ref[t] for t in tags],[events(r) for r in binary])
        result.update(auc=float(roc_auc_score(truth.ravel(),vals.ravel())),
                      avg_precision=float(average_precision_score(truth.ravel(),vals.ravel())))
        summary[method]=result
    return summary


def main(detail=False):
    source = "detail" if detail else "pred"
    if detail:
        for line in (HERE/"refinement.sha256").read_text().splitlines():
            sha,name = line.split()
            if hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=sha:
                raise ValueError("Changed file "+name)
    for line in (HERE/"frozen.sha256").read_text().splitlines():
        sha,name = line.split()
        if hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=sha:
            raise ValueError("Changed file "+name)
    items,_,true,fold,split = dataset()
    rows,ref = corpus()
    bank = {}
    for f in range(1,6):
        with np.load(OUT/f"{source}{f}.npz") as z:
            if set(z)!={k for k in split if split[k]==f}:
                raise ValueError("Incorrect split")
            for k in z:
                if z[k].shape!=(51,4,3) or not np.isfinite(z[k]).all():
                    raise ValueError("Bad prediction")
                bank[k]=z[k]
    estimate = np.stack([bank[t][j,:,:2] for t,j in items])
    mean = np.stack([np.nanmean(true[fold!=f],axis=0) for f in fold])
    gap,angle = geometry(true)
    predicted,ang = geometry(estimate)
    valid = np.isfinite(gap)
    visible = np.isfinite(angle)&np.isfinite(ang)
    marks = np.array([masks(ref[t])[j] for t,j in items])
    pts = point_stats(true,estimate)
    stats = dict(stills=len(items), clips=len(split), points=pts, mean_position=point_stats(true,mean),
        passes=bool(pts["both_tips"]["rate"]>=.7 and pts["eye"]["rate"]>=.7),
        gap=dict(n=int(valid.sum()),disagreed_with_strip=int(((gap>0)!=marks)[valid].sum()),
                 auc=float(roc_auc_score(gap[valid]>0,predicted[valid])),
                 mae_px=float(np.mean(abs(predicted[valid]-gap[valid]))),
                 closed_baseline_mae_px=float(gap[valid].mean()),
                 median_predicted_open=float(np.median(predicted[valid&(gap>0)])),
                 median_predicted_closed=float(np.median(predicted[valid&(gap==0)]))),
        angle=dict(n=int(visible.sum()),median_abs_error_deg=float(np.median(abs(ang-angle)[visible])),
                   median_reference_deg=float(np.median(angle[visible])),
                   median_predicted_deg=float(np.median(ang[visible]))),
        full_strips=assess_strips(bank,ref))
    dump(HERE/("refined.json" if detail else "results.json"),stats)
    np.savez(OUT/("close.npz" if detail else "scored.npz"),truth=true,estimated=estimate,fold=fold)
    print(stats)


