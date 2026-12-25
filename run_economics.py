import duckdb
con=duckdb.connect()
for q in open("economics.sql").read().split(";"):
    if q.strip():
        df=con.execute(q).df()
        print(q.strip().splitlines()[0]); print(df.to_string(index=False),"\n")
