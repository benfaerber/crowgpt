"""Rescore contour proposals using annotated head centers in development data."""
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from sklearn.ensemble import ExtraTreesClassifier

from inventory import read, OUT, HERE


def descriptor(image, positions):
    q,cx,cy,x,y,w,g=positions.T
    hx,hy=cx-.45*x,cy-.45*y
    # Facing direction normalized horizontally. Keep the broader body
    # context so a tail extending from below a bird is a poor match.
    v,u=np.mgrid[-45:90:11j,-95:45:12j]
    patch=map_coordinates(image, [hy[:,None,None]+v,hx[:,None,None]+np.sign(x[:,None,None])*u],
                          order=1,mode="nearest").reshape(len(q),-1)
    normalized=(patch-patch.mean(axis=1,keepdims=True))/(patch.std(axis=1,keepdims=True)+10)
    return np.column_stack([hy,abs(hx-112),y,abs(x),q,w,normalized,patch[:,::3]])


def train(scan):
    samples=[]
    target=[]
    centers=np.loadtxt(HERE/"heads.txt").reshape(-1,2,2)*2.24
    for event,points in zip(read(OUT/"inventory.json")["dev"],centers,strict=True):
        with np.load(OUT/"clips"/(event["id"]+".npz")) as raw:
            for im,center in zip(raw["pixels"][:,20],points):
                image=gaussian_filter(im.astype(np.float32),1.)
                found=scan(image)
                found=found[found[:,0]>15]
                if not len(found):
                    continue
                dist=np.linalg.norm(found[:,1:3]-.45*found[:,3:5]-center,axis=1)
                samples.append(descriptor(image,found))
                target.extend(dist<25)
    return ExtraTreesClassifier(n_estimators=64,min_samples_leaf=3,class_weight="balanced",
                                random_state=133).fit(np.vstack(samples),target)
