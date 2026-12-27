import duckdb, pandas as pd
c=duckdb.connect(); c.execute(open('sql/01_clean.sql').read())
md=lambda d:'\n'.join(['|'+'|'.join(map(str,d.columns))+'|','|'+'---|'*len(d.columns)]+['|'+'|'.join(map(str,r))+'|' for r in d.itertuples(index=False)])
out=["# Zippto Night Owl report",open('report_body.md').read(),"## Answer table (M3)"]
for part in open('sql/02_questions.sql').read().split('-- Q')[1:]:
    n,q=part.split('\n',1); out+=[f"### Q{n}",md(c.execute(q).df()),f"```sql\n{q.strip()}\n```"]
out+=["## Experiment table (M4)",md(pd.read_csv('experiment_results.csv').fillna('')),"## Weekly night orders per user",md(pd.read_csv('experiment_weekly.csv').round(4))]
open('REPORT.md','w').write('\n\n'.join(out))

# M2 table and the CFO memo (M6)
m2=c.execute("""SELECT printf('%02d-%02d',hr//4*4,hr//4*4+4) AS hour_band, city, count(*) orders,
 round(avg(net_rev-rider_cost-pack-store_cost),2) margin_per_order
 FROM orders_clean WHERE post GROUP BY ALL ORDER BY ALL""")
m2=m2.df()
memo=open('CFO_memo.md').read()
open('REPORT.md','a').write('\n\n## Margin by hour band and city, since launch (M2)\n\n'+md(m2)+'\n\n<div style="page-break-before: always"></div>\n\n## CFO memo (M6)\n\n'+memo.replace('# To:','**To:**',1).replace('. Night delivery and free night delivery','** Night delivery and free night delivery',1))
