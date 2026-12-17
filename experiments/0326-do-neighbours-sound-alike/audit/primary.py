"""Recompute the planned number, then take it apart."""

import json
import time
import warnings

import numpy as np
from rebuild import FOLDER, MEASURES, NearFar, Recordings, Sample

warnings.filterwarnings("ignore", category=RuntimeWarning)

start = time.time()
recordings = Recordings()
out = {}
for half in ("held-out", "development", "both"):
    s = Sample(half, recordings=recordings)
    c = NearFar(s)
    per = c.each(s.z)
    lent = np.mean([c.each(t) for t in s.lent], 0)
    null = c.shuffle(s.z, 300)
    real = per.mean()
    out[half] = {
        "recordings": len(s.rows), "nodes": len(s.members), "anchors": len(c.anchors), "person_pairs": c.person_pairs,
        "blocks": len(set(c.block)),
        "calls": c.interval(per.mean(1)), "calls_wide_blocks": c.interval(per.mean(1), widen=3),
        "borrowed": c.interval(lent.mean(1)), "difference": c.interval((per - lent).mean(1)),
        "shuffle": [round(float(null.mean()), 4), round(float(null.std()), 4), round(float((1 + (null >= real).sum()) / (1 + len(null))), 4)],
        "each": {m: c.interval(per[:, k]) for k, m in enumerate(MEASURES)},
    }
    print(half, json.dumps(out[half], indent=1), round(time.time() - start), flush=True)
(FOLDER / "audit" / "primary.json").write_text(json.dumps(out, indent=1) + "\n")
