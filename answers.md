# Zippto Night Owl: the 12 answers

Queries are DuckDB SQL, run from the repo root. Cleaned data is `data/orders_clean.parquet` (made by `clean.py`).

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning | **316,981** |
| 2 | Net GMV by city since launch | **Bengaluru ₹32,123,771.74 > Mumbai ₹29,164,027.49 > Gurugram ₹17,017,372.66 > Hyderabad ₹16,815,852.52** |
| 3 | Night share of orders | **16.89%** |
| 4 | AOV, night and day | **Night ₹475.08, day ₹575.30** |
| 5 | On-time %, night and day | **Night 80.31%, day 66.58%** |
| 6 | Contribution margin per order, night and day | **Night −₹21.52, day ₹97.17 (with refunds deducted: −₹34.44, ₹86.76)** |
| 7 | City with the most negative night margin | **Hyderabad (−₹52.14)** |
| 8 | Night repeat rate | **85.72%** |
| 9 | Refund rate, night and day | **Night 2.72%, day 1.81%** |
| 10 | Duplicate rows removed | **3,702** |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Night orders per assigned user and lift | **Free delivery 0.7467, control 0.6501, lift 14.86%** |

## Queries

### Q1
```sql
SELECT COUNT(*) FROM 'data/orders_clean.parquet' WHERE status = 'DELIVERED';
```

### Q10
```sql
SELECT COUNT(*) - COUNT(DISTINCT (order_id, status))
FROM read_csv('data/orders.csv', all_varchar = true);
```

### Q11
```sql
SELECT COUNT(*) FROM read_csv('data/orders.csv', all_varchar = true)
WHERE created_at LIKE '%Z';
```

### Q2 to Q9
Run `python run_economics.py`. Q6 and Q7 follow the cost sheet formula; refunds are shown as a second column.

```sql
-- One row per delivered order, with its refund attached
create or replace view orders_econ as
with refunds as (
  select original_order_id, sum(-gmv) as refund
  from 'data/orders_clean.parquet' where status = 'REFUNDED' group by 1
)
select o.*, coalesce(r.refund, 0) as refund,
  hour(o.created_ist) as hr,
  case when hour(o.created_ist) < 4 then 'night' else 'day' end as band,
  o.created_ist >= timestamp '2026-09-28' as since_launch,
  0.22 * (o.gmv - o.discount) + o.delivery_fee as net_revenue,
  c.rider_cost_per_order as rider_cost
from 'data/orders_clean.parquet' o
left join refunds r using (original_order_id)
join 'data/cost_rider_by_hour.csv' c on c.hour = hour(o.created_ist)
where o.status = 'DELIVERED';

-- Night store cost per city: every night-enabled store, every night since launch
create or replace view store_cost as
select s.city, count(*) * 2300.0 * (
  select date_diff('day', date '2026-09-28', max(created_ist)::date) + 1 from orders_econ
) as cost
from 'data/stores.csv' s where s.night_enabled group by 1;

-- Q2 net GMV by city since launch
select city, round(sum(gmv - refund), 2) as net_gmv
from orders_econ where since_launch group by 1 order by 2 desc;

-- Q3 night share of orders
select round(100.0 * avg((band = 'night')::int), 2) as night_pct from orders_econ where since_launch;

-- Q4, Q5, Q9 AOV, on-time %, refund rate
select band, count(*) as orders, round(avg(gmv), 2) as aov,
  round(100.0 * avg((delivered_minutes <= promised_minutes)::int), 2) as on_time_pct,
  round(100.0 * sum(refund) / sum(gmv), 2) as refund_pct
from orders_econ where since_launch group by 1;

-- Q6 contribution margin per order (second column also deducts refunds)
with t as (
  select band, count(*) as n, sum(net_revenue - rider_cost - 7) as m, sum(refund) as refunds
  from orders_econ where since_launch group by 1
), s as (select sum(cost) as cost from store_cost)
select band,
  round((m - if(band = 'night', s.cost, 0)) / n, 2) as margin_per_order,
  round((m - refunds - if(band = 'night', s.cost, 0)) / n, 2) as margin_after_refunds
from t, s;

-- Q7 night margin per order by city
with t as (
  select city, count(*) as n, sum(net_revenue - rider_cost - 7) as m, sum(refund) as refunds
  from orders_econ where since_launch and band = 'night' group by 1
)
select city, round((m - cost) / n, 2) as margin_per_order,
  round((m - refunds - cost) / n, 2) as margin_after_refunds
from t join store_cost using (city) order by 2;

-- Q8 night repeat rate
select round(100.0 * avg((n >= 2)::int), 2) as repeat_pct
from (select customer_id, count(*) as n from orders_econ
      where since_launch and band = 'night' group by 1);

-- M2 margin build-up per order by hour band and city (refunds not deducted)
with t as (
  select case when hr < 4 then '00-04' when hr < 6 then '04-06' when hr < 22 then '06-22' else '22-24' end as hour_band,
    city, count(*) as orders, sum(gmv) as gmv, sum(discount) as discount,
    sum(net_revenue) as net_revenue, sum(rider_cost) as rider
  from orders_econ where since_launch group by 1, 2
)
select hour_band, city, orders,
  round(gmv / orders, 2) as gmv, round(discount / orders, 2) as discount,
  round(net_revenue / orders, 2) as net_rev, round(rider / orders, 2) as rider,
  7 as packaging,
  round(if(hour_band = '00-04', s.cost, 0) / orders, 2) as store,
  round((net_revenue - rider - 7 * orders - if(hour_band = '00-04', s.cost, 0)) / orders, 2) as margin
from t join store_cost s using (city) order by 1, 2;
```

### Q12
Computed in `experiment.py` (`python experiment.py`), over all assigned users including those with zero orders.

```sql
SELECT a.experiment_group,
  COUNT(o.order_id) * 1.0 / COUNT(DISTINCT a.customer_id) AS night_orders_per_user
FROM 'data/experiment_assignment.csv' a
LEFT JOIN 'data/orders_clean.parquet' o
  ON o.customer_id = a.customer_id AND o.status = 'DELIVERED'
  AND hour(o.created_ist) < 4 AND o.created_ist >= TIMESTAMP '2026-09-28'
GROUP BY 1;
```
