"""Background at the recording's ordinary level, instead of its quietest moments.

The quietest place in an edited file is often a fade. Here each call is matched to the
steadiest nearby stretch at the recording's typical level, at least 0.3 s from any kept call.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python \
      experiments/0327-fresh-witnesses/audit_ground.py
"""

import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import audit_sound as S
import numpy as np
from audit import CACHE, REPO, Recordings
from scipy.signal import butter, sosfilt

OUT = CACHE / "audit-background"
HOP = S.SR // 100
APART, STEADY_DB, TYPICAL = 0.3, 6.0, 40


class Ground(S.Embedder):
    """Picks and embeds typical background for one recording."""

    BAND = butter(4, [700, 4500], btype="band", fs=S.SR, output="sos")

    def levels(self, y):
        frames = sosfilt(self.BAND, y)[:len(y) // HOP * HOP].reshape(-1, HOP)
        return 10 * np.log10((frames ** 2).mean(1) + 1e-12)

    def spans(self, level, calls):
        free = np.ones(len(level), bool)
        for on, off in calls:
            free[max(0, int((on - APART) * 100)):int((off + APART) * 100) + 1] = False
        if not free.any():
            return []
        goal, out = np.percentile(level[free], TYPICAL), []
        for on, off in calls:
            n = max(4, int(np.ceil((off - on) * 100)))
            if n >= len(level):
                continue
            windows = np.lib.stride_tricks.sliding_window_view(level, n)
            usable = np.lib.stride_tricks.sliding_window_view(free, n).all(1)
            cost = np.abs(windows.mean(1) - goal) + 2 * np.maximum(
                windows.max(1) - windows.mean(1) - STEADY_DB, 0)
            if not usable.any():
                continue
            at = int(np.argmin(np.where(usable, cost, np.inf)))
            free[at:at + n] = False
            out.append((at / 100, at / 100 + off - on))
        return out

    def recording(self, path, calls, quiet):
        y = self.audio(path)
        level = self.levels(y)
        typical = float(np.median(level))
        depth = [typical - level[int(a * 100):max(int(b * 100), int(a * 100) + 1)].mean() for a, b in quiet]
        cut = [self.embed(y[int(max(0, a - self.EDGE) * S.SR):int((b + self.EDGE) * S.SR)])
               for a, b in self.spans(level, calls)]
        return {"embedding": np.mean(cut, axis=0) if cut else np.full(1024, np.nan),
                "quiet_below_median_db": np.array(depth),
                "quiet_at_edge": np.array([a < 1 or b > len(y) / S.SR - 1 for a, b in quiet])}


_worker = None


def start():
    global _worker
    _worker = Ground()


def work(name, *job):
    np.savez_compressed(OUT / f"{name}.npz", **_worker.recording(*job))


def main():
    sys.path.insert(0, str(REPO / "crowgpt" / "src"))
    from crowgpt.progress import Run

    OUT.mkdir(parents=True, exist_ok=True)
    fresh = Recordings("fresh")
    corpus = Recordings("corpus", fresh.eligible_people, fresh.digests)
    jobs = [(f"{r['source']}-{r['ref']}", str(S.source(r)), i["calls"], i["quiet"])
            for d in (fresh, corpus) for r, i in zip(d.rows, d.items)]
    jobs = [j for j in jobs if not (OUT / f"{j[0]}.npz").exists()]
    with Run("0327 audit typical background", ["embed"]).stage("embed") as stage:
        with ProcessPoolExecutor(3, initializer=start) as pool:
            for n, done in enumerate(as_completed([pool.submit(work, *j) for j in jobs]), 1):
                done.result()
                stage.update(n, len(jobs))


if __name__ == "__main__":
    main()
