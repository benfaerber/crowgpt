"""Secondary timing and error checks. No threshold searches."""
import numpy as np
from points import dataset, corpus, OLD, HERE, OUT
from sample import dump
from evaluate137 import geometry, events, postprocess
from timing135 import timing


def main():
    items,x,true,fold,split = dataset()
    lookup = {e["tag"]:e for e in corpus()[0]}
    with np.load(OLD.parent/"0136-open-bill"/"held_out.npz") as old:
        rows = [lookup[t] for t in old["tags"]]
        outputs = {"0136": postprocess(old["scores"]>=old["cutoffs"][:,None])}
    for key,prefix in [("first","pred"),("refined","detail")]:
        bank = {}
        for f in range(1,6):
            with np.load(OUT/f"{prefix}{f}.npz") as raw:
                bank.update({k:raw[k] for k in raw})
        xy = np.stack([bank[e["tag"]][:,:,:2] for e in rows])
        gap,angle = geometry(xy)
        outputs[key] = postprocess(gap>=5)
    report = {key:timing(rows,[events(v) for v in values]) for key,values in outputs.items()}
    # Paired cluster bootstrap, conditioning on the fitted predictions.
    with np.load(OUT/"scored.npz") as base, np.load(OUT/"close.npz") as close:
        a = geometry(base["estimated"])
        b = geometry(close["estimated"])
    keys = np.array([tag for tag,t in items])
    rng = np.random.default_rng(137)
    for i,name in enumerate(("gap","angle")):
        target = geometry(true)[i]
        left,right = abs(a[i]-target),abs(b[i]-target)
        groups = [np.where((keys==t)&np.isfinite(left+right))[0] for t in split]
        groups = [g for g in groups if len(g)]
        reduction = np.array([(left[g]-right[g]).mean() for g in groups])
        draws = rng.choice(reduction,size=(10000,len(groups)),replace=True).mean(1)
        report[name] = dict(clips=len(groups),mean_error_reduction=float(reduction.mean()),
                            interval=np.quantile(draws,[.025,.975]).tolist())
    dump(HERE/"checks.json",report)
    print(report)


if __name__=="__main__":
    main()
