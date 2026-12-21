"""Blinded fresh pairs using 0132's review UI, with separate storage."""
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw

from inventory import OUT, HERE, read, dump


def build():
    pairs=read(OUT/"inventory.json")["pairs"]
    directory=OUT/"blind"
    directory.mkdir(exist_ok=True)
    rows=[]
    for i,e in enumerate(pairs):
        with np.load(OUT/"clips"/(e["id"]+".npz")) as data:
            birds=data["review"]
        tag=f"P{i+1:03}"
        half=(e["end"]-e["start"])/2
        rows.append(dict(tag=tag,half=half))
        sprite=birds.transpose(1,2,0,3).reshape(41*224,448)
        Image.fromarray(sprite).save(directory/(tag+".jpg"),quality=95)
        # Contact sheets for a first AI reading. No scores or model outputs.
        if i%8==0:
            sheet=Image.new("RGB",(890,8*246),"#101c27")
            draw=ImageDraw.Draw(sheet)
        for j,t in enumerate((10,15,18,20,22,25,30)):
            x,y=50+j*120,i%8*246
            if abs(t-20)/25<=half:
                draw.rectangle((x,y,x+119,y+4),fill="#ffc33d")
            for k in (0,1):
                sheet.paste(Image.fromarray(birds[k,t]).resize((120,120)),(x,y+5+120*k))
                draw.text((4,y+45+120*k),tag+"\n"+"AB"[k],fill="white")
        if i%8==7 or i==len(pairs)-1:
            sheet.save(OUT/f"pair-{i//8}.jpg",quality=94)
    ids=[e["id"] for e in pairs]
    version=hashlib.sha256(("0133"+"".join(ids)).encode()).hexdigest()[:16]
    dump(OUT/"key.json",dict(version=version,ids=ids))
    template=(HERE.parent/"0132-audiovisual-caller/review.html").read_text()
    config=dict(version=version,primary=len(rows),rows=rows)
    html=template.replace("0132","0133").replace("/*DATA*/null",json.dumps(config))
    (directory/"index.html").write_text(html)
    print(version,len(rows))


if __name__=="__main__":
    build()
