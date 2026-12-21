"""Test whether the observed reply pace is closer than unrelated alternatives."""
from spacing import rows,perday,compare,HERE,save
import numpy as np

def main():
    g=rows();h=perday(g)
    out=dict(eligible=len(g),dates=len(h))
    for name,data,keys in [('main',h,['group']),('all',g,['group']),('site',h,['site','device']),
        ('answer_count',h,['b']),('both_counts',h,['a','b']),('partners',[r for r in h if r['group']=='pair'],[]),
        ('other',[r for r in h if r['group']!='pair'],[]),('clear',perday([r for r in g if r['clear']]),['group'])]:
        for metric in ['first','mean','latest','align']:
            v=out[name+'_'+metric]=compare(data,keys,metric)
            if metric=='first' or name=='main':
                print(name,metric,v['n'],np.round([v.get(k,-1) for k in ['mean_error','permuted','gain','close','close_null','correlation']],3),v.get('tail'))
    save(HERE/'results.json',out)
if __name__=='__main__':main()
