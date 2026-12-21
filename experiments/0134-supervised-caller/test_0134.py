import unittest

import numpy as np
from sklearn.linear_model import Ridge

from dataset import OUT, HERE, read, load
from locate import omitted
from models import rank_fit, rank_score, transform, visible_fit, visible_score
from motion import features, N_VIDEO
from predict import score


class Methods(unittest.TestCase):
    def test_sign_and_symmetry(self):
        x = np.random.default_rng(134).normal(size=(20,2,6))
        y = np.tile([1,-1],10)
        rank = rank_fit(x,y)
        gate = visible_fit(x,y>0)
        np.testing.assert_allclose(rank_score(x,rank),-rank_score(x[:,::-1],rank))
        np.testing.assert_allclose(visible_score(x,gate),visible_score(x[:,::-1],gate))

    def test_null_refits(self):
        rng = np.random.default_rng(2)
        x = rng.normal(size=(14,2,4))
        y = rng.choice([-1,1],size=(14,10))
        scale,coef = rank_fit(x,y)
        for j in range(y.shape[1]):
            fit = Ridge(alpha=14,fit_intercept=False).fit(transform(x,scale),y[:,j])
            np.testing.assert_allclose(coef[:,j],fit.coef_)

    def test_locator_exclusions(self):
        for f in range(5):
            for own in range(5):
                self.assertEqual(set(omitted(f,own)),{f,own})
            self.assertEqual(omitted(-1,f),(f,))

    def test_audio_has_no_side(self):
        rng = np.random.default_rng(41)
        x = rng.integers(0,256,(41,224,224),dtype=np.uint8)
        pair = np.stack((x,x))
        db = rng.normal(-30,8,size=41)
        xy = np.array([[55,65],[55,65]])
        real = features(pair,db,.21,xy)
        shifted = features(pair,db,.21,xy,audio_shift=8)
        np.testing.assert_allclose(real[0],real[1])
        np.testing.assert_allclose(real[:,:N_VIDEO],shifted[:,:N_VIDEO])
        self.assertFalse(np.allclose(real[:,N_VIDEO:],shifted[:,N_VIDEO:]))


@unittest.skipUnless((OUT/"model.json").exists(),"Requires the fitted local models")
class Artifacts(unittest.TestCase):
    def test_held_out_scores(self):
        rows = read(OUT/"cards.json")
        with np.load(OUT/"motion.npz") as raw:
            array = raw["array"]
        self.assertEqual(len({e["up"] for e in rows}),116)
        truth = np.array([{"A":1,"B":-1}.get(e["label"],0) for e in rows])
        folds = np.array([e["fold"] for e in rows])
        report = read(HERE/"results.json")
        pred = read(OUT/"predictions.json")
        for f in [0,1,2,3,4,-2]:
            subset = "cv" if f>=0 else "transfer"
            test = folds==f if f>=0 else np.array([e["deck"]=="0133" for e in rows])
            train = (~test)&(truth!=0)
            x = array[f,:,0,0]-array[f,:,0,1]
            z = np.clip(x/np.sqrt((x[train]**2).mean(axis=0)).clip(1e-8),-3,3)
            fit = Ridge(alpha=int(train.sum()),fit_intercept=False).fit(z[train],truth[train])
            saved = [pred[subset][e["tag"]]["combined"] for i,e in enumerate(rows) if test[i]]
            np.testing.assert_allclose(fit.predict(z[test]),saved)
        hits = sum(pred["cv"][e["tag"]]["combined"]*truth[i]>1e-10 for i,e in enumerate(rows))
        self.assertEqual(hits, report["cross_validation"]["ranking"]["combined"]["correct"])

    def test_local_inference(self):
        event = read(OUT/"cards.json")[0]
        x,db = load(event)
        a = score(x,db,event["end"]-event["start"])
        b = score(x[::-1],db,event["end"]-event["start"])
        self.assertAlmostEqual(a["margin"],-b["margin"])
        self.assertAlmostEqual(a["single_choice_logit"],b["single_choice_logit"])


if __name__=="__main__":
    unittest.main()
