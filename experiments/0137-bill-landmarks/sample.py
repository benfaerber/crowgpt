"""Select silent annotation frames. The native crop is only for label placement."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import subprocess
import json

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"0136-open-bill"))
from clips136 import OLD, Run, corpus, masks, dump, read, frames
from cohort import prev
from sheets import profiles

OUT = OLD.parent/HERE.name
POINTS = {tag:(x,y) for tag,x,y in profiles()}


def choose(ref):
    items=[]
    for tag,spans in ref.items():
        if spans is None:
            continue
        # Longest marked interval and longest unmarked interval.
        # For all-negative clips take the midpoint only.
        if spans:
            a,b = max(spans,key=lambda z:z[1]-z[0])
            items.append([tag,(a+b)//2])
        mask = ~masks(spans)
        edge = np.diff(np.r_[0,mask.astype(int),0])
        a,b = max(zip(np.where(edge==1)[0],np.where(edge==-1)[0]),key=lambda z:z[1]-z[0])
        items.append([tag,int((a+b-1)//2)])
    np.random.default_rng(137).shuffle(items)
    return items


def box(e):
    x,y,length = prev.rectangle(e["box"],e["width"],e["height"])
    u,v = POINTS[e["tag"]]
    cx,cy = x+u*length/224,y+v*length/224
    w = round(length*145/224)
    h = round(w*.8)
    return (round(cx-w/2),round(cy-h/2),w,h)


def decode(e):
    clip = prev.videos[e["key"]]
    start = (e["start"]+e["end"])/2-(e["target"]+.5)/25
    w,h = e["width"],e["height"]
    cmd = ["ffmpeg","-v","error","-threads","1","-ss",str(start),"-i",clip.video,"-an",
           "-filter_threads","1","-vf",f"fps=25,scale={w}:{h}","-frames:v","51",
           "-pix_fmt","gray","-f","rawvideo","-"]
    raw = subprocess.check_output(cmd)
    stack = np.frombuffer(raw,np.uint8).reshape(51,h,w)
    x,y,a,b = box(e)
    for i,(tag,t) in enumerate(items,1):
        if tag!=e["tag"]:
            continue
        if not np.array_equal(prev.crop_track(stack[t:t+1],e["box"])[0],frames(tag)[t]):
            raise ValueError("Frame alignment failed: "+tag)
        im = Image.fromarray(stack[t]).crop((x,y,x+a,y+b)).resize((200,160))
        im.point([int(255*(v/255)**.68) for v in range(256)]).save(OUT/f"{i:03}.png")


def sheet(start):
    page = Image.new("RGB",(5*214,4*180),"#092030")
    d = ImageDraw.Draw(page)
    for i in range(start,min(start+20,len(items)+1)):
        x,y = (i-start)%5*214+7,(i-start)//5*180+12
        page.paste(Image.open(OUT/f"{i:03}.png"),(x,y))
        d.text((x,y-12),str(i),fill="white")
        for u in range(0,101,10):
            for v in range(0,81,10):
                px,py=x+2*u,y+2*v
                d.point((px,py),fill="#27a8bf")
                if v==0 or v==80:
                    d.line((px,py,px,py+(3 if not v else -3)),fill="#ffac61" if u==50 else "#27a8bf")
                if u==0 or u==100:
                    d.line((px,py,px+(3 if not u else -3),py),fill="#ffac61" if v==40 else "#27a8bf")
    page.save(OUT/f"review{start}.png")


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    rows,ref = corpus()
    items = choose(ref)
    todo = [e for e in rows if ref[e["tag"]] is not None]
    dump(OUT/"index.json",items)
    with Run("0137 landmarks",["decode"]).stage("decode") as stage, ProcessPoolExecutor(5,initializer=prev.setup) as pool:
        for j,_ in enumerate(pool.map(decode,todo),1):
            if j%10==0 or j==len(todo):
                stage.update(j,total=len(todo))
    for start in range(1,len(items)+1,20):
        sheet(start)
