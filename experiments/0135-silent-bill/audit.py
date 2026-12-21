"""Exploratory occupancy around the midpoint, duplicate and exact-test checks."""
import subprocess
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.signal import butter,sosfilt
from cohort import HERE, OUT, prev, read, dump
from timing135 import labels, masks, hit, audio


def envelope(e):
    clip = prev.videos[e["key"]]
    start = (e["start"]+e["end"])/2-.62
    first = round(start*16000)
    cmd = ["ffmpeg","-v","error","-i",clip.audio or clip.video,"-vn","-ac","1","-ar","16000",
           "-af",f"aresample=16000,atrim=start_sample={first}:end_sample={first+31*640},asetpts=N/SR/TB",
           "-f","f32le","-"]
    samples = np.frombuffer(subprocess.check_output(cmd),np.float32)
    if len(samples)!=31*640:
        raise ValueError(e["tag"])
    signal = sosfilt(butter(4,[700,4500],fs=16000,btype="bandpass",output="sos"),samples)
    return 10*np.log10(1e-10+(signal.reshape(31,640)**2).mean(1))


def check_duplicates(rows):
    descriptors = []
    for e in rows:
        t = e["target"]
        frames = np.load(OUT/"silent"/(e["tag"]+".npy"))[t-8:t+9:4]
        thumbnail = frames.reshape(5,32,7,32,7).mean((2,4)).ravel()
        centered = thumbnail-thumbnail.mean()
        descriptors.append(centered/max(1e-10,np.linalg.norm(centered)))
    similarity = np.array(descriptors)@np.array(descriptors).T
    return float(np.triu(similarity,1).max())


def alignment(rows,spans):
    main = []
    curve = []
    distribution = np.array([1.])
    for e in rows:
        t = e["target"]
        gaps = spans[e["tag"]] or []
        main.append(bool(hit(gaps,audio(e,t))))
        p = hit(gaps,audio(e,np.arange(15,36))).mean()
        distribution = np.convolve(distribution,[1-p,p])
        curve.append(masks(gaps)[t-15:t+16])
    return np.stack(curve),np.array(main),float(distribution[sum(main):].sum())


def counts(curve):
    left,center,right = curve[:,[7,15,23]].astype(int).T
    delta = center*2-left-right
    plus = int((delta>0).sum())
    minus = int((delta<0).sum())
    return dict(n=len(curve),early=int(left.sum()),middle=int(center.sum()),late=int(right.sum()),
                wins=plus,losses=minus,ties=len(curve)-plus-minus)


if __name__=="__main__":
    ref = labels()
    rows = [e for e in read(OUT/"key.json") if e["tag"] in ref]
    pred = read(OUT/"predictions.json")
    a,x,px = alignment(rows,ref)
    b,y,py = alignment(rows,pred)
    known = np.array([ref[e["tag"]] is not None for e in rows])
    unused = np.array([not e.get("reused") for e in rows])
    with ProcessPoolExecutor(5,initializer=prev.setup) as pool:
        db = np.stack(list(pool.map(envelope,rows)))
    report = dict(max_thumbnail_similarity=check_duplicates(rows),
                  exact_tail=dict(visual=px,automatic=py),
                  both_boundary_hits=int((x&y).sum()),
                  unreadable_automatic_hits=int((~known&y).sum()),
                  midpoint=dict(visual=counts(a),automatic=counts(b),
                                unused_visual=counts(a[unused]),unused_automatic=counts(b[unused]),
                                both=int((a[:,15]&b[:,15]).sum())),
                  audio_db=db.mean(0).tolist(),visual_open=a.sum(0).tolist(),
                  automatic_open=b.sum(0).tolist())
    dump(HERE/"audit.json",report)
    print({k:v for k,v in report.items() if not isinstance(v,list)})
