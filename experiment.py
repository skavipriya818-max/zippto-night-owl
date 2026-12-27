import duckdb, numpy as np, pandas as pd
from scipy import stats
c=duckdb.connect()
o=c.execute("select * from 'orders_clean.parquet'").df()
e=pd.read_csv('data/experiment_assignment.csv').merge(pd.read_csv('data/customers.csv'),on='customer_id')
o['vm']=o.net_rev-o.rider_cost-o.pack
o['vmr']=o.vm-o.refund
def agg(d,p):
    g=d.groupby('customer_id'); return pd.DataFrame({p+'n':g.size(),p+'gmv':g.gmv.sum(),p+'vm':g.vm.sum(),p+'vmr':g.vmr.sum()})
post=o[o.post]
for p,d in [('pre_',o[~o.post]),('night_',post[post.night]),('day_',post[~post.night]),('all_',post)]:
    e=e.join(agg(d,p),on='customer_id')
e=e.fillna(0); e['conv']=(e.night_n>0)*1.
T=e[e.experiment_group=='free_delivery']; C=e[e.experiment_group=='control']
print('SRM p',stats.chisquare([len(T),len(C)]).pvalue)
print('city p',stats.chi2_contingency(pd.crosstab(e.city,e.experiment_group)).pvalue)
def row(name,a,b):
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    rel=a.mean()/b.mean(); sl=rel*np.sqrt(a.var()/len(a)/a.mean()**2+b.var()/len(b)/b.mean()**2)
    return dict(metric=name,control=b.mean(),free=a.mean(),diff=d,lo=d-1.96*se,hi=d+1.96*se,lift=100*(rel-1),lift_lo=100*(rel-1.96*sl-1),lift_hi=100*(rel+1.96*sl-1),p=stats.ttest_ind(a,b,equal_var=False).pvalue)
def ratio(name,num,den):
    def f(g):
        x,y=g[num],g[den]; r=x.sum()/y.sum(); return r, (x-r*y).var()/len(g)/y.mean()**2
    a,va=f(T); b,vb=f(C); d=a-b; se=np.sqrt(va+vb)
    return dict(metric=name,control=b,free=a,diff=d,lo=d-1.96*se,hi=d+1.96*se,lift=100*(a/b-1),p=2*stats.norm.sf(abs(d/se)))
rows=[row(n,T[k],C[k]) for n,k in [('balance: pre orders/user','pre_n'),('balance: pre GMV/user','pre_gmv'),('night conversion','conv'),('night orders/user','night_n'),('day orders/user','day_n'),('all orders/user','all_n'),('night margin/user (variable)','night_vm'),('all margin/user (variable)','all_vm'),('all margin/user after refunds','all_vmr')]]
rows+=[ratio('night AOV','night_gmv','night_n'),ratio('AOV all','all_gmv','all_n'),ratio('night margin/order (variable)','night_vm','night_n')]
r=pd.DataFrame(rows).round(4); r.to_csv('experiment_results.csv',index=False); print(r.to_string(index=False))
a=o[o.post].copy(); a['wk']=((a.ts-pd.Timestamp('2026-09-28')).dt.days//7)+1
w=a[a.night].groupby(['wk','grp']).size().unstack()/pd.Series({'control':len(C),'free_delivery':len(T)})
w['lift_pct']=100*(w.free_delivery/w.control-1); w.to_csv('experiment_weekly.csv'); print(w.round(4))
s=stats.linregress(w.index,w.lift_pct); print('slope/wk',s.slope,'p',s.pvalue)
# bonus: day behaviour BEFORE launch of users who later ordered at night (control only)
print(C.groupby('conv')[['pre_n','day_n']].mean())
# bonus: 4-week forecast, last-4-week mean by weekday
n=a[a.night].groupby(a.ts.dt.normalize()).size(); print((n.groupby((n.index-n.index[0]).days//7).sum()).to_dict())
print(n.iloc[-28:].groupby(n.iloc[-28:].index.day_name()).mean().round(0).to_dict())
