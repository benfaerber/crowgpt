"""Post-hoc error analysis. Uses only out-of-fold predictions."""
import numpy as np
from clips136 import corpus, masks, OUT, HERE, dump, read
from classifier import postprocess
from inspect136 import samples
from sheets import profiles


def main():
    _,ref = corpus()
    with np.load(OUT/"held_out.npz") as f:
        tags = list(f["tags"])
        active = postprocess(f["scores"]>=f["cutoffs"][:,None])
    y = np.stack([masks(ref[t]) for t in tags])
    locations = {tag:(x,y) for tag,x,y in profiles()}
    with np.load(OUT/"tracks.npz") as f:
        track = np.stack([f[t] for t in tags])
    delta = abs(track[:,:,1:3]-np.array([locations[t] for t in tags])[:,None,:])
    outside = (delta>=[55,45]).any(axis=2)
    weak = track[:,:,0]<=20
    def signals(mask):
        return dict(frames=int(mask.sum()),outside=int((outside&mask).sum()),
                    weak=int((weak&mask).sum()),either=int(((weak|outside)&mask).sum()))
    missed = y.any(1)&~(active&y).any(1)
    report = dict(positive_clips=int(y.any(1).sum()),no_overlap=int(missed.sum()),
                  missed_frames_in_these_clips=int(y[missed].sum()),
                  missed=signals(y&~active),found=signals(y&active))
    manual = read(HERE/"placement.json")
    groups = {k:dict(n=0,found_here=0,missed_all=0) for k in ("off_bill","ambiguous","near_bill")}
    for i,(tag,f) in enumerate(samples(),1):
        group = next((k for k in ("off_bill","ambiguous") if i in manual[k]),"near_bill")
        j = tags.index(tag)
        assert y[j,f]
        groups[group]["n"] += 1
        groups[group]["found_here"] += int(active[j,f])
        groups[group]["missed_all"] += int(missed[j])
    report["placement"] = groups
    dump(HERE/"diagnostic.json",report)
    print(report)


if __name__=="__main__":
    main()
