"""Select previously unused recordings and hide timing before visual annotation."""
import hashlib
import sys
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"0133-bill-and-throat"))
from inventory import prev, DATA_DIR, AUDIO, OLD, OUT as LAST, read, dump, Run
from inventory import ClipIndex, Tracker, BirdsInView, WHICH_ANIMAL

OUT = DATA_DIR / "experiments" / HERE.name


def sources():
    prev.setup(True)
    used = read(OLD/"events.json")+sum(read(LAST/"inventory.json").values(),[])
    blocked = {e["key"] for e in used}
    old_users = {e["up"] for e in used}
    times = {}
    for key,row in read(DATA_DIR/"experiments/0130-takeoff-within-clip/caws.json").items():
        if key not in blocked:
            times[key] = [(c["onset"],c["offset"],c["p_several"]) for c in row["caws"]
                          if not c["touches_edge"]]
    for row in read(AUDIO/"audio_records.json"):
        key = prev.clips[row["key"]].key
        if key in blocked:
            continue
        result = times.setdefault(key,[])
        for c in row["caws"]:
            a,b = c["onset"],c["offset"]
            w = next((w for w in row["windows"] if w["start_s"]+.06<=a and b<=w["end_s"]-.06),None)
            if w and not any(abs(a-x)<.1 for x,_,_ in result):
                result.append((a,b,w["p_several"]))
    return [(k,t,prev.videos[k].uploader not in old_users) for k,t in times.items() if t]


def candidates(item):
    key,times,fresh = item
    s = ClipIndex.of(key)
    if s is None or not s.readable or not s.crop_det.size:
        return []
    tracks = Tracker(.6,3).tracks(s)
    counts = BirdsInView(s,tracks).per_frame
    tax = dict(zip(s.crop_det,prev.bank.answer(WHICH_ANIMAL,s.crop_taxonomic)[:,0]))
    rows = []
    for a,b,crowd in times:
        mid = (a+b)/2
        f = int(mid*5)
        if not (.1<=b-a<=.6 and 1.4<mid<s.frames/5-1.4 and counts[f]==1):
            continue
        for t in tracks:
            if f not in t.frames:
                continue
            i = t.frames.index(f)
            if t.frames[max(i-1,0):i+2]!=[f-1,f,f+1]:
                continue
            p = [tax[d] for d in t.detections if d in tax]
            if not p or np.mean(p)<.5:
                continue
            box = t.boxes[i]
            x,y,u,v = box
            size = min((u-x)*s.meta['width'],(v-y)*s.meta['height'])
            if size<50:
                continue
            token = hashlib.sha256(f"135/{key}/{a}".encode()).hexdigest()
            rows.append(dict(id=token[:12],key=key,up=prev.videos[key].uploader,
                             start=a,end=b,box=box.tolist(),size=float(size),fresh=fresh,
                             width=s.meta["width"],height=s.meta["height"],crowd=crowd))
    return rows


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    todo=sources()
    print("candidate clips",len(todo),flush=True)
    fresh=[]
    with Run("0135 inventory",["index"]).stage("index") as stage, ProcessPoolExecutor(7,initializer=prev.setup) as pool:
        for i,items in enumerate(pool.map(candidates,todo),1):
            fresh.extend(items)
            if i%50==0 or i==len(todo):
                stage.update(i,total=len(todo))
    dump(OUT/"available.json",fresh)
    for min_size in (50,80,120,180):
        d=[e for e in fresh if e["size"]>=min_size]
        print(min_size,len(d),len({e["key"] for e in d}),len({e["up"] for e in d}),len({e["up"] for e in d if e["fresh"]}))
