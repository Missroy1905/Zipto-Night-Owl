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
