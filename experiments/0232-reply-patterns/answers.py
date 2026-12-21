"""Restore the earlier onset and opening count after freezing the reply marks."""
import sys,hashlib,json
from views import HERE,OUT,cases,ROWS,stereo
sys.path.insert(0,str(HERE.parent/'0231-voice-and-context'))
from notes import pairs
def key():
    path=HERE/'marks.txt'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='33ffe8cd4bf74529affa645dcd567addb58bce4f1ee8024cba88da335a464a46'
    shown=json.loads((OUT/'key.json').read_text())
    g=cases()
    assert [r['name'] for r in g]==shown
    look={r['id']:r for r in pairs()}
    out=[]
    for i,(r,line) in enumerate(zip(g,path.read_text().splitlines(),strict=True),1):
        grade,*notes=line.split()
        b=list(map(int,notes))
        assert grade in {'C','CX','W','WX','U'}
        assert (grade=='U' and not b) or (b and b[0]==0 and all(0<y-x<=140 for x,y in zip(b,b[1:])))
        follow=min(750,len(stereo(ROWS[r['rid']]))/160-r['b'])-b[-1] if b else 0
        assert follow>=0
        text=look.get(r['rid'])
        out.append(dict(number=i,date=r['date'],rid=r['rid'],group=r['group'],name=r['name'],a=len(r['a']),b=len(b),onsets=r['a'],
                answer=b,entry=r['b'],end=r['end'],match=r['match'],clear=(r['quality']=='clear' and grade=='C'),
                grade=grade,usable=grade in ('C','W'),follow=follow,described=text is not None,description=text))
    return out
