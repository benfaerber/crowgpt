"""Frozen crops, source splits, and the silent 0135 frame labels."""
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"0135-silent-bill"))
from cohort import OUT as OLD, read, dump, Run
from timing135 import labels, masks, intervals, matches, metrics
OUT = OLD.parent/HERE.name


def corpus():
    ref = labels()
    rows = [e for e in read(OLD/"key.json") if e["tag"] in ref]
    if len(rows)!=75 or any(len({r[k] for r in rows})!=len(rows) for k in ("key","up","tag")):
        raise ValueError("Repeated recording or uploader, or changed review")
    # The frozen 0133 profile detector used 0132 two-bird groups.
    earlier = read(OLD.parent/"0133-bill-and-throat"/"inventory.json")["dev"]
    if {e["key"] for e in earlier} & {e["key"] for e in rows}:
        raise ValueError("Head training overlap")
    return rows, ref


def frames(tag):
    return np.load(OLD/"silent"/(tag+".npy"), allow_pickle=False)


if __name__=="__main__":
    rows,ref=corpus()
    for group in (True,False):
        tags=[e["tag"] for e in rows if bool(e.get("reused"))==group and ref[e["tag"]] is not None]
        print(group,len(tags),sum(bool(ref[t]) for t in tags),sum(len(ref[t]) for t in tags),
              sum(int(masks(ref[t]).sum()) for t in tags))
