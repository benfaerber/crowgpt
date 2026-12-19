"""Attack 10: other loud sounds in the same recordings, cut out and described exactly as the calls were.

Everything a twin cannot swap (the recorder, the echo of the place, the distance) is shared by a crow's call and by
whatever else was loud in the same twenty seconds. If the model taught on crow calls reads West or East just as well
from a sound BirdNET says is no crow, it is reading the recording and not the crow.

Also rebuilds a sample of the stored fingerprints and twins from the audio, to check they are what 0326 says.
Runs BirdNET on the CPU, one thread in each of eight workers. Run with CUDA_VISIBLE_DEVICES="".
"""

import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from audit0349_common import ROOT, SCRATCH, STUDY, Rows

CACHE = SCRATCH / "audit0349_others.pkl"
PER_RECORDING = 3
REBUILT = 300
WORKER = None


class Cutter:
    """One excerpt's sounds that are not the crow calls 0326 measured, cut as `measure.Embedder.spans` cuts a call."""

    def __init__(self):
        sys.path.insert(0, str(STUDY))
        import fingerprints  # noqa: F401

        from calls import HOP, CallFinder, Loudness
        from measure import Embedder, Excerpt, Recorder, load

        self.hop, self.finder, self.loudness, self.load = HOP, CallFinder(), Loudness, load
        self.excerpt, self.embedder, self.recorder = Excerpt, Embedder(), Recorder()

    def others(self, job):
        y = self.load(job["id"], "calls")
        excerpt = self.excerpt(y, job["peaks"], self.finder)
        taken = [(c.start - 10, c.stop + 10) for c in excerpt.calls]
        found = [
            c
            for c in self.finder.find(excerpt.loudness)
            if not any(a <= c.peak < b for a, b in taken)
            and not any(c.start - self.excerpt.SLACK <= p < c.stop + self.excerpt.SLACK for p in job["peaks"])
        ]
        out = []
        for c in sorted(found, key=lambda c: -c.snr)[:PER_RECORDING]:
            vector, crow = self.embedder.embed(y[max(0, c.start - 2) * self.hop : (c.stop + 5) * self.hop])
            out.append({"vector": vector.astype("f4"), "crow": crow, "frames": c.stop - c.start, "snr": c.snr, "isolated": c.isolated})
        item = {"id": job["id"], "others": out, "sounds": len(found)}
        if job.get("rebuild"):
            item["calls"] = self.embedder.calls(excerpt)[0] if excerpt.usable else None
            bed = self.load(job["id"], "bed")
            _, twin = self.recorder.twin(job["donor"], bed, excerpt.level) if job.get("donor") else (None, None)
            item["twin"] = None if twin is None else self.embedder.calls(twin)[0]
        return item


def work(job):
    global WORKER
    WORKER = WORKER or Cutter()
    return WORKER.others(job)


class OtherSounds:
    """Up to three other loud sounds per recording as BirdNET hears them, kept in the scratch folder."""

    def __init__(self):
        if not CACHE.exists():
            CACHE.write_bytes(pickle.dumps(self._embed()))
        self.items = pickle.loads(CACHE.read_bytes())

    @staticmethod
    def _embed():
        sys.path.insert(0, str(STUDY))
        import fingerprints  # noqa: F401

        from measure import extracted

        sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
        from crowgpt.progress import Run

        r, cut = Rows(), extracted()
        rng = np.random.default_rng(0)
        rebuilt = set(rng.choice(len(r.ids), REBUILT, replace=False).tolist())
        jobs = []
        for i, rid in enumerate(r.ids):
            job = {"id": int(rid), "peaks": cut[int(rid)]["peaks"]}
            if i in rebuilt:
                job["rebuild"] = True
                if r.twin_donor[i] >= 0:
                    donor = int(r.ids[r.twin_donor[i]])
                    job["donor"] = {"id": donor, "peaks": cut[donor]["peaks"]}
            jobs.append(job)
        items = []
        with Run("0349 audit: other sounds in the same recordings", ["embed"]).stage("embed") as stage:
            with ProcessPoolExecutor(8) as pool:
                for n, item in enumerate(pool.map(work, jobs, chunksize=8), 1):
                    items.append(item)
                    if n % 100 == 0 or n == len(jobs):
                        stage.update(n, len(jobs))
        return items


if __name__ == "__main__":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    found = OtherSounds().items
    print(len(found), sum(len(i["others"]) for i in found), sum(bool(i["others"]) for i in found))
