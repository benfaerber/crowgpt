"""Rank the two visible tracks for one indexed clip and an audio call interval."""
import argparse
import json
import math

import numpy as np

import prepare
from prepare import HERE, candidates_at, crop_track, decode_frames, read
from run import features, predict


def identify(clip, start, end):
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end <= clip.duration_s
            and .1 <= end-start <= .6):
        raise ValueError("Expected a 100–600 ms call within the clip")
    matches = candidates_at(clip, [(start, end)])
    if not matches or len(matches[0]["birds"]) != 2:
        return {"status": "abstain", "reason": "needs two eligible continuous tracks"}
    event = matches[0]
    frames = decode_frames(event)
    if isinstance(frames, str):
        return {"status": "abstain", "reason": frames}
    weights = read(HERE/"model.json")
    scores = []
    for b in event["birds"]:
        crop = crop_track(frames,b["boxes"][4])
        rows = features(b,crop,end-start)
        scores.append([sum(v*r[k] for k,v in weights.items()) for r in rows])
    rank = predict(event,np.array(scores))
    return dict(status="experimental ranking" if rank["model"]!="tie" else "abstain",
                assumption="Exactly one visible bird called. Margin is not a probability.",
                boxes_xyxy_normalized={k:b["boxes"][4] for k,b in zip("AB",event["birds"])},
                **rank)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", help="0129 opaque clip key")
    parser.add_argument("start", type=float, help="Caw onset in seconds")
    parser.add_argument("end", type=float, help="Caw offset in seconds")
    args = parser.parse_args()
    prepare.setup()
    clip = prepare.videos.get(args.key)
    if not clip:
        parser.error("Unknown 0129 key")
    try:
        print(json.dumps(identify(clip,args.start,args.end),indent=2))
    except ValueError as exc:
        parser.error(str(exc))
