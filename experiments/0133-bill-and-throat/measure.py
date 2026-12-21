"""Find a profile with a dark head, a tapering bill and optionally a light gape."""
import math
from concurrent.futures import ProcessPoolExecutor
import argparse
from numba import njit
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

from inventory import OUT, read, Run
from detector import descriptor, train
from refine import refine


@njit(cache=True)
def scan(image):
    # Local coordinates in bill lengths with +x pointing toward the tip.
    # Keep the strongest hypothesis per cell for temporal association.
    cells = np.zeros((14,14,7))
    for cy in range(24,176,4):
        for cx in range(24,204,4):
            if image[cy,cx]>150:
                continue
            for side in (-1,1):
                if (cx-112)*side < -25:
                    continue
                for a in range(-3,5):
                    angle = a*.24
                    dx,dy = math.cos(angle)*side,math.sin(angle)
                    for length in (14,19,25,33,43):
                        x,y = length*dx,length*dy
                        if cx-1.2*length<0 or cx+1.2*length>223:
                            continue
                        if cy-abs(y)*1.1-abs(x)*.9<1:
                            continue
                        if cy+abs(y)*1.1+abs(x)*.9>222:
                            continue
                        head = (image[cy,cx]+image[round(cy-y*.45),round(cx-x*.45)]
                                +image[round(cy-y*.5-x*.26),round(cx-x*.5+y*.26)]
                                +image[round(cy-y*.5+x*.26),round(cx-x*.5-y*.26)])*.25
                        if head>130:
                            continue
                        ahead = image[round(cy+y*1.18),round(cx+x*1.18)]
                        if ahead < head+14:
                            continue
                        # Seek two dark prongs at two distances from the hinge.
                        # A closed bill collapses both onto the central ray.
                        for half in (0.,.19,.31,.45,.60):
                            top,bot,above,below,gap = 0.,0.,0.,0.,0.
                            for d in (.45,.63,.80):
                                xx,yy = cx+x*d,cy+y*d
                                w=half*d
                                top+=image[round(yy-x*w),round(xx+y*w)]
                                bot+=image[round(yy+x*w),round(xx-y*w)]
                                above+=image[round(yy-x*(w+.24)),round(xx+y*(w+.24))]
                                below+=image[round(yy+x*(w+.24)),round(xx-y*(w+.24))]
                                gap+=image[round(yy),round(xx)]
                            dark=max(top,bot)/3
                            outside=min(above,below)/3
                            contrast=min(outside-dark,ahead-head)
                            if contrast<12 or dark>head+68:
                                continue
                            opening=gap/3-dark
                            if half>0 and opening<max(10,.20*contrast):
                                continue
                            quality=(min(130.,contrast)+.3*min(100.,opening)
                                     +.20*min(120.,(above+below-top-bot)/6))
                            # A profile usually looks out of the box above its center.
                            quality*=1+.002*min(70,(cx-112)*side)+.001*(112-cy)
                            row=cells[cy//16,cx//16]
                            if quality>row[0]:
                                row[0]=quality
                                row[1]=cx
                                row[2]=cy
                                row[3]=x
                                row[4]=y
                                row[5]=half
                                row[6]=opening
    return cells.reshape(-1,7)


def path(frames, model):
    """Best chain of candidate hinges, with soft motion and orientation costs."""
    candidates=[]
    for image in frames:
        found=scan(image)
        candidates.append(found[np.argsort(-found[:,0])[:24]])
    features=np.vstack([descriptor(im,proposals) for im,proposals in zip(frames,candidates)])
    prob=model.predict_proba(features)[:,1].reshape(len(frames),-1)
    for points,weight in zip(candidates,prob):
        points[:,0]*=(.05+weight)**1.4
    candidates=np.array(candidates)
    # Missing detections may interrupt a chain.
    scores=candidates[0,:,0].copy()
    links=[]
    for prev,cur in zip(candidates,candidates[1:]):
        distance=np.linalg.norm(prev[:,None,1:3]-cur[None,:,1:3],axis=2)
        rotation=np.linalg.norm(prev[:,None,3:5]-cur[None,:,3:5],axis=2)
        values=scores[:,None]-np.minimum(150,2.2*distance+1.6*rotation)
        links.append(values.argmax(axis=0))
        scores=values.max(axis=0)+cur[:,0]
    idx=[scores.argmax()]
    for link in links[::-1]:
        idx.append(link[idx[-1]])
    return candidates[np.arange(len(frames)),idx[::-1]]


def patch(image, point, u, v):
    _,cx,cy,x,y,_,_=point
    # y-axis points toward the throat for either facing direction.
    sign=np.sign(x)
    return map_coordinates(image,[cy+u*y+sign*v*x,cx+u*x-sign*v*y],order=1,mode="nearest")


def measure(images, model):
    smooth=gaussian_filter(images.astype(np.float32),sigma=(0,1,1))
    points=path(smooth,model)
    throat=np.zeros(len(points))
    # Compare an under-bill patch with a crown patch after translation and
    # rotation into head coordinates. Suppress jumps between unrelated shapes.
    v,u=np.mgrid[.28:1.05:13j,-.76:.22:15j]
    for i in range(1,len(points)-1):
        left,right=points[i-1],points[i+1]
        if min(left[0],right[0])<30 or np.linalg.norm(left[1:5]-right[1:5])>25:
            continue
        def change(y):
            a=patch(smooth[i-1],left,u,y)
            b=patch(smooth[i+1],right,u,y)
            return np.mean(np.abs(a-b))
        throat[i]=max(0,change(v)-change(-v))
    gape = np.stack([refine(im,p) for im,p in zip(smooth,points)])
    return np.column_stack([points,throat,gape])


def process(event):
    out=OUT/"measure"/(event["id"]+".npz")
    with np.load(OUT/"clips"/(event["id"]+".npz")) as f:
        series=np.stack([measure(p, model) for p in f["pixels"]])
        np.savez(out,series=series,db=f["db"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("group",choices=["dev","pairs","solo"])
    group=parser.parse_args().group
    (OUT/"measure").mkdir(exist_ok=True)
    events=read(OUT/"inventory.json")[group]
    model=train(scan)
    refine(np.zeros((224,224),np.float32),np.zeros(7))
    with Run("0133 profiles "+group,["track"]).stage("track") as stage, ProcessPoolExecutor(8) as pool:
        for i,_ in enumerate(pool.map(process,events),1):
            stage.update(i,total=len(events))
