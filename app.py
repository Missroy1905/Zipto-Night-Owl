import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
LAUNCH = pd.Timestamp("2026-09-28")
BANDS = ["00-04 (night)", "04-06", "06-22", "22-24"]

@st.cache_data
def load():
    o = pd.read_parquet("data/orders_clean.parquet")
    refunds = o[o.status == "REFUNDED"].groupby("original_order_id").gmv.sum()
    o = o[o.status == "DELIVERED"].copy()
    o["refund"] = -o.original_order_id.map(refunds).fillna(0)
    t = o.created_ist
    o["week"] = (t - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    o["hour"] = t.dt.hour
    o["band"] = pd.cut(o.hour, [-1, 3, 5, 21, 23], labels=BANDS).astype(str)
    rider = pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
    o["contrib"] = 0.22 * (o.gmv - o.discount) + o.delivery_fee - o.hour.map(rider) - 7
    # Night store cost: city total over 56 nights, spread over that city's night orders
    stores = pd.read_csv("data/stores.csv")
    cost = stores[stores.night_enabled].groupby("city").size() * 2300 * 56
    night = (o.hour < 4) & (t >= LAUNCH)
    per_order = cost / o[night].groupby("city").size()
    o["store_cost"] = o.city.map(per_order).where(night, 0)
    o["on_time"] = o.delivered_minutes <= o.promised_minutes
    groups = pd.read_csv("data/experiment_assignment.csv").set_index("customer_id").experiment_group
    o["group"] = o.customer_id.map(groups).fillna("not assigned")
    return o[["order_id", "customer_id", "store_id", "city", "week", "hour", "band", "group",
              "gmv", "refund", "contrib", "store_cost", "on_time"]]

def metrics(d):
    per_customer = d.groupby("customer_id").size()
    return {"Orders": len(d), "GMV": d.gmv.sum(), "AOV": d.gmv.mean(),
            "Margin per order": d.margin.mean(),
            "Repeat rate %": 100 * (per_customer >= 2).mean(),
            "On-time %": 100 * d.on_time.mean()}

def table(d, by):
    rows = [{by: key, **metrics(g)} for key, g in d.groupby(by)]
    st.dataframe(pd.DataFrame(rows).round(2), hide_index=True, width="stretch")

o = load()
st.title("Zippto Night Owl")
st.write("Are late-night orders making or losing money? Delivered orders, times in IST.")

s = st.sidebar
cities = s.multiselect("City", sorted(o.city.unique()), placeholder="All cities")
bands = s.multiselect("Hour band", BANDS, placeholder="All hours")
weeks = s.slider("Week (night delivery starts in week 9)", 1, int(o.week.max()), (9, int(o.week.max())))
groups = s.multiselect("Experiment group", ["control", "free_delivery", "not assigned"], placeholder="All users")
with_store = s.toggle("Include night store cost", True)
refunds = s.toggle("Deduct refunds from margin", False)

d = o[o.week.between(*weeks)]
if cities: d = d[d.city.isin(cities)]
if bands: d = d[d.band.isin(bands)]
if groups: d = d[d.group.isin(groups)]
if d.empty:
    st.info("No orders match these filters. Widen the week range or clear a filter.")
    st.stop()
d = d.assign(margin=d.contrib - (d.store_cost if with_store else 0) - (d.refund if refunds else 0))

m = metrics(d)
formats = ["{:,.0f}", "₹{:,.0f}", "₹{:,.2f}", "₹{:,.2f}", "{:.2f}%", "{:.2f}%"]
for col, (name, value), f in zip(st.columns(3) + st.columns(3), m.items(), formats):
    col.metric(name.replace(" %", ""), f.format(value))

st.subheader("Night vs day")
table(d.assign(period=(d.hour < 4).map({True: "Night", False: "Day"})), "period")
left, right = st.columns(2)
with left:
    st.subheader("Margin per order by city and hour band")
    st.bar_chart(d.pivot_table(index="city", columns="band", values="margin"),
                 stack=False, y_label="₹ per order")
with right:
    st.subheader("Night orders per assigned user")
    night = d[(d.hour < 4) & (d.group != "not assigned")]
    if night.empty:
        st.info("Include night hours and weeks 9 to 16 to compare the two groups.")
    else:
        users = pd.read_csv("data/experiment_assignment.csv").merge(
            pd.read_csv("data/customers.csv")[["customer_id", "city"]], on="customer_id")
        users.city = users.city.str.strip().str.title()
        if cities:
            users = users[users.city.isin(cities)]
        size = users.experiment_group.value_counts()
        weekly = night.groupby(["week", "group"]).size().unstack()
        st.line_chart(weekly / size[weekly.columns], y_label="Orders per user")

st.subheader("Margin per order by week")
st.line_chart(d.groupby("week").margin.mean(), y_label="₹ per order")
st.subheader("Orders by hour of day")
st.bar_chart(d.groupby("hour").size(), y_label="Orders")

st.subheader("By hour band")
table(d, "band")
st.subheader("Drill down: city, then store, then hour")
table(d, "city")
city = st.selectbox("Open a city", sorted(d.city.unique()))
in_city = d[d.city == city]
table(in_city, "store_id")
store = st.selectbox("Open a store", sorted(in_city.store_id.unique()))
table(in_city[in_city.store_id == store], "hour")

st.caption("Repeat rate: share of customers in the current selection with 2 or more orders. "
           "Store cost is spread evenly over each city's night orders since launch, "
           "including the cost of nights with no orders, so store and week views are averages.")