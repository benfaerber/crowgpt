"""Measure a short, silent, square single-bird crop with the evaluated detector."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from cohort import HERE  # Set up imports from the earlier experiments.
from measure import measure, scan
from detector import train
from signals import signals
from timing135 import intervals


def pixels(path):
    if path.suffix==".npy":
        return np.load(path,allow_pickle=False)
    # The input must already be cropped around the whole bird, as in 0132.
    cmd = ["ffmpeg","-v","error","-i",str(path),"-an","-vf","fps=25,scale=224:224",
           "-frames:v","251","-pix_fmt","gray","-f","rawvideo","-"]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw,np.uint8).reshape(-1,224,224)


def estimate(frames,model):
    if frames.ndim!=3 or frames.shape[1:]!=(224,224) or frames.dtype!=np.uint8 or not 3<=len(frames)<=250:
        raise ValueError("Expected 3 to 250 grayscale 224 x 224 uint8 frames, sampled at 25 Hz.")
    scores=signals(measure(frames,model))["gape"]
    return dict(status="Research only. A visible gap does not identify a caller.",
                sample_ms=40,open_intervals=[dict(first_frame=a,last_frame=b,
                    start_ms=a*40,end_ms_exclusive=(b+1)*40) for a,b in intervals(scores)],
                scores=scores.tolist())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("crop",type=Path,help="Square cropped video up to 10 s or a 25 Hz grayscale .npy array")
    frames = pixels(parser.parse_args().crop)
    print(json.dumps(estimate(frames,train(scan)),indent=2))
