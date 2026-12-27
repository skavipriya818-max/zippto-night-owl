import duckdb,re
c=duckdb.connect()
c.execute(open('sql/01_clean.sql').read())
for part in open('sql/02_questions.sql').read().split('-- Q')[1:]:
    num,q=part.split('\n',1); print('Q'+num); print(c.execute(q).df().to_string(index=False))
c.execute("COPY orders_clean TO 'orders_clean.parquet'")
