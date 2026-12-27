import streamlit as st, pandas as pd
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
@st.cache_data
def load():
    d=pd.read_parquet("orders_clean.parquet")
    d["week"]=(d.ts.dt.normalize()-pd.Timestamp("2026-08-03")).dt.days//7+1
    d["hour_band"]=d.hr.map(lambda h:f"{h//4*4:02d}-{h//4*4+4:02d}")
    d["margin"]=d.net_rev-d.rider_cost-d["pack"]-d.store_cost
    d["on_time"]=d.delivered_minutes<=d.promised_minutes
    return d
d=load()
for col,label in [("city","City"),("hour_band","Hour band"),("week","Week (launch = 9)"),("grp","Experiment group")]:
    pick=st.sidebar.multiselect(label,sorted(d[col].unique()))
    if pick: d=d[d[col].isin(pick)]
st.title("Zippto Night Owl")
if d.empty: st.info("No orders match these filters."); st.stop()
def kpis(g):
    u=g.customer_id.value_counts()
    return pd.Series({"Orders":len(g),"GMV":g.gmv.sum(),"AOV":g.gmv.mean(),"Margin/order":g.margin.mean(),
        "Repeat %":100*(u>=2).mean(),"On-time %":100*g.on_time.mean()})
for c,(k,v) in zip(st.columns(6),kpis(d).items()): c.metric(k,f"{v:,.0f}" if k in("Orders","GMV") else f"{v:,.2f}")
st.caption("Delivered orders only. GMV is before refunds. Margin follows the cost sheet (refunds not deducted). Store-night cost is split across that night's orders.")
dims={"Week":"week","City":"city","Hour band":"hour_band","Experiment group":"grp","Store":"store_id"}
by=dims[st.selectbox("Break down by",list(dims))]
t=pd.DataFrame({k:kpis(g) for k,g in d.groupby(by)}).T
m=st.selectbox("Metric",list(t.columns))
st.bar_chart(t[m]); st.dataframe(t.round(2))
pick=st.selectbox("Drill down into",list(t.index))
x=d[d[by]==pick]
st.dataframe(pd.DataFrame({k:kpis(g) for k,g in x.groupby("store_id")}).T.round(2))
st.dataframe(x[["order_id","ts","city","store_id","grp","gmv","discount","delivery_fee","refund","margin","on_time"]].head(1000))
