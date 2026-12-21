"""Inventory new uploader groups and recover the 0132 development set."""
import hashlib
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent / "0132-audiovisual-caller"))
import prepare as prev
from prepare import DATA_DIR, OUT as OLD, read, dump, AUDIO, Run
from prompts import WHICH_ANIMAL
from tracks import ClipIndex, Tracker, BirdsInView

OUT = DATA_DIR / "experiments" / HERE.name


def sources():
    prev.setup(True)
    seen = {r["up"] for r in read(OLD/"events.json")}
    times = {}
    for key, row in read(DATA_DIR/"experiments/0130-takeoff-within-clip/caws.json").items():
        if prev.videos[key].uploader not in seen:
            times[key] = [(c["onset"], c["offset"], c["p_several"]) for c in row["caws"]
                          if not c["touches_edge"]]
    for row in read(AUDIO/"audio_records.json"):
        clip = prev.clips[row["key"]]
        if clip.uploader in seen:
            continue
        result = times.setdefault(clip.key, [])
        for c in row["caws"]:
            a,b = c["onset"],c["offset"]
            w = next((w for w in row["windows"] if w["start_s"]+.06<=a and b<=w["end_s"]-.06),None)
            if w and not any(abs(x-a)<.1 for x,_,_ in result):
                result.append((a,b,w["p_several"]))
    return [(k,t) for k,t in times.items() if t]


def candidates(item):
    key,times = item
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
        if not (.1<=b-a<=.6 and .85<mid<s.frames/5-.85 and counts[f] in (1,2)):
            continue
        birds = []
        for t in tracks:
            if f not in t.frames:
                continue
            i = t.frames.index(f)
            if t.frames[max(i-2,0):i+3] != list(range(f-2,f+3)):
                continue
            p = [tax[d] for d in t.detections if d in tax]
            if not p or np.mean(p)<.5:
                continue
            box = t.boxes[i]
            x,y,u,v = box
            pixels = min((u-x)*s.meta['width'],(v-y)*s.meta['height'])
            if pixels<38:
                continue
            birds.append(dict(det=int(t.detections[i]), box=box.tolist(), size=float(pixels)))
        if len(birds)!=counts[f]:
            continue
        token = hashlib.sha256(f"133/{key}/{a}".encode()).hexdigest()
        if int(token[-1],16)%2:
            birds.reverse()
        rows.append(dict(id=token[:12],key=key,up=prev.videos[key].uploader,start=a,end=b,
                         width=s.meta["width"],height=s.meta["height"],birds=birds,crowd=crowd))
    return rows


def select(rows, n):
    best={}
    for e in rows:
        if len(e["birds"])!=n:
            continue
        def quality(r):
            return min(b["size"] for b in r["birds"])*(1-.3*r["crowd"])
        if e["up"] not in best or quality(e)>quality(best[e["up"]]):
            best[e["up"]]=e
    return sorted(best.values(),key=lambda e:e["id"])


def development():
    events={e["id"]:e for e in read(OLD/"events.json")}
    deck=read(OLD/"key.json")
    rows=[]
    for event_id in deck["ids"][:deck["primary"]]:
        e=events[event_id]
        for b in e["birds"]:
            b["box"]=b["boxes"][4]
        rows.append(e)
    return rows


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    run=Run("0133 inventory",["index"])
    with run.stage("index") as stage:
        todo=sources()
        fresh=[]
        with ProcessPoolExecutor(8,initializer=prev.setup) as pool:
            for i,items in enumerate(pool.map(candidates,todo),1):
                fresh.extend(items)
                if i%50==0 or i==len(todo):
                    stage.update(i,total=len(todo))
        dump(OUT/"fresh.json",fresh)
        print(Counter(len(e["birds"]) for e in fresh))
        pairs=select(fresh,2)
        solo=select([e for e in fresh if e["up"] not in {p["up"] for p in pairs}],1)
        print("fresh solo/pairs",len(solo),len(pairs))
        for group in [solo,pairs]:
            print(Counter(int(min(b["size"] for b in e["birds"])//40) for e in group))
        dump(OUT/"inventory.json",dict(dev=development(),pairs=pairs,solo=solo))
