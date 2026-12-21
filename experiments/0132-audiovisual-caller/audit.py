"""Post-hoc control: give the two shifted times their own centered crops.

Rescore using the original frozen weights. Never fit on the new controls.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from prepare import OUT, Run, crop_track, decode_frames, dump, read, setup
from run import SHIFTS, features, split, timing


def centered(event):
    frames = decode_frames(event)
    if isinstance(frames,str):
        raise ValueError(event["id"], frames)
    bird = event["birds"][0]
    return [features(bird, crop_track(frames,bird["boxes"][4+2*s]),
                     event["end"]-event["start"])[i] for i,s in enumerate(SHIFTS)]


def main():
    weights = read(OUT/"model.json")
    failed = read(OUT/"failed.json")
    _, test = split([e for e in read(OUT/"events.json") if e["id"] not in failed])
    scores = {}
    run = Run("0132 centering audit", ["recenter"])
    with run.stage("recenter") as stage, ProcessPoolExecutor(8,initializer=setup) as pool:
        for i, (event, rows) in enumerate(zip(test, pool.map(centered,test)),1):
            scores[event["id"]] = np.array([[sum(w*r[k] for k,w in weights.items()) for r in rows]])
            if i%10==0 or i==len(test):
                stage.update(i,total=len(test))
    result = timing(test,scores)
    print(result)
    dump(OUT/"audit.json",result)


if __name__ == "__main__":
    main()
