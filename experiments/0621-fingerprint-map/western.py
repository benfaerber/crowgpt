"""Every recording's chance of West, from 0349's fingerprint model that never heard its state. For the map on the site."""

import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1] / "data" / "experiments" / HERE.name / "western.pkl"
OUT = HERE / "western.json"
SEED = 621
FOLDS = 10
REACHES = (75, 150, 300, 600, 1200)


class SoundsWestern:
    """One chance per recording, by id. A state's recordings are scored by a model trained without that state and without anyone who recorded there.

    The model learns California and the interior West against the East. The
    Northwest coast is in neither, so its recordings are only ever scored.
    """

    def __init__(self):
        if not CACHE.exists():
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_bytes(pickle.dumps(self._read()))
        found = pickle.loads(CACHE.read_bytes())
        self.ids, self.chance = found["ids"], found["chance"]

    @staticmethod
    def _read():
        sys.path.insert(0, str(HERE.parent / "0349-fingerprint-regions"))
        from fingerprints import Fingerprint, Heard

        clips = Heard()
        task = clips.tasks()[0]
        chance = np.full(len(clips.person), np.nan)
        for state in sorted(set(clips.state)):
            test = clips.state == state
            train = task.kept & ~test & ~np.isin(clips.person, clips.person[test])
            chance[test] = Fingerprint().fit(clips.heard[train], task.label[train]).chances(clips.heard[test])[:, 0]
        return {"ids": np.array([r.id for r in clips.table.rows]), "chance": chance}

    def aligned(self, ids):
        if not (np.asarray(ids) == self.ids).all():
            raise ValueError("the recordings asked for are not the ones the model scored")
        return self.chance


class Reach:
    """How far a hexagon should borrow from its neighbours: each recordist's voices guessed from everyone else's map."""

    def __init__(self, voices):
        self.voices = voices
        people = np.unique(voices.person)
        dealt = np.random.default_rng(SEED).permutation(len(people)) % FOLDS
        self.fold = dealt[np.searchsorted(people, voices.person)]

    def errors(self):
        from rivals import Smooth

        v, missed = self.voices, {reach: [] for reach in REACHES}
        flat = []
        for fold in range(FOLDS):
            held = self.fold == fold
            smooth = Smooth(v.take(~held))
            flat.append(v.values[held, 0] - smooth.base[0])
            for reach in REACHES:
                missed[reach].append(v.values[held, 0] - smooth.predict(v.centre[held], reach)[:, 0])
        base = float(np.mean(np.concatenate(flat) ** 2))
        return {reach: round(1 - float(np.mean(np.concatenate(found) ** 2)) / base, 3) for reach, found in missed.items()}


if __name__ == "__main__":
    import json

    sys.path.insert(0, str(HERE.parent / "0349-fingerprint-regions"))
    from fingerprints import Heard

    from guessing import Levels
    from hexvoices import PITCH, Recordings

    clips, at = Heard(), Recordings()
    chance = SoundsWestern().aligned(at.ids)
    task = clips.tasks()[0]
    kept = task.kept
    levels = Levels(np.column_stack([chance, 1 - chance])[kept], task.label[kept], clips.person[kept], task.classes)
    found = {
        "west_or_east_from_one_recording_state_left_out": levels.report()["one_recording"],
        "recordings_called_western_by_side": {
            side: [int((clips.side == side).sum()), round(float((chance[clips.side == side] > 0.5).mean()), 4)]
            for side in ("West", "East", "Pacific Northwest")
        },
        "share_of_the_differences_between_voices_a_map_explains_by_reach_km": Reach(at.voices(chance[:, None])).errors(),
        "the_same_for_pitch": Reach(at.voices(at.calls[:, [PITCH]])).errors(),
    }
    OUT.write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
