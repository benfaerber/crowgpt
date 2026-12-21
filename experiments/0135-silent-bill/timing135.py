"""Compare fixed silent opening intervals with hidden audio times."""
import hashlib
import numpy as np
from scipy.optimize import linear_sum_assignment
from cohort import OUT,HERE,read,dump
from sheets import profiles

N = 51
DRAWS = 99999


def intervals(values):
    active = np.asarray(values)>=.15
    active[1:-1] |= active[:-2] & active[2:]
    edges = np.diff(np.r_[0,active.astype(int),0])
    return [(int(a),int(b-1)) for a,b in zip(np.where(edges==1)[0],np.where(edges==-1)[0])
            if b-a>=2]


def labels():
    result = {}
    for line in (HERE/"reference.txt").read_text().splitlines():
        code,*tokens = line.split()
        tag = f"S{int(code):03}"
        if tokens==["?"]:
            result[tag] = None
        elif tokens==["-"]:
            result[tag] = []
        else:
            result[tag] = [tuple(map(int,t.split("-"))) for t in tokens]
            prev = -1
            for a,b in result[tag]:
                if not prev<a<b<N:
                    raise ValueError(tag)
                prev = b
    if list(result)!=[t for t,_,_ in profiles()]:
        raise ValueError("Mismatched strips")
    return result


def boundaries(spans):
    return np.array(spans,dtype=float).reshape(-1,2)*40 + [-20,20]


def audio(event, centers):
    half = 500*(event["end"]-event["start"])
    return np.asarray(centers)[...,None]*40 + [-half,half]


def hit(spans, audio_ranges):
    diffs = abs(boundaries(spans) - audio_ranges[...,None,:])
    return (diffs.max(-1)<=120+1e-7).any(-1)


def timing(rows, spans):
    positions = np.arange(15,36)
    observed, possibilities, errors = [],[],[]
    for e,s in zip(rows,spans,strict=True):
        observed.append(hit(s,audio(e,e["target"]+np.array([-8,0,8]))))
        possibilities.append(hit(s,audio(e,positions)))
        if s:
            err = boundaries(s)-audio(e,e["target"])
            errors.append(err[np.abs(err).max(1).argmin()])
    early,real,late = map(int,np.sum(observed,axis=0))
    options = np.array(possibilities)
    rng = np.random.default_rng(135)
    # A uniform draw per clip is equivalent to a Bernoulli with the fraction
    # of the 21 possible midpoint positions that would count as a hit.
    odds = options.mean(axis=1)
    null = (rng.random((DRAWS,len(rows)))<odds).sum(1)
    p = float((1+(null>=real).sum())/(DRAWS+1))
    out = dict(clips=len(rows),with_openings=len(errors),events=sum(map(len,spans)),
               hits=real,earlier=early,later=late,expected=float(odds.sum()),p=p,
               passes_timing_test=p<.025)
    if errors:
        out["closest_median_absolute_ms"] = np.median(abs(np.array(errors)),axis=0).tolist()
        out["closest_median_signed_ms"] = np.median(errors,axis=0).tolist()
    return out


def masks(spans):
    mask = np.zeros(N,bool)
    for a,b in spans:
        mask[a:b+1] = True
    return mask


def matches(a,b):
    distances = abs(boundaries(a)[:,None,:]-boundaries(b)[None,:,:]).max(-1)
    ok = distances<=120
    rows,cols = linear_sum_assignment(~ok)
    return int(ok[rows,cols].sum())


def metrics(common,predicted,actual):
    return dict(matches=common, predicted=predicted, reference=actual,
                precision=common/max(1,predicted),recall=common/max(1,actual),
                f1=2*common/max(1,predicted+actual))


def compare(ref,pred):
    keep = [(a,b) for a,b in zip(ref,pred,strict=True) if a is not None]
    truth = np.stack([masks(a) for a,b in keep])
    guessed = np.stack([masks(b) for a,b in keep])
    return dict(readable=len(keep), no_visible_gap=sum(not a for a,b in keep),
                false_alert_clips=sum(not a and bool(b) for a,b in keep),
                frames=metrics(int((truth&guessed).sum()),int(guessed.sum()),int(truth.sum())),
                events=metrics(sum(matches(a,b) for a,b in keep),
                               sum(len(b) for a,b in keep),sum(len(a) for a,b in keep)))


def summarize(rows, ref, pred):
    r = [ref[e["tag"]] for e in rows]
    s = [pred[e["tag"]] for e in rows]
    human = timing(rows,[a or [] for a in r])
    automatic = timing(rows,s)
    return dict(visual=human,automatic=automatic,agreement=compare(r,s))


def main():
    for line in (HERE/"frozen.sha256").read_text().splitlines():
        sha,name = line.split()
        if hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=sha:
            raise ValueError("Changed frozen file: "+name)
    ref = labels()
    with np.load(OUT/"traces.npz") as raw:
        if set(raw)!=set(ref) or any(raw[k].shape!=(N,) or not np.isfinite(raw[k]).all() for k in raw):
            raise ValueError("Incomplete traces")
        pred = {tag:intervals(raw[tag]) for tag in ref}
    dump(OUT/"predictions.json",pred)
    key = read(OUT/"key.json")
    rows = [e for e in key if e["tag"] in ref]
    if len(rows)!=75 or len({e["up"] for e in rows})!=75:
        raise ValueError("Bad cohort")
    result = dict(screened=len(key),prior_unused=sum(not e.get("reused") for e in key),
                  unused_uploaders=sum(e["fresh"] for e in rows),
                  all=summarize(rows,ref,pred),
                  unused_recordings=summarize([e for e in rows if not e.get("reused")],ref,pred),
                  earlier_solo=summarize([e for e in rows if e.get("reused")],ref,pred))
    a = result["all"]["automatic"]
    result["meets_usefulness_bar"] = a["passes_timing_test"] and 2*a["hits"]>=len(rows)
    dump(HERE/"results.json",result)
    print(result)


if __name__=="__main__":
    main()
