import sys, duckdb
files = sys.argv[1:]
con = duckdb.connect()
lst = "[" + ",".join(f"'{f}'" for f in files) + "]"
con.execute(f"""create table t as select TID::INT tid, strptime(INICIO,'%m/%d/%Y %I:%M:%S %p') ts,
  DISTANCE::INT dist, trim(NAME_FROM) via, trim(NAME_TO) tramo, VEL_PROMEDIO::DOUBLE vp, VEL_PONDERADA::DOUBLE vpond,
  NUMDISPOSITIVOS::INT ndev, Shape__Length::DOUBLE shp
  from read_csv({lst}, header=true, all_varchar=true)""")
print(con.execute("select count(*), count(distinct tid), min(ts), max(ts), count(distinct ts) from t").fetchall())
# interval mode
print(con.execute("""with d as (select tid, ts - lag(ts) over (partition by tid order by ts) dt from t)
  select dt, count(*) c from d where dt is not null group by 1 order by c desc limit 5""").fetchall())
# duplicates
print("dups", con.execute("select count(*) from (select tid, ts, count(*) c from t group by 1,2 having c>1)").fetchall())
# global timestamps per day (system outages)
print(con.execute("""select ts::date d, dayname(ts) dn, count(distinct ts) slots, count(*) rows from t group by 1,2 order by 1""").fetchdf().to_string())
# distance consistency per tid
print("tids with dist:", con.execute("select count(distinct tid) from t where dist is not null").fetchall(),
      "tids with >1 dist:", con.execute("select count(*) from (select tid from t where dist is not null group by 1 having count(distinct dist)>1)").fetchall())
print(con.execute("select via, count(distinct tid) n from t where via is not null group by 1 order by n desc").fetchdf().to_string())
# speed distribution
print(con.execute("select quantile_cont(vp,[0.01,0.05,0.5,0.95,0.99]), max(vp), min(vp), quantile_cont(ndev,[0.05,0.5,0.95]) from t").fetchall())
con.execute("copy t to '/tmp/eval_bogota/bitcarrier_oct_nov_2022.parquet' (format parquet)")
