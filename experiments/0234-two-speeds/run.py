"""Probe opening pace modes using other dates and speaker-matched examples."""
from tempo import groups,profile,fit,score,within,HERE,save
import numpy as np
def main():
    dev,test,extra=groups()
    out={}
    for key,q in [('dev',dev),('test',test),('all_extra',extra),('partners',[r for r in test if r['bird'] in ('Half Dome','Necklace')]),
        ('other',[r for r in test if r['bird'] not in ('Half Dome','Necklace')])]:
        out[key]=d=profile(q)
        out[key+'_mean']=profile(q,'mean')
        print(key,d['n'],d['dates'],d['bins'],d['tail'],out[key+'_mean']['bins'])
    out['density']=score(fit(dev),test)
    for k,d in out['density'].items():
        print(k,d['peaks'],np.round(d['1']['difference'],3),np.round(d['student']['difference'],3))
    for k,t in [('across_dates',['bird','n','device','site']),('within_dates',['bird','n','device','site','date']),
                ('day_bird',['bird','date']),('controls',['bird','n','site'])]:
        out[k]=d=within(dev+extra,t)
        print(k,d['n'],d['birds'],*(np.round(d[q].get('difference',[]),1) for q in ['first','width','silence','second']))
    save(HERE/'results.json',out)
if __name__=='__main__':main()
