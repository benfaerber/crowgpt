"""Research-only scoring of a new 0133-format pair with a known caw time."""
import argparse
import json
from pathlib import Path
import pickle

import numpy as np

from dataset import OUT, read
from locate import describe, predict
from motion import features, NAMES
from models import rank_score, visible_score


def score(pixels, db, duration):
    if pixels.shape != (2,41,224,224) or pixels.dtype != np.uint8:
        raise ValueError("Expected two grayscale 41-frame uint8 crops, each 224 x 224")
    if db.shape != (41,) or not np.isfinite(db).all() or not .1<=duration<=.6:
        raise ValueError("Expected 41 finite audio levels and a 100–600 ms call")
    # Only load the fitted estimator generated locally by locate.py.
    with (OUT/"locator.pkl").open("rb") as f:
        locator = pickle.load(f)
    model = read(OUT/"model.json")
    if model["features"] != NAMES:
        raise ValueError("Mismatched model")
    descriptors = np.stack([describe(b[20]) for b in pixels])
    points = predict(locator,descriptors)
    pair = features(pixels,db,duration,points)
    margin = float(rank_score(pair,tuple(map(np.asarray,model["rank"]))))
    visibility = float(visible_score(pair,tuple(map(np.asarray,model["visible"]))))
    return dict(status="Experimental. Caller ranking failed validation.",
                preference="A" if margin>1e-10 else "B" if margin< -1e-10 else "tie",
                margin=margin, single_choice_logit=visibility,
                head_xy=points.tolist())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path, help="Local npz containing pixels and db")
    parser.add_argument("duration",type=float,help="Caw duration in seconds")
    args = parser.parse_args()
    with np.load(args.clip,allow_pickle=False) as raw:
        print(json.dumps(score(raw["pixels"],raw["db"],args.duration),indent=2))
