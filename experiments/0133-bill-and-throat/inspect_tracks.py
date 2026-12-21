"""Visual diagnostics, kept outside the blind deck."""
from PIL import Image, ImageDraw
import numpy as np
from inventory import OUT, read
from signals import signals


def draw(image,p):
    q,cx,cy,x,y,w,g,t=p[:8]
    if q<=20:
        return
    d=ImageDraw.Draw(image)
    def bill(cx,cy,x,y,w,color):
        for sign in (-1,1):
            d.line((cx,cy,cx+.88*(x-sign*y*w),cy+.88*(y+sign*x*w)),fill=color,width=1)
    bill(cx,cy,x,y,w,"#ffad22" if w else "#26ffe5")
    strength,a,b,u,v,spread,_=p[8:]
    if (strength>12 and np.hypot(cx-a,cy-b)<12 and
            x*u+y*v>.84*np.hypot(x,y)*np.hypot(u,v)):
        bill(a,b,u,v,spread,"#ffff55")
    u,v=-.25,.65*np.sign(x)
    a,b=cx+u*x-v*y,cy+u*y+v*x
    d.ellipse((a-3,b-3,a+3,b+3),outline="#ff5088",width=2)


def grid(group, numbers):
    events=read(OUT/"inventory.json")[group]
    canvas=Image.new("RGB",(6*224,224*((len(numbers)*len(events[0]["birds"])+5)//6)))
    j=0
    for n in numbers:
        e=events[n-1]
        pixels=np.load(OUT/"clips"/(e["id"]+".npz"))["pixels"]
        tracks=np.load(OUT/"measure"/(e["id"]+".npz"))["series"]
        for i,(bird,track) in enumerate(zip(pixels,tracks)):
            im=Image.fromarray(bird[20]).convert("RGB")
            draw(im,track[20])
            ImageDraw.Draw(im).text((3,3),str(n)+"AB"[i],fill="#ffbd38",stroke_width=1,stroke_fill="black")
            canvas.paste(im,(j%6*224,j//6*224))
            j+=1
    canvas.save(OUT/(group+"-audit.jpg"),quality=93)


def audit_solo():
    tiles=[]
    for n,e in enumerate(read(OUT/"inventory.json")["solo"],1):
        with np.load(OUT/"measure"/(e["id"]+".npz")) as raw:
            track=raw["series"][0]
        gape=signals(track)["gape"]
        t=17+gape[17:24].argmax()
        if gape[t]<=0:
            continue
        with np.load(OUT/"clips"/(e["id"]+".npz")) as raw:
            im=Image.fromarray(raw["pixels"][0,t]).convert("RGB")
        draw(im,track[t])
        ImageDraw.Draw(im).text((3,3),str(n),fill="white",stroke_width=1,stroke_fill="black")
        tiles.append(im)
    print("Positive central gape estimates",len(tiles))
    canvas=Image.new("RGB",(6*224,224*((len(tiles)+5)//6)))
    for j,im in enumerate(tiles):
        canvas.paste(im,(j%6*224,j//6*224))
    canvas.save(OUT/"solo-audit.jpg",quality=95)


if __name__=="__main__":
    audit_solo()
    grid("dev", [1,3,5,9,14,16,19,20,21,25,28,30,33,35,41,51,53,56,60,62,70])
