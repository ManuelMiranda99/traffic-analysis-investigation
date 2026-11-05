import sys, pandas as pd, numpy as np
path, name = sys.argv[1], sys.argv[2]
df = pd.read_csv(path, index_col=0, parse_dates=True)
print(name, df.shape, df.index.min(), df.index.max())
d = df.index.to_series().diff().value_counts().head(3); print("resolución:", d.to_dict())
full = pd.date_range(df.index.min(), df.index.max(), freq="5min"); print("timestamps faltantes:", len(full.difference(df.index)))
print("dtype", df.dtypes.iloc[0], "NaN%", round(df.isna().mean().mean()*100,2), "ceros%", round((df==0).mean().mean()*100,2))
v = df.replace(0, np.nan)
print("vel mph: p5/p50/p95/max", np.nanpercentile(v.values,[5,50,95]).round(1), np.nanmax(v.values))
# filas totalmente cero (caídas globales)
allzero = (df==0).all(axis=1); print("instantes con todos ceros:", allzero.sum())
days = pd.Series(df.index.normalize().unique()); wd = days[days.dt.dayofweek<5]
print("días:", len(days), "hábiles:", len(wd), "semanas aprox:", round(len(days)/7,1))
# completitud por día hábil 05:00-20:55
w = v[(v.index.dayofweek<5)&(v.index.hour>=5)&(v.index.hour<21)]
comp = w.notna().groupby(w.index.normalize()).mean().mean(axis=1)
print("completitud 05-21 lun-vie: media %.3f min %.3f; días <0.8: %d" % (comp.mean(), comp.min(), (comp<0.8).sum()))
print("días peores:", comp.nsmallest(5).round(3).to_dict())
# por sensor
sc = w.notna().mean(); print("sensores con completitud >=0.95:", (sc>=0.95).sum(), ">=0.9:", (sc>=0.9).sum(), "<0.5:", (sc<0.5).sum())
# reagregar 10 min
r = w.resample("10min").mean()
r = r[(r.index.dayofweek<5)&(r.index.hour>=5)&(r.index.hour<21)]
slots = r.groupby(r.index.normalize()).size(); print("franjas/día 10min:", slots.value_counts().to_dict())
# semanas continuas: corridas de días hábiles consecutivos sin hueco con comp>=0.8
good = comp[comp>=0.8].index
bd = pd.bdate_range(days.min(), days.max())
print("días hábiles calendario:", len(bd), "presentes:", len(set(bd)&set(wd)))
run=best=0
for d_ in bd:
    run = run+1 if d_ in set(good) else 0; best=max(best,run)
print("racha máx días hábiles con completitud>=0.8:", best, "(~%.1f semanas)"%(best/5))
# feriados US
from pandas.tseries.holiday import USFederalHolidayCalendar
h = USFederalHolidayCalendar().holidays(days.min(), days.max()); print("feriados federales en rango:", [str(x.date()) for x in h])
