"""Compare counted replies with the rules fixed before the new reading."""
from answers import key
from views import HERE,OUT
# isort: split
from notes import save
from tables import show,table
def main():
    g=key()
    save(OUT/'marks.json',g)
    h=[r for r in g if r['usable']]
    x=[r for r in h if not r['described']]
    y=[r for r in h if r['described']]
    one={}
    for r in x:
        if r['a'] in (2,3,4) and r['b'] in (2,3,4):one.setdefault(r['date'],r)
    out=dict(total=len(g),qualified=len(h),fresh=len(x),labels=len(y),agreement=sum(r['b']==r['description']['b'] for r in y))
    print(out)
    for label,rows in [('primary',x),('all',h),('known',y),('one',list(one.values())),
             ('clear',[r for r in h if r['clear']]),('agree',[r for r in h if r['match']]),
             ('clear_fresh',[r for r in x if r['clear']]),('single_fresh',[r for r in x if r['grade']=='C']),
             ('follow',[r for r in h if r['follow']>=120]),('follow_fresh',[r for r in x if r['follow']>=120])]:
        out[label]=table(rows)
        out[label+'_5']=table(rows,5)
        show(label,out[label])
    save(HERE/'results.json',out)
if __name__=='__main__':main()
