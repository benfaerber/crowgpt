import unittest
import pickle
import numpy as np

from clips136 import HERE, OUT, corpus, frames, intervals, masks, read
from classifier import folds, postprocess, score, select
from classify import classify


class Methods(unittest.TestCase):
    def test_legacy_rules(self):
        values = np.random.default_rng(136).random((12,51))
        expected = np.stack([masks(intervals(row)) for row in values])
        np.testing.assert_array_equal(postprocess(values>=.15),expected)

    def test_clips_never_join(self):
        votes = np.array([[0,0,1],[1,0,0],[1,0,1]],dtype=bool)
        np.testing.assert_array_equal(postprocess(votes),
                                      [[0,0,0],[0,0,0],[1,1,1]])

    def test_nested_exclusions(self):
        seen = []
        for train,test in folds(58,5):
            seen.extend(test)
            for a,b in folds(len(train),4):
                self.assertFalse(set(train[a])&set(train[b]))
                self.assertFalse(set(train[a])&set(test))
                self.assertFalse(set(train[b])&set(test))
        self.assertEqual(sorted(seen),list(range(58)))

    def test_calibration(self):
        y = np.zeros((4,51),bool)
        y[:2] = True
        scores = np.where(y,.8,.3)
        cut = select(scores,y)
        self.assertFalse(cut["fallback"])
        self.assertEqual(cut["inner_precision"],1.)
        self.assertTrue(select(np.ones_like(scores),y)["fallback"])

    def test_bad_crop(self):
        with self.assertRaises(ValueError):
            classify(np.zeros((51,64,64),np.uint8))


@unittest.skipUnless((OUT/"classifier.pkl").exists(),"Requires local 0136 models")
class Integration(unittest.TestCase):
    def test_withheld_predictions(self):
        _,labels = corpus()
        with np.load(OUT/"held_out.npz") as f:
            tags=f["tags"]
            self.assertEqual(len(set(tags)),58)
            self.assertTrue(all(labels[t] is not None for t in tags))
            y = np.stack([masks(labels[t]) for t in tags])
            for name,s in [("classifier",f["scores"]>=f["cutoffs"][:,None]),
                           ("control",f["control"]>=.15),("published",f["published"]>=.15)]:
                z = postprocess(s)
                report = read(HERE/"results.json")["held_out"][name]["frames"]
                self.assertEqual(int(y.sum()),report["reference"])
                self.assertEqual(int(z.sum()),report["predicted"])
                self.assertEqual(int((y&z).sum()),report["matches"])

    def test_export(self):
        tag = "S155"
        result = classify(frames(tag))
        with (OUT/"classifier.pkl").open("rb") as f:
            model,cutoff = pickle.load(f)
        with np.load(OUT/"features.npz") as bank:
            np.testing.assert_allclose(result["scores"],score(model,bank[tag]))
        self.assertEqual(result["cutoff"],cutoff)


if __name__=="__main__":
    unittest.main()
