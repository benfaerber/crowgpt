import unittest

import numpy as np

from prepare import calls
from review import order
from run import features, pick, predict, split
from score import score


def event(n, up, sizes):
    return dict(id=str(n),up=up,birds=[dict(size=s,det=i,boxes=[[0,0,s,s]]*9)
                                     for i,s in enumerate(sizes)])


class CallerTests(unittest.TestCase):
    def test_segment_filter(self):
        row = dict(windows=[dict(start_s=0,end_s=3,p_several=.25)],
                   caws=[dict(onset=a,offset=b) for a,b in [(0,.2),(.5,.7),(1,2),(2.7,3)]])
        self.assertEqual(list(calls(row)),[(.5,.7)])
        row["windows"][0]["p_several"] = .583
        self.assertEqual(list(calls(row)),[])

    def test_split_excludes_pair_uploaders_even_on_another_clip(self):
        events = [event(0,"0",[1]),event(1,"1",[1]),event(2,"2",[1]),event(3,"2",[1,1])]
        self.assertEqual(split(events),[[events[0]],[events[1]]])

    def test_primary_is_one_event_per_group(self):
        rows = [event(0,"a",[.7,.1]),event(1,"a",[.3,.4]),event(2,"b",[.2,.2])]
        self.assertEqual(order(rows),([rows[1],rows[2]],[rows[0]]))

    def test_no_motion_is_tie(self):
        b = event(0,"0",[.25])["birds"][0]
        x = features(b,np.zeros((41,224,224),np.uint8),.6)
        self.assertEqual(x[0],x[1])
        self.assertEqual(x[1],x[2])
        self.assertEqual(pick(0), "tie")

    def test_side_swap(self):
        e = dict(event(0,"0",[.3,.2]),key="k",start=1,end=1.3)
        s = np.array([[1,2,1],[2,1,2]])
        a = predict(e,s)
        e["birds"].reverse()
        b = predict(e,s[::-1])
        self.assertEqual((a["model"],b["model"]),("A","B"))
        self.assertEqual(a["margin"],-b["margin"])
        self.assertEqual((a["shifted"],b["shifted"]),("B","A"))

    def test_review_consensus_and_freeze(self):
        key = dict(version="v",ids=["1","2","3"],primary=2)
        pred = {f"C{i:03}":dict(id=str(i),model="A",area="A",shifted="tie",size="B")
                for i in range(1,4)}
        one = dict(version="v",slot="first",answers={"C001":"A","C002":"B","C003":"A"})
        two = dict(version="v",slot="second",answers={"C001":"A","C002":"Unclear"})
        result = score(key,pred,[one,two])
        self.assertEqual(result["single_caller"],1)
        self.assertEqual(result["methods"]["shifted"]["ties"],1)
        self.assertEqual(result["verdict"],"underpowered")
        for reviews in ([one,one],[dict(one,version="bad")],[dict(one,answers={})]):
            with self.assertRaises(ValueError):
                score(key,pred,reviews)


if __name__=="__main__":
    unittest.main()
