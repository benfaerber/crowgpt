"""The twin test and the leftover model on made-up recordings, where what was planted is known."""

import numpy as np
from fingerprints import WIDTH, Fingerprint, Leftover, View  # isort: skip

from guessing import Folds, Guesser, Levels
from strangers import Twins


class MadeUp:
    """Recordists with a pitch, a timbre and a hiss of their own; a side can be planted in any of the three.

    The seven measures see pitch only. The fingerprint sees all three.
    """

    def __init__(self, pitch=0.0, timbre=0.0, hiss=0.0, meter_noise=0.0, people=900, seed=1):
        rng = np.random.default_rng(seed)
        who = np.repeat(np.arange(people), rng.integers(1, 5, people))
        west = (rng.random(people) < 0.3)[who]
        self.person, self.side = np.array([f"p{k}" for k in who]), np.where(west, 0, 1)

        def own(shift):
            return 0.7 * rng.normal(0, 1, people)[who] + 0.7 * rng.normal(0, 1, len(who)) + shift * west

        voice, background = np.column_stack([own(pitch), own(timbre)]), own(hiss)
        self.donor = self._strangers(who, rng)
        self.donor_person = self.person[self.donor]
        self.views = [
            View("seven_measures", Guesser, *(self._measured(v, meter_noise, rng) for v in (voice, voice[self.donor]))),
            View("fingerprint", Fingerprint, *(self._heard(v, background, rng) for v in (voice, voice[self.donor]))),
        ]
        self.views.append(View("leftover_fingerprint", Leftover, *(np.hstack([h, m]) for h, m in zip(*self._both()))))

    def _both(self):
        measured, heard = self.views
        return (heard.rows, heard.twins), (measured.rows, measured.twins)

    @staticmethod
    def _strangers(who, rng):
        donor = rng.integers(0, len(who), len(who))
        while (same := who[donor] == who).any():
            donor[same] = rng.integers(0, len(who), int(same.sum()))
        return donor

    @staticmethod
    def _measured(voice, noise, rng):
        out = rng.normal(0, 1, (len(voice), 7))
        out[:, 2] = voice[:, 0] + noise * rng.normal(0, 1, len(voice))
        return out

    @staticmethod
    def _heard(voice, background, rng):
        out = rng.normal(0, 0.05, (len(voice), WIDTH))
        for at, value in enumerate([voice[:, 0], voice[:, 1], background]):
            out[:, 3 * at : 3 * at + 3] += 2 * value[:, None]
        return out

    def found(self):
        """Each view's real-recording score and what its twins say, the first value of each."""
        twins = Twins(self.side, self.person, self.donor, self.donor_person, Folds(self.person, self.side))
        real = {}
        for view in self.views:
            kept = self.side >= 0
            levels = Levels(twins.hear(view)[kept], self.side[kept], self.person[kept], ["West", "East"])
            real[view.name] = levels.report()["first_class_recordist_scores_higher"][0]
        report = twins.report()
        voice = {name: report["voice"][name]["average"][0] for name in real}
        background = {name: report["background"][name]["average"][0] for name in real}
        return real, voice, background


def near_chance(value):
    return 0.43 < value < 0.57


def checks():
    real, voice, background = MadeUp(pitch=1.5).found()
    yield f"pitch planted: measures and fingerprint both hear the stranger ({voice})", min(voice["seven_measures"], voice["fingerprint"]) > 0.7
    yield f"pitch planted: no background is heard ({background})", all(near_chance(v) for v in background.values())
    yield f"pitch planted, exact meter: nothing is left over ({real['leftover_fingerprint']}, {voice['leftover_fingerprint']})", near_chance(real["leftover_fingerprint"]) and near_chance(voice["leftover_fingerprint"])

    real, voice, background = MadeUp(hiss=1.5).found()
    yield f"hiss planted: the fingerprint guesses real recordings ({real['fingerprint']}) and the measures do not ({real['seven_measures']})", real["fingerprint"] > 0.7 and near_chance(real["seven_measures"])
    yield f"hiss planted: the twins call it background ({background['fingerprint']}) and not voice ({voice['fingerprint']})", background["fingerprint"] > 0.7 and near_chance(voice["fingerprint"])

    real, voice, background = MadeUp(pitch=1.0, timbre=1.5).found()
    yield f"timbre planted: the leftover hears it in real calls ({real['leftover_fingerprint']}) and in strangers ({voice['leftover_fingerprint']})", min(real["leftover_fingerprint"], voice["leftover_fingerprint"]) > 0.7
    yield f"timbre planted: the fingerprint hears the stranger better than the measures ({voice})", voice["fingerprint"] > voice["seven_measures"] + 0.05

    real, voice, background = MadeUp(pitch=1.5, meter_noise=1.0).found()
    yield f"pitch planted, noisy meter: pitch stays in the leftover ({real['leftover_fingerprint']})", real["leftover_fingerprint"] > 0.6


if __name__ == "__main__":
    failed = [name for name, passed in checks() if print("ok  " if passed else "FAIL", name) or not passed]
    raise SystemExit(1 if failed else 0)
