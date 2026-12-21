"""Order the first interpretable category pair in each description."""
from pathlib import Path
import hashlib,re,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'0213-rattle-transfer'))
from rattle import F,save
REPLY=r'\b(?:answer|respond|repl)'
CATEGORIES=('attention','contact','appropriation','reporting')
# Anonymous zero-based order in the filtered 0139 descriptions.
STRICT={0:42,9:43,15:34,20:23,21:52,22:34,46:35,66:34,76:42,82:33,87:33,88:23,89:35,92:23,101:23,102:22,114:54,125:42,132:23}
ADDITIONAL={
  'plural':{16:54,50:53,64:54,84:33,90:22,109:42,142:42},
  'multiple':{4:24,12:34,13:35,18:22,68:34,77:34,128:23,141:34},
  'for_attention':{133:24,145:23},'mixed':{91:43}}
def raw():
    return [r for r in F.corpus() if re.search(REPLY,r['text'],re.IGNORECASE)]
def digest(g):
    return hashlib.sha256('\n'.join(r['text'] for r in g).encode()).hexdigest()
def pairs():
    g=raw()
    assert len(g)==171 and digest(g)=='96103800b1553e478df998f764928dfaf63b37d0584a23fcdd55305aa4125d01'
    out=[]
    for kind,d in ({'strict':STRICT}|ADDITIONAL).items():
        for j,p in d.items():
            r=g[j];t=r['text'].lower()
            a,b=divmod(p,10)
            assert CATEGORIES[a-2] in t and CATEGORIES[b-2] in t
            out.append(dict(id=r['id'],date=r['date'],a=a,b=b,kind=kind,
                     simple=kind=='strict' and '?' not in t and j not in (0,21)))
    assert len(out)==len({r['id'] for r in out})
    return sorted(out,key=lambda r:r['id'])
