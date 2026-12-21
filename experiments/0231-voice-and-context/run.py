"""Count observation language and tabulate text-only reply types."""
import re
from notes import F,REPLY,HERE,pairs,save
from tables import show,table

def main():
    g=list(F.corpus())
    out=dict(total=len(g),camera_mentioned=sum(r['verified'] for r in g))
    for label,expr in [('responses',REPLY),('food',r'\b(?:food|feed|eat)'),('site',r'feeding site'),
      ('alarm',r'\b(?:threat|alarm|warn)'),('signature',r'\bsignature'),('beg',r'\bbeg'),('grunt',r'\bgrunts?')]:
        h=[r for r in g if re.search(expr,r['text'],re.IGNORECASE)]
        out[label]=dict(n=len(h),dates=len({r['date'] for r in h}),camera_mentioned=sum(r['verified'] for r in h))
    g=pairs()
    for key,h in [('strict',[r for r in g if r['kind']=='strict']),('simple',[r for r in g if r['simple']]),('all',g)]:
        for n in [4,5]:
            tag=key+str(n)
            out[tag]=table(h,n)
            show(tag,out[tag])
    save(HERE/'results.json',out)
if __name__=='__main__':main()
