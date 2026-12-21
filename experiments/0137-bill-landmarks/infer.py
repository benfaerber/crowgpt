"""Offline inference on a short square crop, independent of audio or marked poses."""
import argparse
import json
from pathlib import Path

import torch
import numpy as np
from points import OUT,NAMES
from network import Locator,infer
from zoom import Detail,refine
from evaluate137 import geometry,events,postprocess
from predict import pixels


def models(fold=0):
    base,detail = Locator(),Detail()
    for model,prefix in [(base,"fold"),(detail,"zoom")]:
        model.load_state_dict(torch.load(OUT/f"{prefix}{fold}.pt",map_location="cpu",weights_only=True))
        model.eval()
    return base,detail


def measure(images,fold=0):
    if images.ndim!=3 or images.shape[1:]!=(224,224) or images.dtype!=np.uint8 or not 3<=len(images)<=250:
        raise ValueError("Supply 3 to 250 grayscale uint8 frames, 224 x 224, sampled at 25 Hz")
    base,detail = models(fold)
    return refine(detail,images,infer(base,images))


def report(track):
    gap,angle = geometry(track[:,:,:2])
    spans = events(postprocess(gap>=5))
    return dict(note="Experimental 2D positions. Points can be occluded or absent. Peak mass is not visibility.",
                coordinates="224 x 224, x right and y down, [x, y, peak mass]",
                intervals_ms=[[40*a,40*(b+1)] for a,b in spans],
                frames=[dict(midpoint_ms=40*i+20,points=dict(zip(NAMES,pts.tolist())),
                             gap_px=float(gap[i]),angle_deg=float(angle[i]) if np.isfinite(angle[i]) else None)
                        for i,pts in enumerate(track)])


if __name__=="__main__":
    torch.set_num_threads(2)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("crop",type=Path,help="One bird, square clip up to 10 s, or 25 Hz .npy frames")
    print(json.dumps(report(measure(pixels(parser.parse_args().crop))),allow_nan=False))
