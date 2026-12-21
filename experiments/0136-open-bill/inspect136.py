"""Display one marked frame per positive clip without classifier outputs."""
from PIL import Image, ImageDraw
import numpy as np
from clips136 import OUT, frames, corpus, dump


def samples():
    rows,ref = corpus()
    items = []
    for e in rows:
        t = e["tag"]
        if ref[t]:
            a,b = max(ref[t],key=lambda z:z[1]-z[0])
            items.append((t,(a+b)//2))
    np.random.default_rng(136).shuffle(items)
    return items


if __name__=="__main__":
    items = samples()
    sheet = Image.new("RGB",(7*182,7*182),"#112331")
    with np.load(OUT/"tracks.npz") as bank:
        for i,(t,f) in enumerate(items):
            im = Image.fromarray(frames(t)[f]).convert("RGB")
            draw = ImageDraw.Draw(im)
            _,x,y,dx,dy = bank[t][f,:5]
            draw.ellipse((x-6,y-6,x+6,y+6),outline="#ff4b76",width=2)
            draw.line((x-dx*.5,y-dy*.5,x,y),fill="#ff4b76",width=2)
            draw.text((6,4),str(i+1),fill="white",stroke_width=2,stroke_fill="black")
            sheet.paste(im.resize((180,180)),(182*(i%7),182*(i//7)))
    sheet.save(OUT/"placement.jpg",quality=96)
