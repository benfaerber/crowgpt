"""Checks with a known answer: staged films and staged flocks.

    cd experiments/0320-do-listeners-react && \
        ../../data/experiments/0320-do-listeners-react/venv/bin/python -m unittest test_0320
"""

import unittest

import cv2
import numpy as np

from events import AnySound
from motion import SHOT, PinnedBackground, Region
from reactions import Event, Reckoning, Series


class StagedFilm:
    """A textured yard filmed by an unsteady hand, with birds that bob on cue."""

    def __init__(self, shake: float, bob: tuple[float, float], seed: int = 1):
        random = np.random.default_rng(seed)
        self.width, self.height = 640, 360
        yard = cv2.GaussianBlur(random.uniform(0, 255, (460, 740)).astype(np.float32), (0, 0), 3)
        yard = (yard - yard.mean()) / yard.std() * 30 + 120
        coat = cv2.GaussianBlur(random.uniform(0, 255, (60, 60)).astype(np.float32), (0, 0), 2)
        coat = (coat - coat.mean()) / coat.std() * 25 + 50
        hand = np.cumsum(random.normal(0, shake, (SHOT.frames, 2)), axis=0)
        frames = []
        for frame in range(SHOT.frames):
            stage = yard.copy()
            for (x, y), height in zip(((250, 200), (470, 200)), bob):
                phase = max(0, frame - SHOT.middle)
                lift = int(round(2 * np.sin(frame) + height * np.sin(phase * 0.8)))
                stage[y + lift:y + 60 + lift, x:x + 60] = coat
            moved = cv2.warpAffine(stage, np.float32([[1, 0, hand[frame, 0] - 50], [0, 1, hand[frame, 1] - 50]]),
                                   (self.width, self.height), borderMode=cv2.BORDER_REFLECT)
            frames.append(np.clip(moved + random.normal(0, 2, moved.shape), 0, 255).astype(np.uint8))
        self.frames = np.array(frames)
        self.boxes = [[200 / 640, 150 / 360, 260 / 640, 210 / 360], [420 / 640, 150 / 360, 480 / 640, 210 / 360]]
        self.empty = [300 / 640, 20 / 360, 360 / 640, 80 / 360]

    def responses(self) -> list[float]:
        background = PinnedBackground(self, self.boxes)
        assert background.held
        found = []
        for box in self.boxes + [self.empty]:
            change = Region(self, background, box).change(np.ones(SHOT.frames)).tolist()
            change = [-1 if np.isnan(value) else value for value in change]
            found.append(float(np.log((Series.mean(change, (0.1, 1.6)) + .5) / (Series.mean(change, (-1.5, -0.3)) + .5))))
        return found


class MovementTest(unittest.TestCase):
    def test_only_the_bird_that_moves_responds(self):
        for shake in (0.0, 1.5):
            first, second, empty = StagedFilm(shake, (8, 0)).responses()
            self.assertGreater(first, 0.4)
            self.assertLess(abs(second), 0.12)
            self.assertLess(abs(empty), 0.12)

    def test_bigger_movement_bigger_response(self):
        small, large, _ = StagedFilm(1.0, (3, 10)).responses()
        self.assertGreater(large, small)


class CallFinderTest(unittest.TestCase):
    def test_finds_the_isolated_sound_and_not_the_echoing_one(self):
        level = np.full(1500, -60.0) + np.random.default_rng(0).normal(0, 0.5, 1500)
        level[600:625] = -30
        level[780:800] = -32
        level[1200:1230] = -35
        onsets = [call.onset for call in AnySound(level).isolated_calls()]
        self.assertEqual(len(onsets), 2)
        self.assertAlmostEqual(onsets[0], 6.0, delta=0.03)
        self.assertAlmostEqual(onsets[1], 12.0, delta=0.03)


class ReckoningTest(unittest.TestCase):
    @staticmethod
    def people(count, birds, caller, listener, seed):
        random = np.random.default_rng(seed)
        events = []
        for person in range(count):
            values = random.normal(0, 0.4, birds) + listener
            values[random.integers(birds)] += caller - listener
            events.append(Event(f"{seed}-{person}", f"{seed}-{person}", "", "call", values, values * 0, {}, {}))
        return events

    def book(self, count, birds, caller, listener, seed):
        calls = self.people(count, birds, caller, listener, seed) + self.people(count, 1, caller, 0, 1000 + seed)
        quiet = self.people(count, birds, 0, 0, 2000 + seed) + self.people(count, 1, 0, 0, 3000 + seed)
        return Reckoning(calls, quiet, seed=seed)

    def test_a_lone_moving_caller_is_not_taken_for_listeners(self):
        false = 0
        for seed in range(80):
            book = self.book(60, 2, 0.5, 0, seed)
            book.DRAWS = 1000
            false += book.listeners().clear
        self.assertLessEqual(false, 10)

    def test_recovers_listeners_who_move(self):
        self.assertAlmostEqual(self.book(400, 3, 0.5, 0.3, 5).listeners().value, 0.3, delta=0.08)


if __name__ == "__main__":
    unittest.main()
