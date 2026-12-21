import unittest
import numpy as np
import torch

from points import dataset, OUT, HERE, frames, read
from network import warp, objective, decode
from zoom import crop
from evaluate137 import geometry
from infer import measure, report

torch.set_num_threads(2)


class Geometry(unittest.TestCase):
    def test_gap_angle(self):
        xy = np.array([[np.nan,np.nan],[1,0],[0,1],[0,0]])
        gap,angle = geometry(xy)
        self.assertAlmostEqual(float(angle),90.)
        self.assertAlmostEqual(float(gap),2**.5)
        xy[3] = np.nan
        self.assertTrue(np.isnan(geometry(xy)[1]))

    def test_reflection(self):
        x = torch.rand((1,1,64,64))
        p = torch.tensor([[[.75,.3]]])
        y,q = warp(x,p,torch.tensor([[[-1.,0.],[0.,1.]]]),torch.zeros(1,2))
        torch.testing.assert_close(y,x.flip(3))
        torch.testing.assert_close(q,torch.tensor([[[-.75,.3]]]))

    def test_missing(self):
        logits = torch.randn((1,4,40,40),requires_grad=True)
        points = torch.tensor([[[float("nan"),0.],[.3,.5],[.5,.4],[1.5,0.]]])
        objective(logits,points).backward()
        self.assertEqual(float(logits.grad[:,[0,3]].abs().sum()),0.)
        self.assertGreater(float(logits.grad[:,1].abs().sum()),0.)

    def test_peak(self):
        logits = torch.full((1,4,40,40),-100.)
        logits[:,:,8,10] = 1
        xy,conf = decode(logits)
        torch.testing.assert_close(xy[0,0],torch.tensor([10.5*5.6-.5,8.5*5.6-.5]))
        self.assertAlmostEqual(float(conf.min()),1.)

    def test_crop(self):
        image = np.zeros((1,224,224),np.uint8)
        image[0,80,95] = 255
        patch = crop(image,np.array([[95.5,80.5]]))
        self.assertAlmostEqual(float(patch[0,0,31,31]),1.,places=4)


@unittest.skipUnless((OUT/"detail5.npz").exists(),"Requires local fits")
class Local(unittest.TestCase):
    def test_split(self):
        items,x,truth,fold,split = dataset()
        self.assertEqual(len(set(t for t,j in items)),58)
        self.assertEqual(len(items),101)
        self.assertEqual(np.isfinite(truth[:,1,0]).sum(),90)
        for f in range(1,6):
            pred = {t for t,k in split.items() if k==f}
            self.assertFalse(pred & {t for (t,j),k in zip(items,fold) if k!=f})
            with np.load(OUT/f"detail{f}.npz") as z:
                self.assertEqual(set(z),pred)

    def test_export(self):
        split = dataset()[-1]
        f = split["S155"]
        image = frames("S155")
        track = measure(image,f)
        with np.load(OUT/f"detail{f}.npz") as z:
            np.testing.assert_allclose(track,z["S155"],atol=.001)
        self.assertEqual(len(report(track)["frames"]),51)
        self.assertTrue(np.isfinite(measure(image)).all())


if __name__=="__main__":
    unittest.main()
