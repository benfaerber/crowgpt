"""Use the fixed first two onsets in each part of a selected exchange."""
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'0232-reply-patterns'))
from answers import key
# isort: split
from views import ROWS,F
from notes import save

def snap(env,times):
    x=np.pad(env,14,mode='edge')
    z=np.zeros(len(env))
    for j in range(1,7):
        z+=x[14+j:14+j+len(z)]-x[14-j:14-j+len(z)]
    result=[]
    for u in times:
        j=max(0,u-11)
        score=z[j:u+10]-abs(np.arange(j,min(len(z),u+10))-u)*.4
        result.append(j+np.argmax(score))
    return np.array(result)
def rows():
    g=[]
    for r in key():
        if not r['usable'] or min(r['a'],r['b'])<2 or r['onsets'][1]>r['entry']:continue
        a=np.array(r['onsets']);b=r['entry']+np.array(r['answer'])
        v=np.diff(a)*10;w=np.diff(b)*10
        if max(v)>1400 or max(w)>1400:continue
        src=ROWS[r['rid']]
        e,_=F.detect(F.power(F.load(src)))
        q=snap(e,a[:2]);s=snap(e,b[:2])
        last=v[:sum(a<=b[0])-1][-1]
        g.append(r|dict(first=(v[0],w[0]),mean=(np.mean(v),np.mean(w)),latest=(last,w[0]),
               align=(10*(q[1]-q[0]),10*(s[1]-s[0])),site=src['site'],device=src['device']))
    return g
def perday(g):
    by={}
    for r in g:by.setdefault(r['date'],r)
    return list(by.values())

def compare(g,keys=('group',),measure='first',draws=99999):
    by=defaultdict(list)
    for r in g:by[tuple(r[k] for k in keys)].append(r)
    groups=[rr for rr in by.values() if len(rr)>1]
    n=sum(map(len,groups))
    if not n:return {'n':0}
    rng=np.random.default_rng(233)
    null=np.zeros(draws)
    close=np.zeros(draws)
    rows=[]
    for h in groups:
        a,b=np.array([r[measure] for r in h]).T
        obs=abs(a-b)
        err=abs(a[:,None]-b)
        for r,u,x,y in zip(h,obs,a,b,strict=True):rows.append([x,y,u,u<=100])
        for j in range(0,draws,5000):
            k=min(draws-j,5000)
            perm=rng.random((k,len(h))).argsort(axis=1)
            m=err[np.arange(len(h)),perm]
            null[j:j+k]+=m.sum(1)/n
            close[j:j+k]+=(m<=100).sum(1)/n
    a,b,u,ok=np.array(rows).T
    return dict(n=n,strata=len(groups),mean=[a.mean(),b.mean()],mean_error=u.mean(),permuted=null.mean(),gain=null.mean()-u.mean(),
        tail=(1+np.sum(null<=u.mean()+1.e-7))/(draws+1),median_error=np.median(u),correlation=np.corrcoef(a,b)[0,1],
        close=ok.mean(),close_null=close.mean(),close_tail=(1+np.sum(close>=ok.mean()-1.e-7))/(draws+1))
