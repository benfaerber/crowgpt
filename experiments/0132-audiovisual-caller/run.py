"""Train on weak timing supervision. The caller labels never enter this program."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from prepare import OUT, Run, dump, read
from review import order

SHIFTS = (-1, 0, 1)  # units of 400 ms


def features(bird, pixels, duration):
    """Three views of the same track, with the same +/-400 ms support each."""
    x, y, u, v = np.array(bird["boxes"]).T
    log_w, log_h = np.log(u-x), np.log(v-y)
    # 56 px, identical spatial mapping for all frames, temporal differencing
    # removes the static background. Two spatial scales and a rim control.
    frames = pixels.reshape(41, 56, 4, 56, 4).mean(axis=(2, 4)).astype(float)
    yy, xx = np.indices(frames.shape[1:])
    radius = np.maximum(abs(yy-27.5), abs(xx-27.5))
    masks = {"core": radius < 13, "outer": (radius >= 13) & (radius < 22), "rim": radius >= 22}
    # Measure change across an 80 ms span, then compare onset, middle and
    # offset with the flanks. These are motion proxies, not bill landmarks.
    movement = np.abs(frames[2:] - frames[:-2])
    half = min(7, max(1, round(duration*25/2)))
    result = []
    for shift in SHIFTS:
        f, t = 4+2*shift, 20+10*shift
        row = {}
        for name, signal in (("width", log_w), ("height", log_h)):
            row[name] = signal[f] - (signal[f-2]+signal[f+2])/2
            row[name+"_short"] = signal[f] - (signal[f-1]+signal[f+1])/2
            row[name+"_slope"] = signal[f+1]-signal[f-1]
        patch = frames[t-10:t+11]
        # Increase in dark pixels compared to frames on either side.
        threshold = (np.percentile(patch, 85)+np.percentile(patch, 15))/2
        shadow = (patch < threshold).mean(axis=(1, 2))
        row["shadow"] = shadow[9:12].mean() - (shadow[:4].mean()+shadow[-4:].mean())/2
        for region, mask in masks.items():
            motion = movement[t-10:t+9, mask].mean(axis=1)
            norm = np.log(1+motion)
            flank = (norm[:2].mean()+norm[-2:].mean())/2
            onset = norm[8-half:11-half].mean()
            offset = norm[8+half:11+half].mean()
            row[region+"_on"] = onset-flank
            row[region+"_off"] = offset-flank
            row[region+"_mid"] = norm[8:11].mean()-flank
            # Reversible local changes (a pose held just during the caw).
            before, during, after = [patch[i:i+3, mask].mean(axis=0) for i in (0, 9, 18)]
            row[region+"_return"] = np.log1p(
                (abs(during-before)+abs(during-after)-abs(after-before)).clip(0).mean())
        result.append(row)
    return result


def extract(event):
    with np.load(OUT/"crops"/(event["id"]+".npz")) as f:
        pixels = f["pixels"]
    return [features(b, p, event["end"]-event["start"]) for b,p in zip(event["birds"], pixels)]


def split(events):
    excluded = {e["up"] for e in events if len(e["birds"]) == 2}
    solo = [e for e in events if e["up"] not in excluded]
    return [[e for e in solo if int(e["up"], 16) % 2 == parity] for parity in (0, 1)]


def train(events, arrays):
    # Fit a pairwise preference model on both orders of each comparison.
    # Equal total weight per uploader. No absolute bird size in the predictors.
    n = Counter(e["up"] for e in events)
    diffs, weights = [], []
    for e in events:
        early, mid, late = arrays[e["id"]][0]
        for d in (mid-early, mid-late):
            diffs.extend([d, -d])
            weights.extend([1/n[e["up"]]]*2)
    weights = np.array(weights)/np.mean(weights)
    scale = StandardScaler(with_mean=False).fit(diffs, sample_weight=weights).scale_
    model = LogisticRegression(C=.01, fit_intercept=False, max_iter=1000)
    model.fit(np.array(diffs)/scale, np.tile([1, 0], len(diffs)//2), sample_weight=weights)
    return model.coef_[0]/scale


def counts(rows):
    return {"events": len(rows), "clips": len({e["key"] for e in rows}),
            "uploaders": len({e["up"] for e in rows})}


def timing(rows, scores):
    groups = defaultdict(list)
    for e in rows:
        early, mid, late = scores[e["id"]][0]
        groups[e["up"]].append(np.mean(np.sign(mid-np.array([early,late])))*.5+.5)
    values = [np.mean(g) for g in groups.values()]
    boot = np.random.default_rng(132).choice(values, size=(10000,len(values))).mean(axis=1)
    return dict(win_rate=float(np.mean(values)), ci95=np.quantile(boot, [.025,.975]).tolist())


def pick(margin):
    return "A" if margin > 0 else "B" if margin < 0 else "tie"


def predict(event, score):
    def local(b):
        x, y, u, v = np.array(b["boxes"]).T
        a = np.log((u-x)*(v-y))
        return a[4]-np.mean(a[[0,1,2,6,7,8]])
    a, b = event["birds"]
    early, mid, late = score[0]-score[1]
    return dict(id=event["id"], clip=event["key"], start=event["start"], end=event["end"],
                det_a=a["det"], det_b=b["det"], model=pick(mid), margin=float(mid),
                size=pick(a["size"]-b["size"]), area=pick(local(a)-local(b)),
                shifted=pick((early+late)/2))


def main():
    all_events = read(OUT/"events.json")
    failed = read(OUT/"failed.json")
    events = [e for e in all_events if e["id"] not in failed]
    first, rest = order(all_events)
    if any(e["id"] in failed for e in first+rest):
        raise RuntimeError("A two-bird event is missing. Fix decoding before evaluating.")
    train_rows, test_rows = split(events)
    work = train_rows+test_rows+first+rest
    run = Run("0132 visual ranker", ["features", "fit"])
    with run.stage("features") as stage, ProcessPoolExecutor(6) as pool:
        arrays = {}
        for i, (e, features_by_bird) in enumerate(zip(work, pool.map(extract, work)), 1):
            names = list(features_by_bird[0][0])
            arrays[e["id"]] = np.array([[[row[name] for name in names] for row in bird]
                                        for bird in features_by_bird])
            if i % 50 == 0 or i == len(work):
                stage.update(i, total=len(work))
    with run.stage("fit"):
        weights = train(train_rows, arrays)
        dump(OUT/"model.json", dict(zip(names, weights.tolist())))
        scores = {k: a @ weights for k,a in arrays.items()}
        area = {k: a[:, :, names.index("width")]+a[:, :, names.index("height")]
                for k,a in arrays.items()}
        summary = dict(training=counts(train_rows), timing_test=counts(test_rows),
                       timing=timing(test_rows,scores), area_timing=timing(test_rows,area),
                       pairs=counts(first+rest), primary=counts(first))
        dump(OUT/"timing.json",summary)
        print(summary)
        predictions = {f"C{i:03d}":predict(e,scores[e["id"]]) for i,e in enumerate(first+rest,1)}
        dump(OUT/"predictions.json",predictions)


if __name__ == "__main__":
    main()
