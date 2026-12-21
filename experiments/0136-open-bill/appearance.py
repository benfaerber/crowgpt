"""Measure bill-like contours and their persistence without timestamps or audio."""
import math
from concurrent.futures import ProcessPoolExecutor
import pickle
import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter1d, maximum_filter1d
from numba import njit

from clips136 import OUT, frames, Run
from detector import descriptor
from measure import scan
from signals import signals


@njit(cache=True)
def wedge(image, point):
    # Search around the tracked hinge for a light wedge between darker
    # rays. Keep continuous contrast even when the old hard checks fail.
    _,cx,cy,x,y = point[:5]
    best = np.zeros(5)
    mag = math.hypot(x,y)
    if mag<1:
        return best
    angle = math.atan2(y,x)
    for h in (-6,-3,0,3,6):
        for k in (-6,-3,0,3,6):
            px,py = cx+h,cy+k
            for rotation in (-.36,-.18,0.,.18,.36):
                dx,dy = math.cos(angle+rotation),math.sin(angle+rotation)
                for scale in (.75,1.,1.3):
                    size = mag*scale
                    for spread in (.12,.20,.30,.42,.57):
                        contrast,outer,worst = 0.,0.,255.
                        for r in (.47,.63,.81):
                            u = px+dx*r*size
                            v = py+dy*r*size
                            gap = r*size*spread
                            margin = gap+.2*size
                            if min(u,v,223-u,223-v)<margin:
                                contrast = -1e4
                                break
                            center = image[round(v),round(u)]
                            high = image[round(v-dx*gap),round(u+dy*gap)]
                            low = image[round(v+dx*gap),round(u-dy*gap)]
                            left = image[round(v-dx*margin),round(u+dy*margin)]
                            right = image[round(v+dx*margin),round(u-dy*margin)]
                            val = center-max(high,low)
                            worst = min(worst,val)
                            contrast += val/3
                            outer += min(left-high,right-low)/3
                        score = .5*contrast+.3*worst+.2*min(contrast,outer)
                        if score>best[0]:
                            best[0],best[1],best[2],best[3],best[4] = score,contrast,outer,worst,spread
    return best


def proposals(images,locator):
    # The temporal path can follow the wrong object. Also consider
    # plausible single-frame alternatives away from its chosen hinge.
    positions = []
    for image in images:
        cells = scan(image)
        positions.append(cells[np.argsort(-cells[:,0])[:24]])
    desc = np.vstack([descriptor(im,p) for im,p in zip(images,positions)])
    prob = locator.predict_proba(desc)[:,1].reshape(len(images),24)
    found = np.stack(positions)
    quality = found[:,:,0]*(.05+prob)**1.4
    opened = quality*(found[:,:,5]>0)
    closed = quality*(found[:,:,5]==0)
    return np.column_stack([opened.max(1),closed.max(1),opened.max(1)/(10+quality.max(1)),
                            (opened>12).sum(1), (opened*found[:,:,5]).max(1)])


def features(pixels,track,locator):
    smoothed = gaussian_filter(pixels.astype(np.float32),sigma=(0,1,1))
    gap = np.stack([wedge(im,p) for im,p in zip(smoothed,track)])
    candidates = proposals(smoothed,locator)
    signal = signals(track)
    quality,x,y,dx,dy,half,opening,movement = track[:,:8].T
    strength,a,b,u,v,spread,span = track[:,8:].T
    # Keep a similar appearance frame-to-frame, without a frame index.
    align = np.hypot(x-a,y-b)
    step = np.linalg.norm(np.gradient(track[:,1:5],axis=0),axis=1)
    raw = np.column_stack([signal["gape"],half,opening,quality,strength,spread,span,
                           align,movement,step,np.hypot(dx,dy),gap,candidates])
    summary = raw[:,[0,1,2,3,4,8,9,11,14,16,17,18]]
    local = uniform_filter1d(summary,3,axis=0,mode="nearest")
    wider = uniform_filter1d(summary,7,axis=0,mode="nearest")
    peak = maximum_filter1d(summary,5,axis=0,mode="nearest")
    # Relative contrast helps when a whole recording is dark or blurred.
    return np.column_stack([raw,local,wider,peak,local-np.median(summary,axis=0)])


def extract(tag):
    with np.load(OUT/"tracks.npz") as tracks:
        return features(frames(tag),tracks[tag],head)


if __name__=="__main__":
    with (OUT/"locator.pkl").open("rb") as f:
        head = pickle.load(f)
    with np.load(OUT/"tracks.npz") as tracks:
        tags = tracks.files
    wedge(np.zeros((224,224),np.float32),np.ones(15))
    with Run("0136 silent features",["describe"]).stage("describe") as stage, ProcessPoolExecutor(6) as pool:
        bank = {}
        for i,(tag,x) in enumerate(zip(tags,pool.map(extract,tags)),1):
            bank[tag] = x
            if i%10==0 or i==len(tags):
                stage.update(i,total=len(tags))
    np.savez(OUT/"features.npz",**bank)
