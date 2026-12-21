"""Compare proposed directions with the margins held fixed."""
from functools import lru_cache
from itertools import permutations
from collections import Counter
import math

def exact(left,right,values,rule):
    # Distinguishable positions, interchangeable equal answers.
    order=sorted(left)
    @lru_cache(None)
    def visit(remaining):
        k=sum(remaining)
        if k==0:return {0:1}
        out=Counter()
        a=order[-k]
        for j,b in enumerate(values):
            if not remaining[j]:continue
            nxt=list(remaining)
            nxt[j]-=1
            step=int(rule(a,b))
            for score,count in visit(tuple(nxt)).items():out[score+step]+=count
        return out
    counts=tuple(right.count(z) for z in values)
    d=visit(counts)
    assert sum(d.values())==math.factorial(len(left))//math.prod(math.factorial(x) for x in counts)
    hit=sum(rule(a,b) for a,b in zip(left,right,strict=True))
    n=sum(d.values())
    return dict(hits=hit,expected=sum(k*v for k,v in d.items())/n,
           upper=sum(v for k,v in d.items() if k>=hit)/n,lower=sum(v for k,v in d.items() if k<=hit)/n)
def cyclic(a,b):return b=={2:3,3:4,4:2}.get(a,0)
def table(g,max_count=4):
    values=list(range(2,max_count+1))
    h=[r for r in g if r['a'] in values and r['b'] in values]
    if not h:return {'n':0}
    a=[r['a'] for r in h];b=[r['b'] for r in h]
    m=[[sum(x==i and y==j for x,y in zip(a,b,strict=True)) for j in values] for i in values]
    out=dict(n=len(h),days=len({r['date'] for r in h}),counts=m,
            cycle=exact(a,b,values,cyclic),same=exact(a,b,values,lambda i,j:i==j))
    if max_count==4:
        out['mapping']={''.join(map(str,seq)):sum(j==seq[i-2] for i,j in zip(a,b,strict=True)) for seq in permutations(values)}
    return out
def show(name,v):
    if not v['n']:return print(name,0)
    print(name,v['n'],v['days'],v['counts'],*(f"{v[k]['hits']} vs {v[k]['expected']:.2f} p={v[k][side]:.4f}" for k,side in [('cycle','upper'),('same','lower')]))
