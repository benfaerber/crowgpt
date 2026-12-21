"""Test the fast openings using other named recordings."""
import sys,hashlib,re,pickle
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'0234-two-speeds'))
from tempo import original,additional
# isort: split
from extra import F
OUT=F.DATA/'experiments'/HERE.name
SPECIAL={'L.C.','Patna'}
OTHER=r'\b(?:rattl|grunt|begg|coo\b|click|sing\b|song|scold|alarm|purr|scream|growl|croak)'
CROW=r'\b(?:call|caw|report|summon|appropriation|attention|contact|signature voic|quacky)'
MULTI=r'\b(?:other|another|answer|repl|respond|partner|duet|crows|parents?|chicks?|fledgling|juvenile|male\b)'
def earlier():return original()+additional()[0]
def label(r,names):
    text=r['text'].replace('Hooded crow (*Corvus cornix*): ','')
    birds=sorted(b for b in names if ('"'+b+'"') in text or re.search(r'(?<!\w)'+re.escape(b)+r'(?!\w)',text))
    if not birds:return
    females=[b for b in birds if names[b]=='female']
    female=len(females)==len(birds)==1 and r['sex']=='female' and r['stage']=='adult'
    certain=not ('?' in text or re.search(r'presum|probably|likely|perhaps',text,re.I))
    caw=bool(re.search(CROW,text,re.I)) and not re.search(OTHER,text,re.I)
    group=bool(re.search(MULTI,text,re.I))
    return dict(id=r['id'],birds=birds,female=female,certain=certain,caw=caw,multi=group,
          strict=female and certain and caw and not group,signature=bool(re.search(r'signature|quacky',text,re.I)),
          target=bool(set(birds)&SPECIAL),site=r['site'],device=r['device'],date=r['date'],camera=r['verified'])
def measure(row):
    r,meta=row
    y=F.load(r)
    sha=hashlib.sha256(y.tobytes()).hexdigest()
    y=y[:180*16000]
    _,spans=F.detect(F.power(y))
    d=np.diff([a for a,b in spans])*10
    n=len(spans)
    fast=(d<540)&(d>=280)
    return meta|dict(sha=sha,spans=spans,n=n,seconds=len(y)/16000,usable=bool(2<=n<=5 and max(d)<=1400),
        opening=bool(n>=2 and d[0]<540),first=int(d[0]) if n>=2 else None,pair=bool(np.any(fast[1:]&fast[:-1])))
def main():
    known=earlier()
    names={r['bird']:r['sex'] for r in known}
    ids={r['id'] for r in known};seen={r['sha'] for r in known}
    jobs=[(r,t) for r in F.corpus() if r['id'] not in ids and (t:=label(r,names))]
    OUT.mkdir(exist_ok=True,parents=True)
    g=[]
    with F.Run('0235 additional named files',['onsets']).stage('onsets') as stage,ProcessPoolExecutor(5) as pool:
        for i,r in enumerate(pool.map(measure,jobs,chunksize=3),1):
            if r['sha'] not in seen:g.append(r)
            seen.add(r['sha'])
            if i%25==0 or i==len(jobs):stage.update(i,len(jobs))
    (OUT/'spans.pkl').write_bytes(pickle.dumps((len(jobs),g)))
    print(len(jobs),len(g))
def records():return pickle.loads((OUT/'spans.pkl').read_bytes())[1]
if __name__=='__main__':main()
