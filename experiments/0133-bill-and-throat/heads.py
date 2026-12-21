"""Reference grid for labeling approximate head centers in 0132 development."""
import numpy as np
from PIL import Image,ImageDraw
from inventory import read,OUT


def grid():
    grid=Image.new("RGB",(1000,1500))
    draw=ImageDraw.Draw(grid)
    for i,e in enumerate(read(OUT/"inventory.json")["dev"]):
        with np.load(OUT/"clips"/(e["id"]+".npz")) as raw:
            for k,image in enumerate(raw["pixels"][:,20]):
                x=(i%5*2+k)*100
                y=i//5*100
                grid.paste(Image.fromarray(image).resize((100,100)),(x,y))
                draw.text((x+1,y+1),str(i+1)+"AB"[k],fill="#ffc95e",stroke_width=1,stroke_fill="#111")
                for t in range(0,100,10):
                    draw.point((x+t,y+99),fill="yellow")
                    draw.point((x+99,y+t),fill="yellow")
    grid.save(OUT/"heads.jpg",quality=96)


if __name__=="__main__":
    grid()
