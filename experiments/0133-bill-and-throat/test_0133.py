"""CPU checks with synthetic profiles and dummy reviews."""
import unittest
import numpy as np
from PIL import Image, ImageDraw

from evaluate import previous
from grade import human_score
from refine import refine
from signals import windows, paired, signals, choice


class Tests(unittest.TestCase):
    def test_windows(self):
        signal=np.arange(41)
        np.testing.assert_array_equal(windows(signal),[12,20,28])
        self.assertEqual(paired([0,1e-12]),dict(wins=0,losses=0,tied=2))
        self.assertAlmostEqual(paired([1]*6+[-1e-13])["p"],.03125)
        self.assertEqual(choice(-1e-10),"tie")

    def test_open_bill(self):
        def evidence(width):
            frame=Image.new("L",(224,224),200)
            draw=ImageDraw.Draw(frame)
            draw.ellipse((53,70,104,120),fill=20)
            for sign in (-1,1):
                draw.line((100,95,133,95+sign*width),fill=20,width=5)
            point=np.array([75.,100,95,33,0,0,0])
            return refine(np.asarray(frame,dtype=np.float32),point)[0]
        self.assertGreater(evidence(10),0)
        self.assertEqual(evidence(0),0)

    def test_low_confidence(self):
        track=np.zeros((41,15))
        track[:,5]=.4
        track[:,7]=15
        track[20,0]=80
        self.assertEqual(signals(track)["combined"].sum(),2)

    def test_remap(self):
        event={"birds":[{"det":3},{"det":6}]}
        self.assertEqual(previous(event,dict(model="A",det_a=6,det_b=3)),"B")
        self.assertIsNone(previous(event,dict(status="abstain")))
        with self.assertRaises(ValueError):
            previous(event,dict(model="A",det_a=7,det_b=3))

    def setUp(self):
        self.key=dict(version="v",ids=["x","y","z"])
        self.pred={f"P{i:03}":{"id":name,"combined":vote,"gape":"B","throat":"tie",
                               "size":"A","shifted":"A","0132":old}
                   for i,(name,vote,old) in enumerate(zip("xyz",["A","tie","A"],["B",None,None]),1)}
        self.first=dict(version="v",slot="first",answers=dict(P001="A",P002="B",P003="B"))
        self.second=dict(version="v",slot="second",answers=dict(P001="A",P002="B",P003="Unclear"))

    def test_consensus(self):
        result=human_score(self.key,self.pred,[self.first,self.second])
        self.assertEqual(result["named"],2)
        self.assertEqual(result["methods"]["combined"],dict(correct=1,abstained=1))
        self.assertEqual(result["combined_vs_chance"]["losses"],1)
        self.assertEqual(result["common_n"],1)
        self.assertFalse(result["passes_if_independent"])

    def test_validation(self):
        for bad in [dict(slot="first"),dict(slot=None),dict(version="w"),
                    dict(answers={}),dict(answers=dict(self.second["answers"],P001="wrong"))]:
            with self.assertRaises(ValueError):
                human_score(self.key,self.pred,[self.first,dict(self.second,**bad)])


if __name__=="__main__":
    unittest.main()
