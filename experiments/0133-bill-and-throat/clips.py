"""Decode 25 Hz video and the synchronized crow-band envelope locally."""
from concurrent.futures import ProcessPoolExecutor
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

from inventory import OUT, prev, read, Run, ClipIndex


def boxes(event, bird, index):
    if "boxes" in bird:
        return np.asarray(bird["boxes"][2:7])
    track = next(t for t in prev.Tracker(.6,3).tracks(index) if bird["det"] in t.detections)
    i = track.detections.index(bird["det"])
    return np.array(track.boxes[i-2:i+3])


def decode(e):
    path = OUT/"clips"/(e["id"]+".npz")
    if path.exists() and "aligned" in np.load(path):
        return
    clip = prev.videos[e["key"]]
    frames = prev.decode_frames(e)
    if isinstance(frames,str):
        raise ValueError((e["id"],frames))
    start = (e["start"]+e["end"])/2-.82
    cmd = ["ffmpeg","-v","error","-i",clip.audio or clip.video,
           "-af",f"aresample=16000,atrim=start_sample={round(start*16000)}:end_sample={round(start*16000)+26240},asetpts=N/SR/TB","-vn","-ac","1","-ar","16000","-f","f32le","-"]
    a = np.frombuffer(subprocess.check_output(cmd),np.float32)
    if len(a)<37*640:
        raise ValueError(("audio too short",e["id"]))
    a = np.pad(a[:41*640],(0,max(0,41*640-len(a))))
    band = sosfilt(butter(4,[700,4500],fs=16000,btype="bandpass",output="sos"),a)
    envelope = 10*np.log10(1e-10+np.mean(band.reshape(41,640)**2,axis=1))
    index = ClipIndex.of(e["key"])
    patches, review, geometry = [],[],[]
    # Align each frame to the corresponding track. No privileged central crop.
    # ffmpeg fps=5 bin centers are t=(f+0.5)/5.
    center = (e["start"]+e["end"])/2
    phase = center*5 - int(center*5) - .5
    for bird in e["birds"]:
        bb = boxes(e,bird,index)
        geometry.append(bb)
        local = np.array([np.interp(np.arange(-20,21)/5+phase,np.arange(-2,3),col)
                          for col in bb.T]).T
        patches.append(np.stack([prev.crop_track(im[None],box)[0] for im,box in zip(frames,local)]))
        review.append(prev.crop_track(frames,bird["box"]))
    np.savez(path, aligned=True, pixels=patches, review=review, db=envelope, boxes=geometry)


if __name__=="__main__":
    (OUT/"clips").mkdir(exist_ok=True)
    events = sum(read(OUT/"inventory.json").values(),[])
    with Run("0133 clips",["sample"]).stage("sample") as stage, ProcessPoolExecutor(7,initializer=prev.setup) as pool:
        for i,_ in enumerate(pool.map(decode,events),1):
            if i%10==0 or i==len(events):
                stage.update(i,total=len(events))
    print(len(events))
