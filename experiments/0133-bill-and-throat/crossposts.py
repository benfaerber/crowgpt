"""Post-hoc sensitivity to nearly identical footage under different uploaders."""
import numpy as np
from inventory import OUT, read


def groups(events):
    crops,indices=[],[]
    for i,e in enumerate(events):
        with np.load(OUT/"clips"/(e["id"]+".npz")) as raw:
            for frames in raw["pixels"]:
                # Five 32 px thumbnails, spanning 640 ms around the sound.
                small=frames[12:29:4].reshape(5,32,7,32,7).mean((2,4)).ravel()
                centered=small-small.mean()
                crops.append(centered/max(1e-9,np.linalg.norm(centered)))
                indices.append(i)
    similarity=np.array(crops)@np.array(crops).T
    components=list(range(len(events)))
    for a,b in zip(*np.where(np.triu(similarity,1)>.95)):
        x,y=components[indices[a]],components[indices[b]]
        components=[min(x,y) if c in (x,y) else c for c in components]
    return [[i for i,v in enumerate(components) if v==c] for c in sorted(set(components))]


def sensitivity(data):
    from evaluate import timing
    result={}
    for name,events in data.items():
        clusters=groups(events)
        result[name]=dict(n_unique=len(clusters),repeated_groups=[len(g) for g in clusters if len(g)>1])
        if name=="solo":
            result[name]["timing"]=timing([events[g[0]] for g in clusters])
    return result


if __name__=="__main__":
    print(sensitivity(read(OUT/"inventory.json")))
