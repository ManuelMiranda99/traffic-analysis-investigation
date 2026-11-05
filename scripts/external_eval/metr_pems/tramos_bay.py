import sys, pandas as pd, numpy as np
meta = pd.read_csv(sys.argv[1]); spd = pd.read_csv(sys.argv[2], index_col=0, parse_dates=True)
ids = set(int(c) for c in spd.columns); meta = meta[meta.sensor_id.isin(ids)]
print("meta sensores en datos:", len(meta), "de", len(ids)); print(meta.Type.value_counts().to_dict())
g = meta.groupby(["Fwy","Dir"]).agg(n=("sensor_id","size"), pm_min=("Abs_PM","min"), pm_max=("Abs_PM","max"))
g["km"]=(g.pm_max-g.pm_min)*1.609; print(g.sort_values("n",ascending=False).to_string())
# build tramos: per Fwy/Dir, sort by Abs_PM, cut greedy windows 6-13 km with max gap 2 km
out=[]
for (fwy,d),grp in meta.sort_values("Abs_PM").groupby(["Fwy","Dir"]):
    pm = grp.Abs_PM.values*1.609; sid=grp.sensor_id.values; i=0
    while i < len(pm):
        j=i
        while j+1<len(pm) and pm[j+1]-pm[i] <= 10 and pm[j+1]-pm[j] <= 2.5: j+=1
        L = pm[j]-pm[i]
        if L>=6 and j-i+1>=4: out.append((fwy,d,round(pm[i]/1.609,2),round(pm[j]/1.609,2),round(L,1),j-i+1,list(sid[i:j+1]))); i=j+1
        else: i+=1
t = pd.DataFrame(out, columns=["fwy","dir","pm_ini","pm_fin","km","n_sens","sensores"])
print("\ntramos candidatos (6-10 km, gap<=2.5 km, >=4 sensores):", len(t)); print(t.drop(columns="sensores").to_string())
# pseudo travel time for each tramo: cell-transmission, each sensor covers half distance to neighbors
res=[]
for _,r in t.iterrows():
    sub = meta.set_index("sensor_id").loc[r.sensores].sort_values("Abs_PM"); pm=sub.Abs_PM.values*1609.34
    edges = np.concatenate([[pm[0]], (pm[1:]+pm[:-1])/2, [pm[-1]]]); L=np.diff(edges)
    v = spd[[str(s) for s in r.sensores]].values*0.44704  # m/s
    tt = (L/v).sum(axis=1); s = pd.Series(tt, index=spd.index)
    s10 = s.resample("10min").mean(); s10=s10[(s10.index.day_of_week<5)&(s10.index.hour>=5)&(s10.index.hour<21)]
    ff = (L/np.nanpercentile(v,95,axis=0)).sum()
    dl = s10-ff
    pk = dl[(dl.index.hour>=7)&(dl.index.hour<9)|(dl.index.hour>=16)&(dl.index.hour<19)]
    res.append((f"{r.fwy}{r.dir}", r.km, round(ff/60,1), round(dl.mean()/60,2), round(dl.median()/60,2), round(pk.mean()/60,2), round(dl.quantile(.95)/60,1), round((dl/ff).quantile(.95),2)))
print(pd.DataFrame(res, columns=["tramo","km","ff_min","delay_med_min","delay_p50","delay_pico_min","delay_p95_min","ratio_p95"]).to_string())
