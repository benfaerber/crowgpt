"""Solo caw intervals and the relative frequency of three adjacent bands."""
from pathlib import Path
import sys
import numpy as np
from sklearn.mixture import GaussianMixture
from scipy.stats import skewnorm,t as student
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'0180-unseen-named-calls'))
sys.path.insert(0,str(HERE.parent/'0215-finding-the-suffix'))
from extra import additional,original
from paired import save,stats

def prepare(g):
    out=[]
    for r in g:
        if not 2<=len(r['spans'])<=5:continue
        a,b=np.array(r['spans']).T*10
        d=np.diff(a)
        if d.max()>1400 or d.min()<=0:continue
        out.append({k:r[k] for k in ['bird','id','date','site','device','sex','kind']}|
            dict(n=len(a),first=int(d[0]),mean=float(d.mean()),second=int(d[1]) if len(d)>1 else None,
             width=int(b[0]-a[0]),silence=int(a[1]-b[0])))
    return out
def groups():
    orig=original()
    dates={r['date'] for r in orig}
    more=prepare(additional()[0])
    return prepare(orig),[r for r in more if r['date'] not in dates],more

def comparison(u,v):
    return {k:stats([(r['date'],float(cond(r)),float(750<=r[v]<870)) for r in u]) for k,cond in [
        ('faster',lambda r:630<=r[v]<750),('slower',lambda r:870<=r[v]<990)]}
def profile(g,k='first'):
    x=np.array([r[k] for r in g])
    hist=np.histogram(x,bins=[0,510,630,750,870,990,1110,1500])[0]
    tests=comparison(g,k)
    return dict(n=len(g),dates=len({r['date'] for r in g}),birds=len({r['bird'] for r in g}),
      bins=hist.tolist(),tail=max(v.get('tail',1) for v in tests.values()),**tests)
def fit(g):
    x=np.log([r['first'] for r in g])
    models={str(i):GaussianMixture(i,random_state=234,n_init=12).fit(x[:,None]) for i in [1,2,3]}
    models['skew']=skewnorm(*skewnorm.fit(x))
    models['student']=student(*student.fit(x))
    return models

def score(models,h):
    x=np.log([r['first'] for r in h])
    grid=np.log(np.arange(300,1401))
    def scores(v):return {k:(m.score_samples(v[:,None]) if k.isdigit() else m.logpdf(v))/np.log(2) for k,m in models.items()}
    prediction=scores(x)
    density=scores(grid)
    out={}
    for k,y in prediction.items():
        pdf=2**density[k]/np.exp(grid)
        peaks=np.flatnonzero((pdf[1:-1]>pdf[:-2])&(pdf[1:-1]>pdf[2:]))+301
        d=out[k]=dict(peaks=peaks.tolist(),average_log2=y.mean())
        for b in ['1','skew','student']:
            d[b]=stats([(r['date'],p,q) for r,p,q in zip(h,y,prediction[b],strict=True)])
    return out

def within(g,keys):
    pairs=[]
    for r in g:
        if not 870<=r['first']<990:continue
        others=[s for s in g if 630<=s['first']<750 and all(r[k]==s[k] for k in keys) and ('date' in keys or r['date']!=s['date'])]
        if others:pairs.append((r,others))
    out=dict(n=len(pairs),birds=len({r['bird'] for r,_ in pairs}),references=len({s['id'] for _,h in pairs for s in h}))
    for key in ['first','width','silence','second']:
        out[key]=stats([(r['date'],r[key],np.mean([v[key] for v in others if v[key] is not None])) for r,others in pairs if r[key] is not None and any(q[key] is not None for q in others)])
    return out
