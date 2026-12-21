"""Assemble silent windows and single stills for side-view screening."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import subprocess
from PIL import Image, ImageDraw
import numpy as np
from cohort import prev, read, dump, OUT, OLD, Run


def choose():
    candidates = read(OUT/"available.json")
    seen = {e["up"] for e in candidates}
    old = read(OLD/"events.json")
    pairs = {e["up"] for e in old if len(e["birds"])==2}
    for e in old:
        if e["up"] in seen|pairs or e["start"]<1.4:
            continue
        box = e["birds"][0]["boxes"][4]
        x,y,u,v = box
        side = min((u-x)*e["width"],(v-y)*e["height"])
        if side>=50:
            candidates.append(dict(**e,box=box,size=side,crowd=0,fresh=False,reused=True))
    best = {}
    for e in candidates:
        def value(item):
            return item["size"]*(1-.3*item["crowd"])
        if e["up"] not in best or value(e)>value(best[e["up"]]):
            best[e["up"]]=e
    rows = sorted(best.values(),key=lambda e:hashlib.sha256(("order"+e["id"]).encode()).hexdigest())
    rng = np.random.default_rng(135)
    for i,e in enumerate(rows,1):
        e.update(tag=f"S{i:03}", target=int(rng.integers(15,36)), flank=int(rng.choice([-11,11])))
    return rows


def decode(e):
    clip = prev.videos[e["key"]]
    mid = (e["start"]+e["end"])/2
    start = mid-(e["target"]+.5)/25
    if start<0 or start+51/25>clip.duration_s:
        return False
    w,h = e["width"],e["height"]
    cmd = ["ffmpeg","-v","error","-threads","1","-ss",str(start),"-i",clip.video,"-an",
           "-filter_threads","1","-vf",f"fps=25,scale={w}:{h}","-frames:v","51",
           "-pix_fmt","gray","-f","rawvideo","-"]
    res = subprocess.run(cmd,capture_output=True,timeout=90)
    if res.returncode or len(res.stdout)!=51*w*h:
        return False
    frames = np.frombuffer(res.stdout,np.uint8).reshape(51,h,w)
    pixels = prev.crop_track(frames,e["box"])
    np.save(OUT/"silent"/(e["tag"]+".npy"),pixels)
    return True


def screen(rows):
    for k in range(0,len(rows),64):
        im = Image.new("L",(8*128,8*128))
        draw = ImageDraw.Draw(im)
        for j,e in enumerate(rows[k:k+64]):
            pixels = np.load(OUT/"silent"/(e["tag"]+".npy"))
            frame = pixels[e["target"]+e["flank"]]
            x,y = j%8*128,j//8*128
            im.paste(Image.fromarray(frame).resize((126,126)),(x,y))
            draw.text((x+2,y+1),e["tag"][1:],fill=255,stroke_width=1,stroke_fill=0)
        im.save(OUT/f"screen{k//64}.jpg",quality=95)


if __name__=="__main__":
    (OUT/"silent").mkdir(exist_ok=True)
    rows = choose()
    todo = []
    with Run("0135 silent crops",["decode"]).stage("decode") as stage, ProcessPoolExecutor(6,initializer=prev.setup) as pool:
        for i,(e,ok) in enumerate(zip(rows,pool.map(decode,rows)),1):
            if ok:
                todo.append(e)
            if i%10==0 or i==len(rows):
                stage.update(i,total=len(rows))
    print(len(rows),len(todo),sum(not e.get("reused") for e in todo))
    dump(OUT/"key.json",todo)
    screen(todo)
