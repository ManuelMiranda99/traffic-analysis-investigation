import sys, duckdb, pandas as pd, numpy as np
pd.set_option('display.width',250)
t = duckdb.connect().execute(f"select * from read_parquet('{sys.argv[1]}')").fetchdf()
meta = t.groupby('tid').agg(via=('via','first'),tramo=('tramo','first'),dist=('dist','first'))
R = {
 # NQS sur: Cl 59 Sur (Bosa) -> Cl 12 (norte) y regreso, tramos de mayor completitud
 'NQS_N': [1001212,1000771,1000769,1001210,1001207,1001990,1000767,1001263,1001261,1001968],
 'NQS_S': [1001969,1001260,1001262,1000766,1000768,1001991,1001209,1001208,1000770,1001211],
}
pc = pd.read_parquet(sys.argv[2])
for k,v in R.items(): print(k, [(meta.loc[i,'via'],meta.loc[i,'tramo']) for i in v], meta.loc[v,'dist'].sum())
hol = pd.to_datetime(['2022-10-17','2022-11-07','2022-11-14']).date
t['d']=t.ts.dt.date
wd = t[(t.ts.dt.day_of_week<5)&(~t.d.isin(hol))&(t.ts.dt.hour.between(5,20))]
days = sorted(set(wd.d))
allslots = pd.DatetimeIndex([s for d in days for s in pd.date_range(pd.Timestamp(d)+pd.Timedelta(hours=5), periods=64, freq='15min')])
panels=[]
for name, ids in R.items():
    piv = wd[wd.tid.isin(ids)].pivot_table(index='ts',columns='tid',values='vp').reindex(allslots)[ids]
    dist = meta.loc[ids,'dist']
    tt = (dist/1000)/piv*3600
    v95 = wd[wd.tid.isin(ids)].groupby('tid').vp.quantile(.95).loc[ids]
    ff = ((dist/1000)/v95*3600).sum()
    dur = tt.sum(axis=1,min_count=len(ids))
    panels.append(pd.DataFrame({'slot':allslots,'route_id':name,'duration_s':dur.values,'static_duration_s':ff,'distance_m':dist.sum()}))
p = pd.concat([pc]+panels); p['delay_s']=p.duration_s-p.static_duration_s
keep = ['KR72_A','KR72_B','KR7_A','KR7_B','CL80_A','CL80_B','AV.CARACAS_A','AV.CARACAS_B','NQS_N','NQS_S']
p = p[p.route_id.isin(keep)]
p.to_parquet('/tmp/eval_bogota/panel_10rutas.parquet')
p['d']=p.slot.dt.date
daily = p.groupby(['d','route_id']).duration_s.apply(lambda s: s.notna().mean()).unstack()
print(daily.round(2).to_string())
s = p.groupby('route_id').agg(km=('distance_m',lambda x:x.iloc[0]/1000), compl=('duration_s',lambda x:x.notna().mean()),
    ff_min=('static_duration_s',lambda x:x.iloc[0]/60), delay_p50=('delay_s',lambda x:x.median()/60), delay_p90=('delay_s',lambda x:x.quantile(.9)/60), delay_neg=('delay_s',lambda x:(x<0).mean()))
print(s.round(3).to_string())
# hour profile of delay mean across routes
p['h']=p.slot.dt.hour
print((p.groupby(['h']).delay_s.mean()/60).round(1).to_string())
# continuity: run of consecutive weekdays (calendar) where all 10 routes >= 90%
ok = (daily.min(axis=1)>=0.9)
print("days all>=90%:", ok.sum(), "of", len(ok))
# missing slots pattern by hour
print((p.groupby('h').duration_s.apply(lambda s: s.isna().mean())).round(3).to_string())
