import sys, duckdb
f = sys.argv[1]
con = duckdb.connect()
con.execute(f"create view t as select * from read_csv('{f}', header=true, all_varchar=true)")
print(con.execute("select count(*), count(distinct TID) from t").fetchall())
for c in ["DISTANCE","TYPE","NAME_FROM","NAME_TO","LLAVE","COEF_BRT","VEL_MEDIA_PONDERADA","Shape__Length","NUMDISPOSITIVOS","VEL_PROMEDIO","VEL_PONDERADA"]:
    print(c, con.execute(f'select count("{c}"), count(distinct "{c}") from t').fetchall())
print(con.execute("select min(strptime(INICIO,'%m/%d/%Y %I:%M:%S %p')), max(strptime(INICIO,'%m/%d/%Y %I:%M:%S %p')) from t").fetchall())
print(con.execute("select * from t where DISTANCE is not null limit 5").fetchdf().to_string())
print(con.execute("select TID, count(*) n, count(DISTANCE) nd, any_value(NAME_FROM), any_value(NAME_TO) from t group by 1 order by n desc limit 15").fetchdf())
