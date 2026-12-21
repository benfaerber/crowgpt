import unittest

import numpy as np

from cohort import HERE,OUT,read
from timing135 import audio, boundaries, hit, intervals, labels, matches, masks


class Timing(unittest.TestCase):
    def test_bridge(self):
        self.assertEqual(intervals([.15,0,.3,0,0,.7,0,0,.4,.4]),[(0,2),(8,9)])
        self.assertEqual(intervals([0,.9,0]),[])

    def test_edges(self):
        np.testing.assert_allclose(boundaries([(0,2)]),[[-20,100]])
        np.testing.assert_allclose(audio(dict(start=1,end=1.2),15),[500,700])
        self.assertTrue(hit([(13,17)],np.array([380,820])))
        self.assertFalse(hit([(13,17)],np.array([379,820])))

    def test_same_interval_required(self):
        self.assertFalse(hit([(1,3),(12,14)],np.array([20,580])))
        self.assertFalse(hit([],np.array([20,580])))
        self.assertEqual(matches([(1,3),(4,6)],[(2,4)]),1)
        self.assertEqual(matches([],[(2,4)]),0)
        self.assertEqual(matches([(1,3)],[]),0)

    def test_labels(self):
        self.assertEqual(len(labels()),75)
        self.assertEqual(masks([(0,1),(47,50)]).sum(),6)

    @unittest.skipUnless((OUT/"traces.npz").exists(),"Requires local traces")
    def test_audit(self):
        primary = read(HERE/"results.json")
        audit = read(HERE/"audit.json")
        for name in ("visual","automatic"):
            row = primary["all"][name]
            self.assertAlmostEqual(row["p"],audit["exact_tail"][name],delta=.0015)
            self.assertEqual(row["hits"],sum(primary[s][name]["hits"]
                                             for s in ("unused_recordings","earlier_solo")))
        from predict import estimate
        from detector import train
        from measure import scan
        tag="S155"
        result=estimate(np.load(OUT/"silent"/(tag+".npy")),train(scan))
        with np.load(OUT/"traces.npz") as raw:
            np.testing.assert_allclose(result["scores"],raw[tag])


if __name__=="__main__":
    unittest.main()
