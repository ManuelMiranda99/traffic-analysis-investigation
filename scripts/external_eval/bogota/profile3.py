import sys, duckdb
con = duckdb.connect()
con.execute(f"create view t as select * from read_parquet('{sys.argv[1]}')")
hol = "('2022-10-17','2022-11-07','2022-11-14')"
con.execute(f"""create table wd as select * from t where dayofweek(ts) between 1 and 5 and ts::date not in {hol}
  and hour(ts) between 5 and 20""")
ndays = con.execute("select count(distinct ts::date) from wd").fetchone()[0]
exp = ndays*64
print("weekday non-holiday days:", ndays, "expected slots/tramo:", exp)
q = con.execute(f"""select tid, any_value(via) via, any_value(tramo) tramo, any_value(dist) dist, count(*)/{exp}::double compl,
   median(ndev) med_dev, quantile_cont(vp,0.5) v50, quantile_cont(vp,0.95) v95
   from wd group by 1""").fetchdf()
print("completeness distribution over all tramos:"); print(q.compl.describe(percentiles=[.1,.25,.5,.75,.9]).to_string())
print("tramos >=95%:", (q.compl>=.95).sum(), " >=90%:", (q.compl>=.9).sum())
print("dist km:", (q.dist/1000).describe().to_string())
import pandas as pd; pd.set_option('display.width',250)
for v in ['NQS','KR72','CL26','AUTONORTE','KR68','AV.CARACAS','KR7','CL80','AV.AMERICAS','AV.SUBA']:
    s = q[q.via==v].sort_values('tramo')
    print(f"\n== {v}  n={len(s)} sum_dist_km={s.dist.sum()/1000:.1f} median_compl={s.compl.median():.3f}")
    print(s[['tid','tramo','dist','compl','med_dev','v50','v95']].to_string(index=False))
q.to_csv('/tmp/eval_bogota/tramos_completitud.csv', index=False)
