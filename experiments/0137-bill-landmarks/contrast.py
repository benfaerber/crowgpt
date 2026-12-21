"""Second display of the same frames for locating eyes in dark plumage."""
import numpy as np
from PIL import Image,ImageDraw
from sample import OUT

if __name__=="__main__":
    for first in range(1,102,20):
        im=Image.new("L",(1000,640))
        for i in range(first,min(102,first+20)):
            a=np.asarray(Image.open(OUT/f"{i:03}.png")).astype(float)
            b=np.clip((a-np.percentile(a,5))*3.5+40,0,255)
            im.paste(Image.fromarray(b.astype("uint8")),((i-first)%5*200,(i-first)//5*160))
        im.save(OUT/f"dark{first}.png")
