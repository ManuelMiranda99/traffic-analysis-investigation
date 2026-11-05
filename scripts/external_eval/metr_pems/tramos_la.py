import sys, pandas as pd, numpy as np
loc = pd.read_csv(sys.argv[1]); dist = pd.read_csv(sys.argv[2]); spd=pd.read_csv(sys.argv[3], index_col=0, nrows=5)
ids = set(loc.sensor_id); print("sensores loc:", len(loc), "cols datos coinciden:", set(int(c) for c in spd.columns)==ids)
d = dist[dist["from"].isin(ids)&dist["to"].isin(ids)&(dist["from"]!=dist["to"])]
print("pares dirigidos entre los 207:", len(d), "costo (m) p50/p95:", d.cost.quantile([.5,.95]).round(0).tolist())
# asimetría -> direccionalidad
m = d.merge(d, left_on=["from","to"], right_on=["to","from"], how="left", suffixes=("","_r"))
print("pares con inverso:", m.cost_r.notna().sum(), "sin inverso (solo una dirección):", m.cost_r.isna().sum())
# sucesor más cercano aguas abajo
succ = d.sort_values("cost").groupby("from").first()
print("sucesor más cercano (m) cuantiles:", succ.cost.quantile([.1,.5,.9]).round(0).tolist())
# encadenar: arista from->to si es el sucesor más cercano y to no tiene otro predecesor más cercano
s = succ[succ.cost<=3000]
pred = s.reset_index().sort_values("cost").groupby("to").first()
edges = {f:t for t,f in pred["from"].items()}
starts = set(edges) - set(edges.values())
chains=[]
for st in starts:
    c=[st]; L=0
    while c[-1] in edges and edges[c[-1]] not in c: L+=s.loc[c[-1],"cost"]; c.append(edges[c[-1]])
    chains.append((len(c), round(L/1000,1), c))
chains.sort(key=lambda x:-x[1])
print("cadenas:", len(chains), "con >=6 km:", sum(1 for c in chains if c[1]>=6))
for n,L,c in chains[:14]:
    ll = loc.set_index("sensor_id").loc[c]
    print(n, L, "km", "lat %.3f->%.3f lon %.3f->%.3f"%(ll.latitude.iloc[0],ll.latitude.iloc[-1],ll.longitude.iloc[0],ll.longitude.iloc[-1]))
