"""Score a short silent crop using the local all-readable research fit."""
import argparse
import json
import pickle
from pathlib import Path

import numpy as np

from clips136 import OUT
from predict import pixels
from appearance import features
from measure import measure
from classifier import score, postprocess


def classify(images):
    if (images.ndim!=3 or images.shape[1:]!=(224,224) or images.dtype!=np.uint8
            or not 3<=len(images)<=250):
        raise ValueError("Supply 3–250 grayscale uint8 frames, 224 x 224 at 25 Hz")
    with (OUT/"locator.pkl").open("rb") as f:
        locator = pickle.load(f)
    with (OUT/"classifier.pkl").open("rb") as f:
        model,cutoff = pickle.load(f)
    x = features(images,measure(images,locator),locator)
    scores = score(model,x)
    votes = postprocess(scores>=cutoff)
    edges = np.diff(np.r_[0,votes.astype(int),0])
    spans = [dict(start_ms=int(a)*40,end_ms_exclusive=int(b)*40)
             for a,b in zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1))]
    return dict(status="Research only. A visible opening alone does not establish a call.",
                sample_ms=40,cutoff=cutoff,open_intervals=spans,scores=scores.tolist())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("crop",type=Path,help="Square single-bird video up to 10 s, or a 25 Hz .npy crop")
    args = parser.parse_args()
    print(json.dumps(classify(pixels(args.crop)),indent=2))
