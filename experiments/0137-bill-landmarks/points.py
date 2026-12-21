"""Convert the annotation grid back to the 224-square bird crop."""
import numpy as np
from sample import OUT, HERE, read, corpus, choose, box, prev, OLD, frames

NAMES = ("eye","upper_tip","lower_tip","corner")


def parse(token):
    if token=="-":
        return [np.nan,np.nan]
    u,v = map(float,token.split(","))
    if not (0<=u<=100 and 0<=v<=80):
        raise ValueError("Point outside annotation grid")
    return [u,v]


def annotations(rows,items):
    lines = (HERE/"points.txt").read_text().splitlines()
    pts = []
    for i,((tag,t),line) in enumerate(zip(items,lines,strict=True),1):
        idx,eye,upper,lower,corner = line.split()
        if int(idx)!=i:
            raise ValueError("Changed annotation order")
        values = np.array([parse(v) for v in (eye,upper,upper if lower=="=" else lower,corner)])
        e = rows[tag]
        x,y,L = prev.rectangle(e["box"],e["width"],e["height"])
        u,v,w,h = box(e)
        native = (values*2+.5)*[w/200,h/160]+[u-x,v-y]
        pts.append(native*(224/L)-.5)
    return np.stack(pts).astype(np.float32)


def dataset():
    rows,ref = corpus()
    rows = {e["tag"]:e for e in rows}
    items = read(OUT/"index.json")
    if items!=choose(ref):
        raise ValueError("Mismatched sample")
    with np.load(OLD.parent/"0136-open-bill"/"held_out.npz") as old:
        split = dict(zip(old["tags"].tolist(), old["fold"].tolist()))
    if set(split)!={tag for tag,t in items}:
        raise ValueError("Unexpected recording groups")
    points = annotations(rows,items)
    # The native review rectangle can extend past the fixed model crop.
    points[((points<0)|(points>=224)).any(axis=-1)] = np.nan
    x = np.stack([frames(tag)[t] for tag,t in items])
    fold = np.array([split[tag] for tag,t in items])
    return items,x,points,fold,split
