"""Head motion, reversible changes in pose and audio alignment at three times."""
from ast import literal_eval
import numpy as np

from dataset import OUT, read, load, Run
from locate import center_for

OFFSETS = (-8,0,8)
FITS = (0,1,2,3,4,-2,-1)
VISUAL = ("activity","onset","middle","offset","return","darkening")
SYNC = ("energy_pose","energy_shadow","energy_motion","edge_motion")
NAMES = [region+"_"+feature for block in (VISUAL,SYNC)
         for region in ("head","rest") for feature in block]
N_VIDEO = 2*len(VISUAL)


def weights(center):
    y,x = np.mgrid[0:56,0:56]*4+1.5
    head = np.exp(-((x-center[0])**2+(y-center[1])**2)/(2*34**2))
    rest = (1-head)*np.exp(-((x-112)**2+(y-112)**2)/(2*72**2))
    regions = np.stack((head,rest)).reshape(2,-1)
    return (regions/regions.sum(axis=1,keepdims=True)).T


def normalize(x, floor):
    x = x-x.mean(axis=0)
    return x / np.sqrt((x*x).mean(axis=0)+floor**2)


def local(pixels, db, duration, center, offset, audio_offset):
    # 21 bins of 40 ms. All three windows use identical temporal support.
    t = 20+offset
    h = int(np.clip(round(duration*12.5),1,7))
    w = weights(center)
    clip = pixels[t-10:t+11]
    movement = np.log1p(abs(pixels[t-9:t+12]-pixels[t-11:t+10]) @ w)
    # A temporary pose or an opening should be different from both
    # flanks even if the bird has translated in the meantime.
    before,after = clip[:3].mean(0),clip[-3:].mean(0)
    back = (abs(clip-before)+abs(clip-after)-abs(before-after)).clip(0)
    pose = np.log1p(back @ w)
    shadow = -(clip @ w)
    base = (movement[:3].mean(0)+movement[-3:].mean(0))/2
    def around(a, shift):
        return a[9+shift:12+shift].mean(0)
    visual = np.stack([movement.mean(0),around(movement,-h)-base,
                       around(movement,0)-base, around(movement,h)-base,
                       around(pose,0), (around(shadow,0)-(shadow[:3].mean(0)
                       +shadow[-3:].mean(0))/2)/10], axis=1)

    t = 20+audio_offset
    level = normalize(db[t-10:t+11],2.)
    edge = normalize(abs(db[t-9:t+12]-db[t-11:t+10]),2.)
    synced = np.stack([level @ normalize(pose,.15),level @ normalize(shadow,2.),
                       level @ normalize(movement,.15),edge @ normalize(movement,.15)],axis=1)/21
    return np.concatenate((visual.ravel(),synced.ravel()))


def features(pixels,db,duration,centers,shift=0,audio_shift=None):
    if audio_shift is None:
        audio_shift = shift
    scaled = pixels.reshape(2,41,56,4,56,4).mean(axis=(3,5)).reshape(2,41,-1)
    return np.stack([local(b,db,duration,center,shift,audio_shift)
                     for b,center in zip(scaled,centers,strict=True)])


def extract():
    rows = read(OUT/"cards.json")
    with np.load(OUT/"centers.npz") as raw:
        centers = {literal_eval(k):raw[k] for k in raw}
    # Compute every fold-specific representation with held-out head estimates.
    conditions = [(0,0),(-8,-8),(8,8),(0,-8),(0,8)]
    array = np.empty((len(FITS),len(rows),len(conditions),2,len(NAMES)))
    with Run("0134 audiovisual features",["extract"]).stage("extract") as stage:
        for i,e in enumerate(rows):
            pixels,db = load(e)
            duration = e["end"]-e["start"]
            scaled = pixels.reshape(2,41,56,4,56,4).mean(axis=(3,5)).reshape(2,41,-1)
            cache = {}
            for j,test in enumerate(FITS):
                locations = center_for(centers,test,e)[i]
                key = locations.tobytes()
                if key not in cache:
                    cache[key] = [[local(b,db,duration,center,s,a)
                                   for b,center in zip(scaled,locations)] for s,a in conditions]
                array[j,i] = cache[key]
            if i%10==0 or i+1==len(rows):
                stage.update(i+1,total=len(rows))
    if not np.isfinite(array).all():
        raise ValueError("Non-finite features")
    np.savez(OUT/"motion.npz", array=array, ids=[r["id"] for r in rows], names=NAMES)


if __name__ == "__main__":
    extract()
