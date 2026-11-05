import sys, duckdb, pandas as pd, numpy as np
pd.set_option('display.width',250)
con = duckdb.connect()
t = con.execute(f"select * from read_parquet('{sys.argv[1]}')").fetchdf()
t = t[t.via.notna()].copy()
t['a'] = t.tramo.str.split(';').str[0].str.strip(); t['b'] = t.tramo.str.split(';').str[1].str.strip()
meta = t.groupby('tid').agg(via=('via','first'),a=('a','first'),b=('b','first'),dist=('dist','first')).reset_index()

def chains(via):
    m = meta[meta.via==via]
    edges = {r.a: r for r in m.itertuples()}  # assumes one out-edge per node
    out = {}
    for r in m.itertuples(): out.setdefault(r.a, []).append(r)
    best = []
    def dfs(node, path, seen):
        nonlocal best
        ext = False
        for e in out.get(node, []):
            if e.b not in seen:
                ext = True; dfs(e.b, path+[e], seen|{e.b})
        if sum(x.dist for x in path) > sum(x.dist for x in best): best = path
    for s in out: dfs(s, [], {s})
    return best

hol = pd.to_datetime(['2022-10-17','2022-11-07','2022-11-14']).date
t['d'] = t.ts.dt.date
wd = t[(t.ts.dt.dayofweek<5) & (~t.d.isin(hol)) & (t.ts.dt.hour.between(5,20))]
slots = pd.DatetimeIndex(sorted(wd.ts.unique()))
allslots = pd.DatetimeIndex([s for d in sorted(set(wd.d)) for s in pd.date_range(pd.Timestamp(d)+pd.Timedelta(hours=5), periods=64, freq='15min')])
rows = []; panels=[]
for via in sys.argv[2:]:
    best = chains(via)
    tids = [e.tid for e in best]
    # reverse chain: edges b->a
    rev = []
    for e in reversed(best):
        r = meta[(meta.via==via)&(meta.a==e.b)&(meta.b==e.a)]
        if len(r): rev.append(r.iloc[0])
    for sentido, ids in [('A', tids), ('B', [r.tid for r in rev])]:
        if not ids: continue
        sub = wd[wd.tid.isin(ids)]
        piv = sub.pivot_table(index='ts', columns='tid', values='vp').reindex(allslots)
        dist = meta.set_index('tid').loc[ids,'dist']
        tt = (dist/1000) / piv[ids] * 3600  # s per tramo
        full = tt.notna().all(axis=1)
        covlen = tt.notna().mul(dist.values).sum(axis=1)/dist.sum()
        v95 = wd[wd.tid.isin(ids)].groupby('tid').vp.quantile(0.95).loc[ids]
        ff = ((dist/1000)/v95*3600).sum()
        dur = tt.sum(axis=1, min_count=len(ids))
        delay = dur - ff
        name = f"{via}_{sentido}"
        rows.append(dict(route=name, n_tramos=len(ids), km=dist.sum()/1000,
            desde=meta.set_index('tid').loc[ids[0],'a'], hasta=meta.set_index('tid').loc[ids[-1],'b'],
            compl_all=full.mean(), compl_len80=(covlen>=0.8).mean(), ff_min=ff/60,
            dur_med_min=dur.median()/60, delay_p50_min=delay.median()/60, delay_p90_min=delay.quantile(.9)/60))
        panels.append(pd.DataFrame({'slot':allslots,'route_id':name,'duration_s':dur.values,'static_duration_s':ff,'distance_m':dist.sum()}))
r = pd.DataFrame(rows); print(r.round(3).to_string(index=False))
p = pd.concat(panels); p['delay_s']=p.duration_s-p.static_duration_s
p.to_parquet('/tmp/eval_bogota/panel_candidatos.parquet')
# longest continuous run of weekdays with completeness>=90% for all routes
daily = p.assign(d=p.slot.dt.date).groupby(['d','route_id']).duration_s.apply(lambda s: s.notna().mean()).unstack()
print(daily.min(axis=1).round(2).to_string())
