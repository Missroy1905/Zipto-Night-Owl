-- q1 delivered orders after cleaning 
select count(*) from 'data/orders_clean.parquet' where status = 'DELIVERED';

-- q10 duplicate remove
select count(*) - count(distinct (order_id, status))
from read_csv('data/orders.csv', all_varchar = true);

-- q11 raw rows stamped in UTC 
select count(*) from read_csv('data/orders.csv', all_varchar = true) 
where created_at like '%Z%';
