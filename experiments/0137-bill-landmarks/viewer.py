"""Build an offline, read-only player with held-out landmark predictions."""
import json
import numpy as np
from PIL import Image
from points import OUT, HERE, OLD, dataset, frames, corpus
from evaluate137 import geometry,postprocess
from sample import masks


def main():
    dest = OUT/"viewer"
    dest.mkdir(exist_ok=True)
    items,x,truth,fold,split = dataset()
    source,ref = corpus()
    base,detail = {},{}
    for f in range(1,6):
        for dest_data,prefix in [(base,"pred"),(detail,"detail")]:
            with np.load(OUT/f"{prefix}{f}.npz") as raw:
                dest_data.update({t:raw[t] for t in raw})
    data = []
    for row in source:
        tag = row["tag"]
        if tag not in split:
            continue
        img = frames(tag).reshape(51*224,224)
        Image.fromarray(img).save(dest/f"{tag}.jpg",quality=94)
        def pack(d):
            xy = d[tag][:,:,:2]
            gap,angle = geometry(xy)
            return dict(xy=xy.astype(float).round(1).tolist(),gap=gap.astype(float).round(2).tolist(),
                        open=postprocess(gap>=5).astype(int).tolist())
        half = 12.5*(row["end"]-row["start"])
        marks = {j:[[round(float(x),1),round(float(y),1)] if np.isfinite(x) else None
                    for x,y in pts] for (t,j),pts in zip(items,truth) if tag==t}
        data.append(dict(tag=tag,base=pack(base),zoom=pack(detail),reference=masks(ref[tag]).astype(int).tolist(),
                         labels=marks,audio=[row["target"]-half,row["target"]+half]))
    html=(HERE/"viewer.html").read_text().replace("/*RECORDS*/[]",json.dumps(data,allow_nan=False,separators=(",",":")))
    (dest/"index.html").write_text(html)
    print(len(data),dest)


if __name__=="__main__":
    main()
