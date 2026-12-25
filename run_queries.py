import duckdb 

sql = open("queries.sql", encoding="utf-8").read()
for q in sql.split(";"):
    if q.strip():
        print(q.strip())
        print(duckdb.sql(q).fetchall(), "\n")
        