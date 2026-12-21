"""Muted 51-frame review strips. No audio or predictions on these sheets."""
import numpy as np
from PIL import Image,ImageDraw
from cohort import OUT,HERE

def profiles():
    return [(f"S{i:03}",round(x*224/126),round(y*224/126))
            for i,x,y in np.loadtxt(HERE/"profiles.txt",dtype=int)]

def render(items, page):
    sheet = Image.new("L",(47+17*64,164*len(items)+16))
    draw = ImageDraw.Draw(sheet)
    for j in range(17):
        draw.text((70+j*64,1),str(j),fill=255)
    for i,(tag,x,y) in enumerate(items):
        frames=np.load(OUT/"silent"/(tag+".npy"))
        for t,pixels in enumerate(frames):
            top = 16+i*164+(t//17)*53
            if t%17==0:
                draw.text((2,top+10),tag+"\n+"+str(t),fill=255)
            tile=Image.fromarray(pixels).crop((x-55,y-45,x+55,y+45)).resize((63,52))
            sheet.paste(tile,(47+(t%17)*64,top))
    sheet.save(OUT/f"grid{page}.jpg",quality=96)

if __name__=="__main__":
    items=profiles()
    for i in range(0,len(items),7):
        render(items[i:i+7],i//7)
    print(len(items))
